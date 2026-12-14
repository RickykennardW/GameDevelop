"""Procedural campaign set dressing for chapters 2-5 (chapter 1 maps reuse the C01 volcanic set from prologue_structures.py).

    blender -b --factory-startup --python chapter_props.py

Builds one .blend per chapter, ArtSource/Blender/Environment/ChapterNN/C0N_ENV_PROPS_001.blend, each holding six marked
structure512 assets with distinct silhouettes, rendered by the BlenderPipeline exporter with that chapter's lights:

    Chapter 2 Abyssal Tidelands   C02_ENV_PROP_CORAL_001     mineral coral reef on tide stone, glowing polyps
                                  C02_ENV_PROP_TIDEPOOL_001  tide pool ringed by worn stones, cyan crystals at the rim
                                  C02_ENV_PROP_CRYSTAL_001   cyan crystal outcrop on barnacled stone
                                  C02_ENV_PROP_STACK_001     tide-worn sea stack with barnacles
                                  C02_ENV_PROP_SHELL_001     giant fossil nautilus shell half buried in silt
                                  C02_ENV_PROP_RIBS_001      sunken verdigris rib arches crusted with coral
    Chapter 3 Verdant Aethergrove C03_ENV_PROP_TREE_001      luminous grove tree, mossy canopy and glowing seed pods
                                  C03_ENV_PROP_MENHIR_001    root-bound standing stones with gold runes
                                  C03_ENV_PROP_RUIN_001      overgrown ruined wall and broken column
                                  C03_ENV_PROP_FLORA_001     giant luminous mushrooms and lilies
                                  C03_ENV_PROP_BOULDER_001   moss boulder gripped by roots
                                  C03_ENV_PROP_STUMP_001     giant hollow stump with moss and glowing fungi
    Chapter 4 Frostvoid Wastes    C04_ENV_PROP_ICE_001       fractured ice spires
                                  C04_ENV_PROP_GLACIER_001   snow-capped glacial boulder pile
                                  C04_ENV_PROP_RUIN_001      frosted ruined pillars with an icicled lintel
                                  C04_ENV_PROP_CRYSTAL_001   blue crystal cluster on glacial rock
                                  C04_ENV_PROP_TREE_001      frozen dead tree sheathed in ice
                                  C04_ENV_PROP_SLAB_001      tilted fractured ice slabs
    Chapter 5 Eclipse Dominion    C05_ENV_PROP_OBELISK_001   dark astral obelisk with gold bands and violet glyph
                                  C05_ENV_PROP_GEAR_001      fallen celestial gear half sunk in astral stone
                                  C05_ENV_PROP_ORB_001       eclipse orb held in a gold cradle
                                  C05_ENV_PROP_RUIN_001      broken astral stone wall with a gold frieze
                                  C05_ENV_PROP_ORRERY_001    toppled orrery: tilted gold rings and spheres
                                  C05_ENV_PROP_SPIRE_001     violet crystal spires breaking astral stone

Ground contact z = 0, footprint centred on the origin (pivot 0.5, 0.64), geometry kept inside the 6.4 m frame.
Materials and helpers are shared with astral_refinery.py and prologue_structures.py. Nothing outside the .blend files is written.
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
_src = (HERE / 'prologue_structures.py').read_text(encoding='utf-8')
P = {'__file__': str(HERE / 'prologue_structures.py'), '__name__': 'prologue_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'prologue_structures.py'), 'exec'), P)   # helpers only, never its main()
R = P['_ns']
NB, block, lathe, torus, tube, star, crystal, cluster, scatter_rubble, sphere = (R[k] for k in ('NB', 'block', 'lathe', 'torus', 'tube', 'star', 'crystal', 'cluster', 'scatter_rubble', 'sphere'))
mat_stone, mat_metal, mat_crystal, mat_moss_stone, mat_water, mat_orb = (R[k] for k in ('mat_stone', 'mat_metal', 'mat_crystal', 'mat_moss_stone', 'mat_water', 'mat_orb'))
rock, taper_tube, limb, marked = P['rock'], P['taper_tube'], P['limb'], P['marked']
TAU = math.tau
BLENDER_ROOT = Path(__file__).resolve().parents[2]


def new_file():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0   # no .blend1


def save(chapter):
    out = BLENDER_ROOT / 'Environment' / f'Chapter{chapter:02d}' / f'C{chapter:02d}_ENV_PROPS_001.blend'
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out)


def ring_rocks(prefix, c, mat, rng, n, r, size, sy=.85, seed=0):
    for k in range(n):
        a = TAU * k / n + rng.uniform(-.2, .2); rr = r * rng.uniform(.9, 1.1); s = size * rng.uniform(.75, 1.25)
        rock(f'{prefix}_{k}', c, mat, (math.cos(a) * rr, math.sin(a) * rr * sy, 0), (s, s * .85, s * .7), seed + k, .32)


# ============================================================================ chapter 2: Abyssal Tidelands
def tidelands():
    new_file()
    M = dict(
        stone=mat_stone('C02_Prop_TideStone', (.05, .065, .066), (.28, .29, .27), (.1, .9, 1.0), .8, scale=2.6),
        worn=mat_moss_stone('C02_Prop_WornStone', (.05, .06, .062), (.25, .26, .24), (.08, .16, .14), .35),
        coral=mat_moss_stone('C02_Prop_Coral', (.32, .14, .1), (.62, .36, .26), (.85, .6, .45), .4),
        coral_glow=mat_moss_stone('C02_Prop_CoralGlow', (.05, .2, .2), (.15, .42, .4), (.3, .8, .7), .5, (.1, .9, 1.0), 1.4),
        polyp=NB('C02_Prop_Polyp').bsdf((.1, .6, .7), .3, 0.0, None, (.15, .95, 1.0), 2.4),
        cyan=mat_crystal('C02_Prop_Cyan', (.03, .32, .4), (.1, .85, 1.0), 1.2),
        water=mat_water('C02_Prop_Water'),
        silt=mat_stone('C02_Prop_Silt', (.03, .035, .032), (.12, .12, .1), None, 0, scale=5.0, rough=.95),
        shell=mat_stone('C02_Prop_Shell', (.32, .26, .2), (.62, .54, .44), None, 0, scale=3.0, crevice=.012, rough=.55),
        nacre=NB('C02_Prop_Nacre').bsdf((.5, .62, .66), .2, .3, None, (.2, .8, .9), .3, coat=1.0),
        bronze=mat_metal('C02_Prop_Verdigris', (.2, .18, .12), .7, .9, .8, ((.1, .3, .25), .95)),
        rubble=mat_stone('C02_Prop_Rubble', (.05, .06, .06), (.22, .23, .21), None, 0, scale=3.0),
    )

    # coral reef: a low tide-stone shelf with branching coral trees and glowing polyps
    c = marked('C02_ENV_PROP_CORAL_001', 'structure512', 'Tidelands: mineral coral reef on tide stone with glowing polyps')
    rng = random.Random(201)
    rock('Shelf', c, M['worn'], (0, 0, 0), (1.7, 1.25, .45), 3, .3, 4)
    rock('ShelfB', c, M['stone'], (1.1, .6, 0), (.8, .6, .5), 5, .3)
    for k, (x, y, h) in enumerate(((-.6, .25, 1.3), (.45, -.15, 1.0), (.95, .6, 1.15), (-1.05, -.45, .8), (.1, .7, .9))):
        out = []
        limb(f'Coral_{k}', c, {'charred': M['coral' if k % 2 == 0 else 'coral_glow']}, rng, (x, y, .3), (rng.uniform(-.2, .2), rng.uniform(-.2, .2), 1), h, .2, 2, out, 4, .4)
        for i, (pts, radii) in enumerate(out):
            sphere(f'Polyp_{k}_{i}', c, radii[-1] * 1.6 + .05, M['polyp'], pts[-1], 10, 6)
    for k in range(12):
        a = rng.uniform(0, TAU); d = rng.uniform(.4, 1.5)
        sphere(f'Brain_{k}', c, rng.uniform(.2, .34), M['coral_glow' if k % 3 == 0 else 'coral'], (math.cos(a) * d, math.sin(a) * d * .75, .32), 16, 10, .7)
    for k in range(4):   # fan corals: flat discs standing up
        a = rng.uniform(0, TAU); d = rng.uniform(.6, 1.3)
        o = lathe(f'Fan_{k}', c, [(0, 0), (.42, 0), (.42, .03), (0, .03)], M['coral'], seg=16); o.location = (math.cos(a) * d, math.sin(a) * d * .7, .55); o.rotation_euler = (math.pi / 2, 0, rng.uniform(-.6, .6))
    scatter_rubble('Rubble', c, M['rubble'], rng, 10, 1.7, 2.2, (.05, .12))

    # tide pool: an irregular ring of worn stones holding still water; cyan crystals grow on the rim
    c = marked('C02_ENV_PROP_TIDEPOOL_001', 'structure512', 'Tidelands: tide pool ringed by worn stones, cyan crystals on the rim')
    rng = random.Random(211)
    o = lathe('Bed', c, [(0, 0), (1.45, 0), (1.45, .04), (0, .05)], M['silt'], seg=40); o.scale = (1, .8, 1)
    o = lathe('Water', c, [(0, .1), (1.35, .1)], M['water'], seg=40, cap=False); o.scale = (1, .8, 1)
    ring_rocks('Rim', c, M['worn'], rng, 11, 1.55, .38, .8, 20)
    cluster('CrystalN', c, (-.7, 1.05, .15), M['cyan'], rng, 5, .85, .4)
    cluster('CrystalE', c, (1.5, -.3, .1), M['cyan'], rng, 3, .55, .45)
    for k in range(6):
        a = rng.uniform(0, TAU); sphere(f'Anemone_{k}', c, .07, M['polyp'], (math.cos(a) * .9, math.sin(a) * .7, .12), 10, 6, .6)

    # crystal outcrop: barnacled stone split by tall cyan crystals
    c = marked('C02_ENV_PROP_CRYSTAL_001', 'structure512', 'Tidelands: cyan crystal outcrop on barnacled tide stone')
    rng = random.Random(221)
    rock('Base', c, M['stone'], (0, 0, 0), (1.25, 1.0, .6), 8, .32, 4)
    rock('BaseB', c, M['worn'], (-1.0, .5, 0), (.6, .5, .45), 9, .3)
    cluster('Main', c, (.1, .05, .45), M['cyan'], rng, 7, 1.9, .35)
    cluster('Side', c, (-.95, .55, .35), M['cyan'], rng, 4, .9, .5)
    for k in range(16):
        a = rng.uniform(0, TAU); d = rng.uniform(.6, 1.3)
        sphere(f'Barnacle_{k}', c, rng.uniform(.04, .08), M['coral'], (math.cos(a) * d, math.sin(a) * d * .8, rng.uniform(.15, .4)), 8, 5, .7)

    # sea stack: tall tide-worn pillar of stone, notched by waves, barnacles at its foot
    c = marked('C02_ENV_PROP_STACK_001', 'structure512', 'Tidelands: tide-worn sea stack with barnacles')
    rng = random.Random(231)
    rock('Foot', c, M['worn'], (0, 0, 0), (1.2, 1.0, .55), 12, .3, 4)
    rock('Waist', c, M['stone'], (.05, .05, .5), (.62, .55, .55), 13, .25, 3, 0)
    rock('Head', c, M['stone'], (.12, .1, 1.35), (.95, .78, .75), 14, .3, 4, 0)
    rock('Cap', c, M['worn'], (.2, .1, 2.0), (.55, .48, .3), 15, .35, 3, 0)
    for k in range(14):
        a = rng.uniform(0, TAU); d = rng.uniform(.9, 1.4)
        sphere(f'Barnacle_{k}', c, rng.uniform(.05, .1), M['coral'], (math.cos(a) * d, math.sin(a) * d * .8, rng.uniform(.05, .35)), 8, 5, .7)
    cluster('Crystal', c, (-.7, -.6, .1), M['cyan'], rng, 3, .5, .5)
    scatter_rubble('Rubble', c, M['rubble'], rng, 8, 1.3, 1.9, (.05, .12))

    # fossil nautilus: a coiled shell (growing tube on a log spiral) half sunk into silt
    c = marked('C02_ENV_PROP_SHELL_001', 'structure512', 'Tidelands: giant fossil nautilus shell half buried in silt')
    rng = random.Random(241)
    pts, radii = [], []
    for i in range(34):
        t = i / 33 * TAU * 1.75; rr = .045 * math.exp(.235 * t)
        pts.append(Vector((math.cos(t) * rr, .05, .95 + math.sin(t) * rr))); radii.append(.02 + .3 * (i / 33) ** 1.5)
    taper_tube('Shell', c, pts, radii, M['shell'], 14, 3).rotation_euler = (0, 0, .35)
    o = lathe('Aperture', c, [(0, 0), (.36, 0), (.36, .05), (0, .05)], M['nacre'], seg=24); o.location = (pts[-1].x * .94 + .02, .0, pts[-1].z); o.rotation_euler = (0, math.pi / 2, .35)
    o = lathe('Silt', c, [(0, 0), (1.55, 0), (1.3, .12), (.6, .2), (0, .22)], M['silt'], seg=40); o.scale = (1.1, .75, 1)
    rock('Stone', c, M['worn'], (-1.3, -.5, 0), (.4, .35, .3), 4, .3)
    for k in range(7):
        a = rng.uniform(0, TAU); d = rng.uniform(1.2, 1.8)
        sphere(f'Coral_{k}', c, rng.uniform(.08, .14), M['coral_glow' if k % 2 else 'coral'], (math.cos(a) * d, math.sin(a) * d * .7, .08), 12, 6, .6)

    # sunken ribs: three verdigris arches rising from silt, coral crusted at the feet
    c = marked('C02_ENV_PROP_RIBS_001', 'structure512', 'Tidelands: sunken verdigris rib arches crusted with coral')
    rng = random.Random(251)
    o = lathe('Silt', c, [(0, 0), (1.9, 0), (1.7, .12), (0, .16)], M['silt'], seg=40); o.scale = (1.0, .7, 1)
    for k, (y, h, lean) in enumerate(((.7, 1.75, .1), (0, 2.0, -.05), (-.7, 1.5, .15))):   # arches span X, so the camera sees each curve
        pts = [Vector((-1.25 + 2.5 * t, y + lean * math.sin(math.pi * t), .05 + h * math.sin(math.pi * t))) for t in [i / 10 for i in range(11)]]
        tube(f'Rib_{k}', c, pts, .085, M['bronze'])
        for j, q in enumerate((pts[1], pts[-2])):
            for m in range(4):
                sphere(f'Crust_{k}_{j}_{m}', c, rng.uniform(.07, .13), M['coral'], q + Vector((rng.uniform(-.12, .12), rng.uniform(-.12, .12), rng.uniform(-.15, .05))), 10, 6, .8)
    tube('Keel', c, [Vector((0, 1.3, .08)), Vector((.05, 0, .14)), Vector((-.05, -1.3, .08))], .1, M['bronze'])
    cluster('Crystal', c, (1.4, .7, .1), M['cyan'], rng, 3, .55, .45)
    scatter_rubble('Rubble', c, M['rubble'], rng, 10, 1.4, 2.1, (.05, .12))
    save(2)


# ============================================================================ chapter 3: Verdant Aethergrove
def verdant():
    new_file()
    M = dict(
        moss=mat_moss_stone('C03_Prop_MossStone', (.05, .05, .038), (.24, .22, .16), (.05, .12, .02), .35),
        mossy=mat_moss_stone('C03_Prop_MossStone_Over', (.045, .045, .034), (.2, .19, .14), (.04, .1, .015), .7),
        ruin=mat_moss_stone('C03_Prop_RuinStone', (.11, .1, .08), (.36, .33, .26), (.05, .12, .02), .45),
        bark=mat_stone('C03_Prop_Bark', (.025, .016, .01), (.09, .06, .035), None, 0, scale=6.0, rough=.9),
        canopy=mat_moss_stone('C03_Prop_Canopy', (.012, .035, .01), (.045, .1, .025), (.09, .16, .03), .35, (.35, .95, .15), .35),
        leaf=NB('C03_Prop_Leaf').bsdf((.06, .2, .03), .6, 0.0, None, (.35, .9, .2), .35, sheen=.5),
        pod=NB('C03_Prop_Pod').bsdf((.3, .8, .2), .3, 0.0, None, (.45, 1.0, .2), 3.0),
        bloom=NB('C03_Prop_Bloom').bsdf((.45, .22, .8), .4, 0.0, None, (.55, .2, 1.0), 1.4),
        cap=mat_moss_stone('C03_Prop_MushCap', (.18, .08, .22), (.32, .16, .4), (.5, .3, .8), .2, (.55, .25, 1.0), 1.6),
        stalk=NB('C03_Prop_MushStalk').bsdf((.55, .55, .45), .6, 0.0, None, (.4, .9, .3), .25),
        aether=mat_crystal('C03_Prop_Aether', (.12, .45, .06), (.35, .95, .15), .7),
        gold=mat_metal('C03_Prop_Gold', (.42, .32, .14), .6, .9, .6, ((.05, .1, .03), .8)),
        rubble=mat_moss_stone('C03_Prop_Rubble', (.045, .045, .034), (.18, .17, .12), (.04, .1, .015), .45),
    )
    bark = {'charred': M['bark']}

    def roots(prefix, c, rng, n, r0, r1, z=.2, thick=.12):
        for k in range(n):
            a = TAU * k / n + rng.uniform(-.3, .3); L = rng.uniform(r1 * .7, r1)
            pts = [Vector((math.cos(a) * r0, math.sin(a) * r0, z))]
            for i in range(1, 5):
                b = a + rng.uniform(-.25, .25) * i / 4; r = r0 + (L - r0) * i / 4
                pts.append(Vector((math.cos(b) * r, math.sin(b) * r * .9, max(-.04, z - i * z / 3.5))))
            taper_tube(f'{prefix}_{k}', c, pts, [thick, thick * .75, thick * .5, thick * .3, thick * .15], M['bark'], 6, k)

    # luminous tree: gnarled trunk, mossy canopy lobes, hanging glowing seed pods
    c = marked('C03_ENV_PROP_TREE_001', 'structure512', 'Verdant: luminous grove tree with mossy canopy and glowing seed pods')
    rng = random.Random(301); out = []
    limb('Trunk', c, bark, rng, (0, 0, -.05), (0, 0, 1), 1.9, .3, 2, out, 5, .12)
    lathe('Flare', c, [(0, 0), (.55, 0), (.38, .14), (.3, .4), (0, .4)], M['bark'], seg=10)
    roots('Root', c, rng, 6, .25, 1.2)
    tips = [pts[-1] for pts, _ in out if pts[-1].z > 1.2][:7]
    for k, q in enumerate(tips):
        s = rng.uniform(.45, .7); sphere(f'Canopy_{k}', c, s, M['canopy'], (q.x * .9, q.y * .9, min(q.z, 2.35) + .05), 16, 10, .62)
    sphere('CanopyCore', c, .8, M['canopy'], (0, .05, 2.0), 18, 10, .55)
    for k in range(10):
        a = rng.uniform(0, TAU); d = rng.uniform(.4, 1.0)
        sphere(f'Pod_{k}', c, rng.uniform(.06, .09), M['pod'], (math.cos(a) * d, math.sin(a) * d * .8 - .2, rng.uniform(1.3, 1.7)), 10, 6, 1.3)
    scatter_rubble('Stones', c, M['rubble'], rng, 6, 1.1, 1.7, (.05, .11))

    # menhirs: three standing stones bound by roots, gold runes facing the camera
    c = marked('C03_ENV_PROP_MENHIR_001', 'structure512', 'Verdant: root-bound standing stones with gold runes')
    rng = random.Random(311)
    for k, (x, y, h, tilt) in enumerate(((-.9, .3, 1.9, -.06), (.2, .6, 2.3, .03), (1.05, -.1, 1.5, .1))):
        block(f'Stone_{k}', c, (.5, .38, h), M['moss'], (x, y, h / 2 - .05), (0, tilt, rng.uniform(-.3, .3)), rough=.06, seed=k * 5, sub=2)
        star(f'Rune_{k}', c, .12, .03, M['gold'], 4, .015, (x, y - .2, h * .65), (math.pi / 2, 0, 0))
        for j in range(3):
            pts = [Vector((x + math.cos(t * 2.2 + j * 2) * .32, y + math.sin(t * 2.2 + j * 2) * .26, t * h * .45)) for t in [i / 8 for i in range(9)]]
            tube(f'Wrap_{k}_{j}', c, pts, .035, M['bark'])
    roots('Root', c, rng, 7, .6, 1.8, .15, .09)
    block('Fallen', c, (.45, .35, 1.4), M['mossy'], (-.3, -1.0, .18), (math.radians(86), 0, .4), rough=.06, seed=21, sub=2)
    for k in range(6):
        a = rng.uniform(0, TAU); d = rng.uniform(1.2, 1.9); x, y = math.cos(a) * d, math.sin(a) * d * .8
        tube(f'Stalk_{k}', c, [Vector((x, y, 0)), Vector((x + .03, y, .25)), Vector((x + .05, y, .4))], .014, M['leaf'])
        sphere(f'Bulb_{k}', c, .06, M['bloom'], (x + .05, y, .43), 10, 6)

    # overgrown ruin: a broken wall, a toppled column drum and a standing stump of column, roots over everything
    c = marked('C03_ENV_PROP_RUIN_001', 'structure512', 'Verdant: overgrown ruined wall and broken column')
    rng = random.Random(321)
    for i in range(5):
        for j in range(4 - (i % 3 == 2) - (i == 4) * 2):
            block(f'Course_{i}_{j}', c, (.62, .5, .38), M['ruin'], (-1.3 + i * .63, .4, .19 + j * .39), (0, 0, rng.uniform(-.04, .04)), bevel=.03, rough=.03, seed=i * 7 + j)
    lathe('Column', c, [(0, 0), (.42, 0), (.42, .15), (.33, .2), (.33, 1.6), (0, 1.6)], M['ruin'], seg=16).location = (1.6, -.3, 0)
    o = lathe('Drum', c, [(0, 0), (.33, 0), (.33, .7), (0, .7)], M['mossy'], seg=16); o.location = (.3, -.9, .33); o.rotation_euler = (0, math.pi / 2, .3)
    for k in range(4): block(f'Fallen_{k}', c, (.55, .45, .34), M['mossy'], (rng.uniform(-1.6, .6), rng.uniform(-.4, -1.3), .15), (rng.uniform(-.3, .3), rng.uniform(-.2, .2), rng.uniform(0, 3)), bevel=.03, rough=.04, seed=40 + k)
    for k in range(5):
        x0 = rng.uniform(-1.4, 1.2)
        tube(f'Vine_{k}', c, [Vector((x0, .1, 0)), Vector((x0 + .1, .12, .7)), Vector((x0 + .25, .2, 1.3)), Vector((x0 + .35, .45, 1.5))], .04, M['bark'])
    for k in range(8):
        sphere(f'Moss_{k}', c, rng.uniform(.12, .22), M['canopy'], (rng.uniform(-1.4, 1.2), .4, rng.uniform(1.0, 1.55)), 12, 8, .5)

    # luminous flora: giant mushrooms and glowing lilies
    c = marked('C03_ENV_PROP_FLORA_001', 'structure512', 'Verdant: giant luminous mushrooms and lilies')
    rng = random.Random(331)
    o = lathe('Mound', c, [(0, 0), (1.6, 0), (1.2, .16), (0, .24)], M['mossy'], seg=32); o.scale = (1, .8, 1)
    for k, (x, y, h, r) in enumerate(((-.3, .3, 1.7, .75), (.7, -.1, 1.2, .55), (-1.0, -.4, .8, .42), (.2, -.7, .55, .3))):
        lathe(f'Stem_{k}', c, [(0, 0), (r * .32, 0), (r * .2, h * .5), (r * .18, h), (0, h)], M['stalk'], seg=14).location = (x, y, .1)
        lathe(f'Cap_{k}', c, [(0, 0), (r, 0), (r * .92, r * .22), (r * .55, r * .48), (0, r * .56)], M['cap'], seg=24).location = (x, y, .1 + h * .95)
        for m in range(5):
            a = TAU * m / 5 + k
            sphere(f'Spot_{k}_{m}', c, r * .07, M['pod'], (x + math.cos(a) * r * .55, y + math.sin(a) * r * .55, .1 + h * .95 + r * .38), 8, 5, .5)
    for k in range(7):
        a = rng.uniform(0, TAU); d = rng.uniform(.9, 1.6); x, y = math.cos(a) * d, math.sin(a) * d * .8
        tube(f'Lily_{k}', c, [Vector((x, y, 0)), Vector((x, y + .03, .3)), Vector((x + .04, y, .5))], .015, M['leaf'])
        lathe(f'LilyHead_{k}', c, [(0, 0), (.1, .05), (.14, .14), (0, .06)], M['bloom'], seg=10).location = (x + .04, y, .48)
    cluster('Aether', c, (1.2, .55, .1), M['aether'], rng, 3, .45, .45)

    # moss boulder gripped by roots
    c = marked('C03_ENV_PROP_BOULDER_001', 'structure512', 'Verdant: moss boulder gripped by roots')
    rng = random.Random(341)
    rock('Main', c, M['mossy'], (0, 0, 0), (1.4, 1.1, 1.05), 31, .28, 4)
    rock('Side', c, M['moss'], (1.15, -.5, 0), (.65, .55, .5), 32, .3)
    rock('Back', c, M['moss'], (-1.0, .65, 0), (.6, .5, .55), 33, .3)
    for k in range(5):
        a = TAU * k / 5 + .4
        pts = [Vector((math.cos(a + t * .9) * (1.0 + .3 * t) * (1 - .2 * math.sin(t * 3)), math.sin(a + t * .9) * .85 * (1.0 + .3 * t), 1.0 - t * 1.0)) for t in [i / 7 for i in range(8)]]
        taper_tube(f'Root_{k}', c, pts, [.09 * (1 - i / 9) for i in range(8)], M['bark'], 6, k)
    for k in range(5):
        a = rng.uniform(0, TAU); d = rng.uniform(1.4, 1.9); x, y = math.cos(a) * d, math.sin(a) * d * .8
        tube(f'Fern_{k}', c, [Vector((x, y, 0)), Vector((x + .05, y, .22)), Vector((x + .15, y - .05, .3))], .02, M['leaf'])
    cluster('Aether', c, (-.5, -.85, .2), M['aether'], rng, 3, .5, .5)

    # giant hollow stump with moss and glowing fungi brackets
    c = marked('C03_ENV_PROP_STUMP_001', 'structure512', 'Verdant: giant hollow stump with moss and glowing fungi')
    rng = random.Random(351)
    lathe('Stump', c, [(.55, 1.05), (.95, 1.0), (1.0, .6), (1.05, .25), (1.35, 0), (0, 0), (0, .3), (.55, .3)], M['bark'], seg=14, smooth=False)
    lathe('Hollow', c, [(0, .35), (.6, .35), (.6, 1.0)], M['canopy'], seg=14, cap=False)
    for k in range(9):
        a = TAU * k / 9 + rng.uniform(-.15, .15); h = rng.uniform(1.0, 1.45)
        o = block(f'Shard_{k}', c, (.3, .14, h - .9), M['bark'], (math.cos(a) * .82, math.sin(a) * .82, .9 + (h - .9) / 2), (0, 0, a + math.pi / 2), bevel=.02, rough=.05, seed=k)
    roots('Root', c, rng, 7, .9, 2.0, .3, .16)
    for k in range(6):
        a = rng.uniform(-math.pi * .9, -math.pi * .1); z = rng.uniform(.3, .85)
        o = lathe(f'Fungus_{k}', c, [(0, 0), (.2, 0), (.18, .04), (0, .06)], M['cap'], seg=12); o.location = (math.cos(a) * 1.02, math.sin(a) * 1.02, z); o.rotation_euler = (.35, 0, a)
    for k in range(6):
        sphere(f'Moss_{k}', c, rng.uniform(.15, .25), M['canopy'], (rng.uniform(-.9, .9), rng.uniform(-.2, .7), 1.05), 12, 8, .45)
    save(3)


# ============================================================================ chapter 4: Frostvoid Wastes
def frostvoid():
    new_file()
    M = dict(
        rock=mat_moss_stone('C04_Prop_GlacialRock', (.06, .07, .09), (.27, .3, .36), (.75, .8, .88), .45),
        snow=mat_moss_stone('C04_Prop_GlacialRock_Snow', (.06, .07, .09), (.25, .28, .34), (.8, .85, .92), .85),
        ruin=mat_moss_stone('C04_Prop_FrostRuin', (.14, .15, .17), (.4, .42, .46), (.82, .86, .92), .6),
        ice=NB('C04_Prop_Ice').bsdf((.55, .75, .95), .06, 0.0, None, (.3, .6, 1.0), .3, coat=1.0, transmission=.6, ior=1.31),
        ice_deep=NB('C04_Prop_IceDeep').bsdf((.25, .5, .85), .08, 0.0, None, (.2, .5, 1.0), .5, coat=1.0, transmission=.5, ior=1.31),
        blue=mat_crystal('C04_Prop_Blue', (.05, .2, .55), (.2, .55, 1.0), 1.3),
        bark=mat_moss_stone('C04_Prop_FrozenBark', (.04, .035, .035), (.12, .11, .11), (.75, .82, .9), .55),
        gold=mat_metal('C04_Prop_Gold', (.5, .36, .18), .55, .9, .5, ((.6, .65, .72), .5)),
        rubble=mat_moss_stone('C04_Prop_Rubble', (.06, .07, .09), (.24, .27, .32), (.78, .82, .9), .7),
    )

    # ice spires: fractured blades of ice leaning out of a frozen base
    c = marked('C04_ENV_PROP_ICE_001', 'structure512', 'Frostvoid: fractured ice spires')
    rng = random.Random(401)
    rock('Base', c, M['snow'], (0, 0, 0), (1.3, 1.0, .4), 41, .3, 4)
    for k, (x, y, L, ax) in enumerate(((0, .1, 2.5, (0, .05, 1)), (-.6, -.2, 1.6, (-.35, -.1, 1)), (.55, .3, 1.9, (.3, .15, 1)), (.3, -.45, 1.1, (.4, -.3, 1)), (-.4, .55, 1.3, (-.2, .4, 1)))):
        crystal(f'Spire_{k}', c, Vector((x, y, .2)), ax, L, .28 if k == 0 else .2, M['ice'], 5, rng)
    cluster('Deep', c, (-1.0, .2, .1), M['ice_deep'], rng, 4, .7, .5)
    scatter_rubble('Shards', c, M['ice'], rng, 10, 1.3, 1.9, (.05, .12))

    # glacial boulders: three rounded rocks under thick snow caps
    c = marked('C04_ENV_PROP_GLACIER_001', 'structure512', 'Frostvoid: snow-capped glacial boulder pile')
    rng = random.Random(411)
    rock('Main', c, M['snow'], (-.3, .15, 0), (1.25, 1.0, 1.0), 44, .24, 4)
    rock('East', c, M['rock'], (1.0, -.35, 0), (.75, .6, .6), 45, .26)
    rock('West', c, M['snow'], (-1.35, -.5, 0), (.55, .45, .45), 46, .28)
    for k, (x, y, z, s) in enumerate(((-.3, .15, 1.55, (.9, .7, .22)), (1.0, -.35, .95, (.5, .4, .14)))):
        rock(f'SnowCap_{k}', c, M['snow'], (x, y, z), s, 47 + k, .2, 3, .5)
    for k in range(6):
        a = math.pi + rng.uniform(-.8, .8); o = crystal(f'Icicle_{k}', c, Vector((-.3 + math.cos(a) * .2 + rng.uniform(-.6, .6), -.6, 1.0)), (0, 0, -1), rng.uniform(.25, .45), .05, M['ice'], 4, rng)
    scatter_rubble('Rubble', c, M['rubble'], rng, 9, 1.5, 2.1, (.05, .12))

    # frosted ruin: two broken pillars, an icicled lintel, frost-crusted fallen drums
    c = marked('C04_ENV_PROP_RUIN_001', 'structure512', 'Frostvoid: frosted ruined pillars with an icicled lintel')
    rng = random.Random(421)
    for k, (x, h) in enumerate(((-.9, 1.9), (.9, 1.55))):
        lathe(f'Pillar_{k}', c, [(0, 0), (.42, 0), (.42, .16), (.32, .22), (.3, h), (0, h)], M['ruin'], seg=8, smooth=False).location = (x, .2, 0)
        lathe(f'PillarSnow_{k}', c, [(0, 0), (.33, 0), (.25, .08), (0, .12)], M['snow'], seg=8).location = (x, .2, h)
        torus(f'Band_{k}', c, .32, .025, M['gold'], loc=(x, .2, h * .6), rseg=6, seg=8)
    o = block('Lintel', c, (2.4, .4, .32), M['ruin'], (-.05, .2, 2.0), (0, .17, 0), bevel=.03, rough=.03, seed=3)
    for k in range(7):
        x = -1.0 + k * .32; z = 2.0 - .17 * x - .18
        crystal(f'Icicle_{k}', c, Vector((x, .0, z)), (0, 0, -1), rng.uniform(.2, .55), .045, M['ice'], 4, rng)
    for k in range(3):
        o = lathe(f'Drum_{k}', c, [(0, 0), (.3, 0), (.3, .45), (0, .45)], M['snow'], seg=8, smooth=False)
        o.location = (rng.uniform(-1.4, 1.4), rng.uniform(-1.4, -.6), .3); o.rotation_euler = (0, math.pi / 2, rng.uniform(0, 3))
    cluster('Blue', c, (0, -.2, .05), M['blue'], rng, 3, .5, .45)

    # blue crystal cluster on glacial rock
    c = marked('C04_ENV_PROP_CRYSTAL_001', 'structure512', 'Frostvoid: blue crystal cluster on glacial rock')
    rng = random.Random(431)
    rock('Base', c, M['rock'], (0, 0, 0), (1.35, 1.05, .55), 51, .3, 4)
    rock('BaseSnow', c, M['snow'], (-.6, .55, .4), (.5, .4, .15), 52, .25, 3, .5)
    cluster('Main', c, (.15, -.1, .3), M['blue'], rng, 9, 2.6, .34)
    cluster('Small', c, (-1.0, -.4, .15), M['blue'], rng, 5, 1.2, .45)
    cluster('Ice', c, (1.1, .5, .15), M['ice'], rng, 3, .6, .45)

    # frozen dead tree sheathed in ice
    c = marked('C04_ENV_PROP_TREE_001', 'structure512', 'Frostvoid: frozen dead tree sheathed in ice')
    rng = random.Random(441); out = []
    limb('Trunk', c, {'charred': M['bark']}, rng, (0, 0, -.05), (.05, 0, 1), 2.9, .36, 3, out, 7, .14)
    lathe('Flare', c, [(0, 0), (.62, 0), (.44, .12), (.36, .45), (0, .45)], M['bark'], seg=10)
    for k, (pts, radii) in enumerate(out[1:]):
        if k % 2 == 0:
            q = pts[-1]; crystal(f'IceTip_{k}', c, q, (0, 0, -1), rng.uniform(.25, .4), .05, M['ice'], 4, rng)
    for k in range(5):
        a = TAU * k / 5 + .3; cluster(f'Rime_{k}', c, (math.cos(a) * .55, math.sin(a) * .5, .05), M['ice'], random.Random(k), 2, .45, .55)
    rock('Snow', c, M['snow'], (0, 0, 0), (1.0, .85, .25), 54, .3)
    for k in range(4):
        a = rng.uniform(0, TAU); d = rng.uniform(1.0, 1.6)
        rock(f'Stone_{k}', c, M['snow'], (math.cos(a) * d, math.sin(a) * d * .8, 0), (.22, .18, .16), 55 + k)

    # tilted ice slabs: plates of lake ice thrust up and broken, blue light inside the cracks
    c = marked('C04_ENV_PROP_SLAB_001', 'structure512', 'Frostvoid: tilted fractured ice slabs')
    rng = random.Random(451)
    for k in range(7):
        a = TAU * k / 7; rock(f'Drift_{k}', c, M['snow'], (math.cos(a) * 1.1, math.sin(a) * .8, 0), (.45, .35, .18), 60 + k, .3)
    for k, (x, y, w, h, tilt, rz) in enumerate(((-.6, .25, 1.3, 1.9, .3, .25), (.55, .4, 1.1, 1.5, -.35, -.35), (.05, -.45, .9, 1.1, .45, .9), (1.15, -.35, .6, .8, -.5, 1.3))):
        block(f'Slab_{k}', c, (w, .2, h), M['ice' if k % 2 == 0 else 'ice_deep'], (x, y, h * .4), (tilt, 0, rz), bevel=.02, rough=.04, seed=k * 9)
    cluster('Glow', c, (-.1, .1, .05), M['blue'], rng, 3, .55, .5)
    scatter_rubble('Shards', c, M['ice'], rng, 12, 1.0, 1.9, (.06, .14))
    save(4)


# ============================================================================ chapter 5: Eclipse Dominion
def nexus():
    new_file()
    M = dict(
        astral=mat_stone('C05_Prop_AstralStone', (.03, .026, .045), (.15, .13, .19), (.55, .18, 1.0), 2.0, scale=2.4),
        astral_dark=mat_stone('C05_Prop_AstralStone_Dark', (.028, .024, .04), (.12, .1, .15), (.55, .18, 1.0), .3, scale=3.0),
        obsidian=NB('C05_Prop_Obsidian').bsdf((.006, .005, .01), .12, 0.0, None, coat=1.0),
        gold=mat_metal('C05_Prop_Gold', (.97, .7, .3), .22),
        gold_old=mat_metal('C05_Prop_Gold_Tarnished', (.48, .34, .16), .55, .9, .5, ((.08, .05, .1), .7)),
        steel=mat_metal('C05_Prop_DarkSteel', (.05, .045, .065), .38, .9),
        orb=mat_orb('C05_Prop_EclipseOrb', (.75, .3, 1.0), 8.0),
        violet=mat_crystal('C05_Prop_Violet', (.25, .06, .45), (.6, .22, 1.0), 1.5),
        glyph=NB('C05_Prop_Glyph').bsdf((.4, .15, .8), .3, 0.0, None, (.65, .25, 1.0), 6.0),
        rubble=mat_stone('C05_Prop_Rubble', (.03, .026, .04), (.12, .1, .15), None, 0, scale=3.0),
    )

    # obelisk: a tapering four-sided spire on a stepped base, gold bands, a glowing violet glyph
    c = marked('C05_ENV_PROP_OBELISK_001', 'structure512', 'Eclipse: dark astral obelisk with gold bands and violet glyph')
    rng = random.Random(501)
    block('Step0', c, (1.7, 1.7, .22), M['astral_dark'], (0, 0, .11), (0, 0, .78), bevel=.03, rough=.03, seed=1)
    block('Step1', c, (1.25, 1.25, .22), M['astral'], (0, 0, .33), (0, 0, .78), bevel=.03, rough=.02, seed=2)
    lathe('Shaft', c, [(0, 0), (.48, 0), (.3, 2.35), (0, 2.75)], M['astral'], seg=4, smooth=False).location = (0, 0, .44)
    for z, r in ((.75, .45), (1.7, .37)):
        torus(f'Band_{z}', c, r, .035, M['gold'], loc=(0, 0, .44 + z), seg=4, rseg=4, rot=(0, 0, math.pi / 4))
    star('Glyph', c, .2, .06, M['glyph'], 4, .02, (0, -.34, 1.7), (math.pi / 2 - .07, 0, 0))
    crystal('Cap', c, Vector((0, 0, 3.15)), (0, 0, 1), .22, .08, M['gold'], 4, rng)
    for k in range(4):
        a = TAU * k / 4 + math.pi / 4; cluster(f'Shard_{k}', c, (math.cos(a) * 1.15, math.sin(a) * 1.0, .05), M['violet'], rng, 2, .35, .5)
    scatter_rubble('Rubble', c, M['rubble'], rng, 8, 1.4, 1.9, (.05, .11))

    # fallen gear: a huge toothed gold-and-steel gear half sunk in a broken astral stone bed
    c = marked('C05_ENV_PROP_GEAR_001', 'structure512', 'Eclipse: fallen celestial gear half sunk in astral stone')
    rng = random.Random(511)
    rock('Bed', c, M['astral_dark'], (0, -.1, 0), (1.7, 1.0, .35), 61, .3, 4)
    G = Vector((0, .1, .75)); rot = (math.radians(72), 0, .2)
    torus('Rim', c, 1.15, .14, M['gold_old'], loc=G, rot=rot, seg=48, rseg=10, flat=.6)
    torus('Hub', c, .26, .1, M['gold'], loc=G, rot=rot, seg=24, rseg=8)
    mat = Vector((0, 0, 1)); from mathutils import Euler
    E = Euler(rot).to_matrix()
    for k in range(18):
        a = TAU * k / 18; p = G + E @ Vector((math.cos(a) * 1.32, math.sin(a) * 1.32, 0))
        if p.z < .1: continue
        o = block(f'Tooth_{k}', c, (.22, .2, .18), M['gold_old'], p, (0, 0, 0), bevel=.02); o.rotation_euler = (E @ Vector((0, 0, 1))).to_track_quat('Z', 'Y').to_euler(); o.rotation_euler.rotate_axis('Z', a)
    for k in range(6):
        a = TAU * k / 6; tube(f'Spoke_{k}', c, [G + E @ Vector((math.cos(a) * .3, math.sin(a) * .3, 0)), G + E @ Vector((math.cos(a) * 1.05, math.sin(a) * 1.05, 0))], .05, M['steel'])
    sphere('HubGlow', c, .16, M['orb'], G, 16, 10)
    cluster('Violet', c, (-1.3, -.6, .1), M['violet'], rng, 3, .55, .45)
    scatter_rubble('Rubble', c, M['rubble'], rng, 10, 1.5, 2.1, (.05, .12))

    # eclipse orb in a gold cradle of three claws on an obsidian plinth
    c = marked('C05_ENV_PROP_ORB_001', 'structure512', 'Eclipse: eclipse orb held in a gold cradle')
    rng = random.Random(521)
    lathe('Plinth', c, [(0, 0), (1.15, 0), (1.15, .18), (.95, .25), (.6, .3), (.5, .55), (0, .55)], M['obsidian'], seg=6, smooth=False)
    torus('Inlay', c, 1.05, .025, M['gold'], loc=(0, 0, .2), seg=6, rseg=5)
    sphere('Orb', c, .62, M['orb'], (0, 0, 1.35), 32, 16)
    for k in range(3):
        a = TAU * k / 3 + .3
        tube(f'Claw_{k}', c, [Vector((math.cos(a) * .4, math.sin(a) * .4, .5)), Vector((math.cos(a) * .78, math.sin(a) * .78, 1.05)), Vector((math.cos(a) * .66, math.sin(a) * .66, 1.6)), Vector((math.cos(a) * .3, math.sin(a) * .3, 1.95))], .06, M['gold'])
    torus('Halo', c, .9, .02, M['glyph'], loc=(0, 0, 1.35), rot=(math.radians(70), 0, .4), seg=48, rseg=6)
    for k in range(5):
        a = rng.uniform(0, TAU); d = rng.uniform(1.3, 1.8)
        rock(f'Stone_{k}', c, M['astral'], (math.cos(a) * d, math.sin(a) * d * .8, 0), (.25, .2, .18), 70 + k)

    # broken astral wall with a gold frieze and a glowing crack
    c = marked('C05_ENV_PROP_RUIN_001', 'structure512', 'Eclipse: broken astral stone wall with a gold frieze')
    rng = random.Random(531)
    heights = [3, 4, 4, 2, 3, 1]
    for i, n in enumerate(heights):
        for j in range(n):
            block(f'Block_{i}_{j}', c, (.56, .5, .42), M['astral' if (i + j) % 3 else 'astral_dark'], (-1.45 + i * .58, .3, .21 + j * .43), (0, 0, rng.uniform(-.03, .03)), bevel=.03, rough=.02, seed=i * 5 + j)
        if n >= 3: block(f'Frieze_{i}', c, (.58, .52, .07), M['gold_old'], (-1.45 + i * .58, .3, n * .43 - .03), bevel=.01)
    star('Seal', c, .22, .06, M['glyph'], 4, .02, (-.6, .03, .95), (math.pi / 2, 0, 0))
    for k in range(5):
        block(f'Fallen_{k}', c, (.5, .45, .38), M['astral_dark'], (rng.uniform(-1.4, 1.5), rng.uniform(-1.4, -.5), .16), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, 3)), bevel=.03, rough=.03, seed=30 + k)
    cluster('Violet', c, (1.4, .2, .05), M['violet'], rng, 4, .75, .45)

    # toppled orrery: tilted gold rings on a broken arm, planet spheres scattered
    c = marked('C05_ENV_PROP_ORRERY_001', 'structure512', 'Eclipse: toppled orrery with tilted gold rings and spheres')
    rng = random.Random(541)
    lathe('Base', c, [(0, 0), (.75, 0), (.7, .2), (.25, .3), (.2, 1.0), (0, 1.0)], M['steel'], seg=12).location = (-.3, .2, 0)
    C = Vector((-.3, .2, 1.35))
    for k, (r, rot) in enumerate(((1.2, (math.radians(65), .2, .3)), (.85, (math.radians(30), -.5, 1.0)), (1.5, (math.radians(82), .1, -.4)))):
        torus(f'Ring_{k}', c, r, .035, M['gold' if k != 2 else 'gold_old'], loc=C if k < 2 else (C.x + .3, C.y - .2, .25), rot=rot, seg=64, rseg=6)
    sphere('Core', c, .3, M['orb'], C, 24, 12)
    for k, (x, y, z, r, m) in enumerate(((.9, -.3, .18, .2, 'astral'), (-1.4, -.6, .14, .15, 'violet'), (.4, .9, .5, .13, 'gold'), (-1.1, .9, .7, .16, 'astral'))):
        sphere(f'Planet_{k}', c, r, M[m], (x, y, z), 18, 10)
    scatter_rubble('Rubble', c, M['rubble'], rng, 8, 1.4, 2.0, (.05, .11))

    # violet crystal spires bursting through astral stone
    c = marked('C05_ENV_PROP_SPIRE_001', 'structure512', 'Eclipse: violet crystal spires breaking astral stone')
    rng = random.Random(551)
    for k in range(6):
        a = TAU * k / 6 + rng.uniform(-.2, .2); d = rng.uniform(.6, 1.1)
        rock(f'Plate_{k}', c, M['astral'], (math.cos(a) * d, math.sin(a) * d * .8, 0), (.55, .4, .3), 80 + k, .3)
    cluster('Main', c, (0, 0, .05), M['violet'], rng, 6, 2.5, .3)
    cluster('Side', c, (.9, -.4, .05), M['violet'], rng, 3, 1.1, .45)
    cluster('Back', c, (-.8, .5, .05), M['obsidian'], rng, 3, 1.0, .45)
    scatter_rubble('Rubble', c, M['rubble'], rng, 10, 1.3, 2.0, (.05, .12))
    save(5)


# ============================================================================ campaign route ends (spawn + base per chapter)
def route_materials(ch):
    """Per chapter: hill stones, the dark throat, the throat glow, energy crystal, roof, accent metal, banner cloth."""
    dark = NB(f'C0{ch}_End_Dark').bsdf((.002, .0018, .002), .9, 0.0, None)
    if ch == 1:
        V = P['volcanic_materials'](P['materials']())
        return dict(rock=V['lavarock'], rock2=V['basalt'], rock3=V['goldvein'], dark=dark, glow=V['caveglow'], crystal=V['amber'], shard=V['obsidian'],
                    wall=mat_stone('C01_End_Wall', (.045, .036, .036), (.2, .17, .16), (1.0, .32, .05), .6), roof=V['obsidian'],
                    gold=mat_metal('C01_End_Gold', (.95, .68, .3), .26), iron=V['obsidian'], cloth=R['mat_cloth']('C01_End_Banner', (.09, .035, .2)),
                    magma=mat_magma_safe('C01_End_Magma'))
    if ch == 2:
        return dict(rock=mat_moss_stone('C02_End_TideStone', (.05, .065, .066), (.28, .29, .27), (.08, .16, .14), .35),
                    rock2=mat_stone('C02_End_TideStone2', (.05, .06, .062), (.25, .26, .24), (.1, .9, 1.0), .8, scale=2.6),
                    rock3=mat_moss_stone('C02_End_Coral', (.32, .14, .1), (.62, .36, .26), (.85, .6, .45), .4), dark=dark,
                    glow=NB('C02_End_Glow').bsdf((.05, .3, .35), .5, 0.0, None, (.1, .9, 1.0), 5.0), crystal=mat_crystal('C02_End_Cyan', (.03, .32, .4), (.1, .85, 1.0), 1.4),
                    shard=mat_crystal('C02_End_Cyan2', (.04, .3, .38), (.1, .85, 1.0), .8), water=mat_water('C02_End_Water'),
                    wall=mat_stone('C02_End_Wall', (.07, .085, .085), (.3, .32, .3), None, 0, scale=2.0), roof=mat_metal('C02_End_Verdigris', (.2, .18, .12), .6, .9, .7, ((.1, .3, .25), .9)),
                    gold=mat_metal('C02_End_Gold', (.95, .66, .28), .28), iron=mat_metal('C02_End_Iron', (.06, .07, .075), .42, .85), cloth=R['mat_cloth']('C02_End_Banner', (.01, .07, .09)))
    if ch == 3:
        return dict(rock=mat_moss_stone('C03_End_MossStone', (.05, .05, .038), (.24, .22, .16), (.05, .12, .02), .55),
                    rock2=mat_moss_stone('C03_End_MossStone2', (.045, .045, .034), (.2, .19, .14), (.04, .1, .015), .35),
                    rock3=mat_moss_stone('C03_End_Canopy', (.012, .035, .01), (.045, .1, .025), (.09, .16, .03), .35, (.35, .95, .15), .35), dark=dark,
                    glow=NB('C03_End_Glow').bsdf((.2, .5, .1), .5, 0.0, None, (.45, 1.0, .2), 4.0), crystal=mat_crystal('C03_End_Aether', (.12, .45, .06), (.35, .95, .15), 1.0),
                    shard=NB('C03_End_Pod').bsdf((.3, .8, .2), .3, 0.0, None, (.45, 1.0, .2), 3.0), bark=mat_stone('C03_End_Bark', (.025, .016, .01), (.09, .06, .035), None, 0, scale=6.0, rough=.9),
                    wall=mat_moss_stone('C03_End_Wall', (.11, .1, .08), (.36, .33, .26), (.05, .12, .02), .3), roof=mat_moss_stone('C03_End_Roof', (.03, .06, .02), (.07, .13, .04), (.1, .2, .05), .2),
                    gold=mat_metal('C03_End_Gold', (.95, .66, .28), .3), iron=mat_metal('C03_End_Bronze', (.3, .2, .1), .45, 1.0, .5), cloth=R['mat_cloth']('C03_End_Banner', (.04, .09, .02)))
    if ch == 4:
        return dict(rock=mat_moss_stone('C04_End_Snow', (.06, .07, .09), (.25, .28, .34), (.8, .85, .92), .85),
                    rock2=mat_moss_stone('C04_End_Glacial', (.06, .07, .09), (.27, .3, .36), (.75, .8, .88), .45),
                    rock3=mat_moss_stone('C04_End_Glacial2', (.05, .06, .08), (.22, .25, .3), (.78, .82, .9), .6), dark=dark,
                    glow=NB('C04_End_Glow').bsdf((.1, .3, .6), .5, 0.0, None, (.3, .6, 1.0), 4.0), crystal=mat_crystal('C04_End_Blue', (.05, .2, .55), (.2, .55, 1.0), 1.4),
                    shard=NB('C04_End_Ice').bsdf((.55, .75, .95), .06, 0.0, None, (.3, .6, 1.0), .3, coat=1.0, transmission=.6, ior=1.31),
                    wall=mat_moss_stone('C04_End_Wall', (.14, .15, .17), (.4, .42, .46), (.82, .86, .92), .5), roof=mat_stone('C04_End_Roof', (.06, .08, .16), (.14, .18, .3), None, 0, scale=8.0, rough=.5),
                    gold=mat_metal('C04_End_Gold', (.95, .66, .28), .28), iron=mat_metal('C04_End_Steel', (.32, .34, .38), .35, 1.0, .35), cloth=R['mat_cloth']('C04_End_Banner', (.02, .04, .12)))
    return dict(rock=mat_stone('C05_End_Astral', (.03, .026, .045), (.15, .13, .19), (.55, .18, 1.0), 2.0, scale=2.4),
                rock2=mat_stone('C05_End_Astral2', (.028, .024, .04), (.12, .1, .15), (.55, .18, 1.0), .3, scale=3.0),
                rock3=NB('C05_End_Obsidian').bsdf((.006, .005, .01), .12, 0.0, None, coat=1.0), dark=dark,
                glow=NB('C05_End_Void').bsdf((.25, .08, .45), .5, 0.0, None, (.65, .25, 1.0), 6.0), crystal=mat_crystal('C05_End_Violet', (.25, .06, .45), (.6, .22, 1.0), 1.6),
                shard=NB('C05_End_Obsidian2').bsdf((.006, .005, .01), .12, 0.0, None, coat=1.0), orb=mat_orb('C05_End_Orb', (.75, .3, 1.0), 8.0),
                wall=mat_stone('C05_End_Wall', (.04, .035, .06), (.18, .16, .23), (.55, .18, 1.0), .5, scale=2.4), roof=NB('C05_End_Roof').bsdf((.02, .012, .04), .2, 0.0, None, coat=1.0),
                gold=mat_metal('C05_End_Gold', (.97, .7, .3), .22), iron=mat_metal('C05_End_DarkSteel', (.05, .045, .065), .38, .9), cloth=R['mat_cloth']('C05_End_Banner', (.07, .02, .14)))


def mat_magma_safe(name):
    return R['mat_magma'](name, (1.0, .38, .05), strength=3.2)


SPAWN_NAME = {1: 'Ember Stair', 2: 'Tide Vault', 3: 'Root Vault', 4: 'Rime Vault', 5: 'Eclipse Vault'}
BASE_NAME = {1: 'Emberfall Bastion', 2: 'Tidelands Bastion', 3: 'Grove Bastion', 4: 'Frostvoid Bastion', 5: 'Eclipse Bastion'}


def glow_lamp(name, c, color, at, watts, size=.4):
    la = bpy.data.lights.new(name, 'POINT'); la.color = color; la.energy = watts; la.shadow_soft_size = size
    o = bpy.data.objects.new(name, la); o.location = at; c.objects.link(o); return o


def spawn(ch, M, short=False):
    """Enemy spawn (2026-12-14, user: no longer half floating off the map): a gateway sunk into the island. A stone vault covers the
    west end of a stair that climbs out of the dark (+X) and meets the road. Everything stands on or below z = 0 inside
    x -2.75..3.5 m, so it fits on the land west of the route start. A holdout ground sheet with the stairwell cut out hides what is
    underground. The vault's front edge is x = 0: tools/spawn-gate-runtime.js draws that part again above the enemies."""
    c = marked(f'C0{ch}_ENV_SPAWN_00{2 if short else 1}', 'structure1024', f'Campaign spawn ({SPAWN_NAME[ch]}): {"short " if short else ""}vaulted stair rising out of the ground to the road (+X)', shadow=False)
    rng = random.Random(600 + ch); W, D, L = (1.3, 1.1, 1.5) if short else (1.3, 1.45, 3.2)   # short: for roads that turn a corner at once (3-2, 5-5); half width of the stair, depth, length
    tint = {1: (1.0, .36, .08), 2: (.12, .85, 1.0), 3: (.45, 1.0, .2), 4: (.3, .62, 1.0), 5: (.65, .25, 1.0)}[ch]
    # ground sheet: everything below z = 0 is only visible through the stairwell
    me = bpy.data.meshes.new('GroundHoldout'); X, Y = 6.2, 5.0; h = W + .02
    me.from_pydata([(-X, -Y, 0), (X, -Y, 0), (X, Y, 0), (-X, Y, 0), (-2.4, -h, 0), (L, -h, 0), (L, h, 0), (-2.4, h, 0)], [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    g = bpy.data.objects.new('GroundHoldout', me); g.is_holdout = True; c.objects.link(g)
    # stair and tunnel floor
    n = 4 if short else 8
    for k in range(n):
        z = -D + D * (k + .75) / n
        block(f'Step_{k}', c, (L / n + .05, W * 2, .5), M['wall'] if k else M['dark'], (L * (k + .5) / n, 0, z - .25), (0, 0, rng.uniform(-.008, .008)), bevel=.035, rough=.018, seed=k, sub=3)
    block('Tunnel', c, (2.6, W * 2, .3), M['dark'], (-1.25, 0, -D - .15))
    # side walls: two courses of cut stone under a kerb that stands proud of the road
    for sy in (-1, 1):
        for row in range(2):
            x = -.1
            while x < L - .1:
                w = min(rng.uniform(.55, .85), L - x); block(f'Wall_{sy}_{row}_{x:.1f}', c, (w - .03, .4, .7), M['wall'], (x + w / 2, sy * (W + .2), -.35 - row * .68), bevel=.03, rough=.02, seed=int(x * 9) + row, sub=3); x += w
        x = -.15
        while x < L + .15:
            w = rng.uniform(.6, .8); block(f'Kerb_{sy}_{x:.1f}', c, (w - .04, .5, .34), M['rock2'], (x + w / 2, sy * (W + .27), .12), (0, 0, rng.uniform(-.03, .03)), bevel=.05, rough=.04, seed=int(x * 7) + 3, sub=3); x += w
        for q in range(5): block(f'Rune_{sy}_{q}', c, (.2 - .02 * (q % 2), .05, .07 + .05 * (q % 2)), M['glow'], (.35 + q * .52 * L / 3.2, sy * (W - .01), -.78 + q * .13), (0, math.radians(12), 0), bevel=.015)
        tube(f'Inlay_{sy}', c, [Vector((-.1, sy * (W + .27), .31)), Vector((L, sy * (W + .27), .31))], .03, M['gold'])
    # the vault: five rings of voussoirs, the front one taller and trimmed in metal, closed and buried at the back
    for r in range(5):
        front = r == 0; R0 = 1.92 if front else 1.74; x = -.28 - r * .52
        for k in range(9):
            a = math.pi * (k + .5) / 9; tz = .95 if ch != 4 else 1.05
            block(f'Vault_{r}_{k}', c, (.58 if front else .48, R0 * math.pi / 9 * 1.04, .42), M['wall'] if front or (r + k) % 3 else M['rock2'], (x, math.cos(a) * R0, math.sin(a) * R0 * tz - .12), (a - math.pi / 2, 0, 0), bevel=.04, rough=.03, seed=r * 9 + k, sub=3)
    torus('VaultTrim', c, 2.14, .05, M['gold'], a0=0, arc=math.pi, loc=(-.05, 0, -.1), rot=(math.pi / 2, 0, math.pi / 2), seg=40, rseg=8)
    block('Keystone', c, (.7, .5, .62), M['iron'], (-.24, 0, 1.92), bevel=.07)
    crystal('KeyGem', c, Vector((-.2, 0, 2.15)), (0, 0, 1), .55, .17, M['crystal'], 6, rng)
    o = lathe('Back', c, [(0, 0), (1.75, 0), (1.5, .3), (0, .4)], M['rock'], seg=20); o.rotation_euler = (0, -math.pi / 2, 0); o.location = (-2.5, 0, -.1)
    for k, (x, y, sx, sy, sz) in enumerate(((-2.25, 1.2, .55, .8, .85), (-2.3, -1.0, .5, .8, .7), (-1.3, 2.0, .8, .42, .55), (-1.35, -2.0, .8, .4, .42), (-.2, 2.25, .45, .35, .4), (-.15, -2.25, .42, .3, .3))):
        rock(f'Bank_{k}', c, M['rock'] if k % 2 else M['rock3'], (x, y, 0), (sx, sy, sz), 61 + ch * 7 + k, .24, 4, .08)
    # pylons where the stair meets the road
    for sy in (-1, 1):
        px, py = L + .05, sy * (W + .32)
        block(f'PylonBase_{sy}', c, (.62, .62, .3), M['rock2'], (px, py, .12), bevel=.05, rough=.03, seed=5, sub=3)
        lathe(f'Pylon_{sy}', c, [(0, .2), (.26, .2), (.2, .9), (.27, 1.0), (.27, 1.1), (0, 1.1)], M['wall'], seg=4 if ch in (1, 5) else 8, smooth=False).location = (px, py, 0)
        torus(f'PylonBand_{sy}', c, .23, .035, M['gold'], loc=(px, py, 1.02), seg=20, rseg=6)
        if ch == 1:
            lathe(f'Bowl_{sy}', c, [(0, 1.08), (.2, 1.08), (.33, 1.3), (0, 1.26)], M['iron'], seg=10).location = (px, py, 0); cluster(f'Flame_{sy}', c, (px, py, 1.2), M['crystal'], rng, 5, .5, .35); sphere(f'Ember_{sy}', c, .2, M['magma'], (px, py, 1.24), 12, 8, .5)
        elif ch == 5: sphere(f'Orb_{sy}', c, .2, M['orb'], (px, py, 1.42), 20, 10); torus(f'OrbRing_{sy}', c, .31, .025, M['gold'], loc=(px, py, 1.42), rot=(.5, .4, 0), seg=28, rseg=6)
        else: cluster(f'Gem_{sy}', c, (px, py, 1.05), M['crystal'], rng, 3, .55, .3)
        glow_lamp(f'PylonLight_{sy}', c, tint, (px - .1, py * .8, 1.6), 22)
    glow_lamp('Throat', c, tint, (-.5, 0, -.2), 45, .3); glow_lamp('Throat2', c, tint, (.5, 0, .35), 26, .3)
    if ch == 1:      # obsidian horns on the vault, lava running in the kerb
        for k, (x, y, a) in enumerate(((-.4, 1.35, .5), (-.4, -1.35, -.5), (-1.2, .75, .25), (-1.2, -.75, -.25))): crystal(f'Horn_{k}', c, Vector((x, y, 1.25 + (k > 1) * .35)), (-.1, a, 1), 1.0 - (k > 1) * .25, .17, M['shard'], 5, rng)
        for sy in (-1, 1): o = lathe(f'Lava_{sy}', c, [(0, 0), (1, 0), (1, .03), (0, .05)], M['magma'], seg=20); o.location = (-1.0, sy * 2.35, .04); o.scale = (.75, .28, 1)
    elif ch == 2:    # verdigris ribs over the vault, coral crust, a film of tide water on the lower steps
        for k in range(3):
            x = -.75 - k * .6; tube(f'Rib_{k}', c, [Vector((x, math.cos(a) * 2.12, math.sin(a) * 2.05 - .05)) for a in (math.pi * q / 6 for q in range(7))], .08, M['roof'])
        for k in range(16):
            a = rng.uniform(.25, math.pi - .25); sphere(f'Coral_{k}', c, rng.uniform(.1, .2), M['rock3'], (rng.uniform(-2.3, -.5), math.cos(a) * 1.95, math.sin(a) * 1.85), 12, 8, .75)
        cluster('Crest', c, (-1.5, .9, 1.5), M['crystal'], rng, 5, .9, .4); cluster('CrestS', c, (-1.9, -1.7, .4), M['crystal'], rng, 3, .6, .4)
    elif ch == 3:    # roots grip the vault, moss pads, hanging pods
        for k in range(5):
            x = -.45 - k * .42; s = 1 if k % 2 else -1
            taper_tube(f'Root_{k}', c, [Vector((x - .5, -s * 1.5, 1.35)), Vector((x - .15, -s * .4, 2.12)), Vector((x + .1, s * 1.1, 1.75)), Vector((x + .25, s * 2.0, .75)), Vector((x + .45, s * 2.35, .02))], [.1, .2, .19, .15, .08], M['bark'], 8, k)
        for k in range(6): a = rng.uniform(.5, math.pi - .5); sphere(f'Moss_{k}', c, rng.uniform(.3, .46), M['rock3'], (rng.uniform(-2.2, -.9), math.cos(a) * 1.75, math.sin(a) * 1.75), 16, 10, .45)
        for k in range(9): a = rng.uniform(.2, math.pi - .2); sphere(f'Pod_{k}', c, .085, M['shard'], (.1, math.cos(a) * 2.0, math.sin(a) * 1.95), 10, 6, 1.3)
    elif ch == 4:    # snow on the crown, icicles along the front, ice spires
        [rock(f'Cap_{k}', c, M['rock'], (x, y, z), (sx, sy, .2), 90 + k, .28, 4, .3) for k, (x, y, z, sx, sy) in enumerate(((-.9, .35, 1.78, .5, .7), (-1.75, -.1, 1.68, .55, .8), (-2.2, .75, 1.4, .35, .5), (-1.2, -.95, 1.42, .45, .4)))]
        for k in range(11): a = math.pi * (k + 1) / 12; crystal(f'Icicle_{k}', c, Vector((.06, math.cos(a) * 1.9, math.sin(a) * 1.95)), (.12, 0, -1), rng.uniform(.3, .65), .07, M['shard'], 4, rng)
        for k, (x, y, a) in enumerate(((-.5, 1.75, .35), (-.5, -1.75, -.35), (-2.0, 1.2, .2), (-2.0, -1.2, -.2))): cluster(f'Spire_{k}', c, (x, y, .85), M['shard'] if k < 2 else M['crystal'], rng, 4, 1.15, .35)
    else:            # gold astral ring standing on the vault, void orb in its eye, violet shards
        torus('Halo', c, .72, .06, M['gold'], loc=(-1.1, 0, 2.45), rot=(math.radians(58), 0, 0), seg=48, rseg=8); sphere('Void', c, .36, M['orb'], (-1.1, 0, 2.45), 24, 12)
        for k in range(8): a = TAU * k / 8; q = Vector((-1.1 + math.cos(a) * .86, -math.sin(a) * .86 * math.sin(math.radians(32)) * -1, 2.45 + math.sin(a) * .86 * math.sin(math.radians(58)))); sphere(f'HaloStud_{k}', c, .07, M['gold'], q, 10, 6)
        for k in range(3): x = -.75 - k * .7; torus(f'Band_{k}', c, 1.98, .035, M['gold'], a0=0, arc=math.pi, loc=(x, 0, -.1), rot=(math.pi / 2, 0, math.pi / 2), seg=40, rseg=6)
        cluster('Violet', c, (-2.1, 1.5, .5), M['crystal'], rng, 5, 1.0, .4); cluster('VioletS', c, (-1.9, -1.8, .3), M['crystal'], rng, 4, .8, .4)
    for k in range(10):
        x = rng.uniform(-2.2, L - .2); s = rng.uniform(.06, .13); rock(f'Rubble_{k}', c, M['rock2'], (x, rng.choice((-1, 1)) * rng.uniform(2.05, 2.5), 0), (s, s * .85, s * .7), 120 + k, .3)

def base(ch, M):
    """The defenders' bastion at the route end: a round walled keep (reads the same from every side, since the road
    reaches it from any direction), corner towers, a central keep with the chapter's energy crystal, gold trim, banners."""
    c = marked(f'C0{ch}_ENV_BASE_001', 'structure1024', f'Campaign base ({BASE_NAME[ch]}): walled keep at the route end', shadow=False)
    rng = random.Random(700 + ch)
    lathe('Plinth', c, [(0, 0), (2.75, 0), (2.75, .18), (2.6, .26), (0, .26)], M['rock3'] if ch in (1, 5) else M['rock2'], seg=8, smooth=False)
    torus('PlinthInlay', c, 2.62, .03, M['gold'], loc=(0, 0, .26), seg=8, rseg=5)
    n = 16
    for k in range(n):   # curtain wall with merlons
        a = TAU * (k + .5) / n
        block(f'Wall_{k}', c, (.92, .34, .8), M['wall'], (math.cos(a) * 2.15, math.sin(a) * 2.15, .66), (0, 0, a + math.pi / 2), bevel=.03, rough=.02, seed=k)
        if k % 2 == 0: block(f'Merlon_{k}', c, (.36, .36, .22), M['wall'], (math.cos(a) * 2.15, math.sin(a) * 2.15, 1.17), (0, 0, a + math.pi / 2), bevel=.02)
    torus('WallTrim', c, 2.15, .04, M['gold'], loc=(0, 0, 1.06), seg=n, rseg=5)
    for k in range(4):   # towers
        a = TAU * k / 4 + math.pi / 4; x, y = math.cos(a) * 2.2, math.sin(a) * 2.2
        lathe(f'Tower_{k}', c, [(0, 0), (.55, 0), (.5, 1.55), (.6, 1.6), (.6, 1.72), (0, 1.72)], M['wall'], seg=14).location = (x, y, .2)
        lathe(f'TowerRoof_{k}', c, [(0, 0), (.66, 0), (.3, .55), (0, .95)], M['roof'], seg=14).location = (x, y, 1.92)
        torus(f'TowerRing_{k}', c, .6, .03, M['gold'], loc=(x, y, 1.9), rseg=5, seg=14)
        crystal(f'TowerTip_{k}', c, Vector((x, y, 2.85)), (0, 0, 1), .32, .07, M['crystal'], 5, rng)
    # central keep and its energy spire
    lathe('Keep', c, [(0, 0), (1.15, 0), (1.15, .2), (1.0, .26), (.95, 1.55), (1.08, 1.6), (1.08, 1.75), (0, 1.75)], M['wall'], seg=8, smooth=False).location = (0, 0, .26)
    for k in range(8):
        a = TAU * k / 8 + math.pi / 8
        block(f'KeepWindow_{k}', c, (.22, .05, .38), M['glow'], (math.cos(a) * .97, math.sin(a) * .97, 1.2), (0, 0, a + math.pi / 2), bevel=.01)
    lathe('KeepRoof', c, [(0, 0), (1.1, 0), (.75, .4), (.35, .75), (0, .85)], M['roof'], seg=8, smooth=False).location = (0, 0, 2.01)
    torus('KeepRing', c, 1.08, .045, M['gold'], loc=(0, 0, 2.0), rseg=6, seg=8)
    cluster('Core', c, (0, 0, 2.7), M['crystal'], rng, 6, 1.25, .25)
    star('Star', c, .3, .09, M['gold'], 4, .05, (0, -.2, 4.1), (math.pi / 2, 0, 0))
    banner = R['banner']
    for k, a in enumerate((math.radians(-60), math.radians(-120))):
        banner(f'Banner_{k}', c, M, math.cos(a) * 2.7, math.sin(a) * 2.7, h=1.9, seed=k)
    if ch == 1:
        for k in range(4):
            a = TAU * k / 4; sphere(f'Brazier_{k}', c, .16, M['glow'], (math.cos(a) * 2.15, math.sin(a) * 2.15, 1.3), 12, 8, .8)
    elif ch == 2:
        for k in range(10):
            a = rng.uniform(0, TAU); sphere(f'Coral_{k}', c, rng.uniform(.1, .18), M['rock3'], (math.cos(a) * 2.6, math.sin(a) * 2.6, .3), 12, 8, .7)
    elif ch == 3:
        for k in range(6):
            a = TAU * k / 6 + .3
            tube(f'Vine_{k}', c, [Vector((math.cos(a) * 2.5, math.sin(a) * 2.5, 0)), Vector((math.cos(a) * 2.3, math.sin(a) * 2.3, .7)), Vector((math.cos(a + .2) * 2.15, math.sin(a + .2) * 2.15, 1.15))], .05, M['bark'])
            sphere(f'Moss_{k}', c, .2, M['rock3'], (math.cos(a + .2) * 2.15, math.sin(a + .2) * 2.15, 1.15), 12, 8, .5)
    elif ch == 4:
        for k in range(4):
            a = TAU * k / 4 + math.pi / 4; lathe(f'Snow_{k}', c, [(0, 0), (.58, 0), (.3, .12), (0, .18)], M['rock'], seg=14).location = (math.cos(a) * 2.2, math.sin(a) * 2.2, 2.6)
        lathe('KeepSnow', c, [(0, 0), (.8, 0), (.45, .15), (0, .2)], M['rock'], seg=16).location = (0, 0, 2.35)
    else:
        for k, (r, rot) in enumerate(((1.6, (math.radians(70), 0, .3)), (1.35, (math.radians(55), .4, 1.4)))):
            torus(f'Orbit_{k}', c, r, .03, M['gold'], loc=(0, 0, 2.9), rot=rot, seg=64, rseg=6)


def route_ends(ch):
    new_file()
    M = route_materials(ch)
    spawn(ch, M); base(ch, M)
    if ch in (3, 5): spawn(ch, M, True)
    out = BLENDER_ROOT / 'Environment' / f'Chapter{ch:02d}' / f'C{ch:02d}_ENV_ROUTE_001.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out)


def main():
    import sys
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if args and args[0] == 'ends':   # -- ends [1 2 ...]: the campaign spawn + base blends
        for n in [int(a) for a in args[1:]] or [1, 2, 3, 4, 5]: route_ends(n)
        return
    want = {int(a) for a in args} or {2, 3, 4, 5}   # optional: -- 2 4
    for n, build in ((2, tidelands), (3, verdant), (4, frostvoid), (5, nexus)):
        if n in want: build()


main()
