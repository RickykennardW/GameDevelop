"""Procedural source for The Whispering Ruins (Stage 1-2, Emberfall Expanse): an ancient forest settlement on the
caldera's edge, abandoned for centuries.

    blender -b --factory-startup --python whispering_ruins_structures.py

Builds ArtSource/Blender/Environment/Chapter01/C01_ENV_RUINS_001.blend holding these marked assets, rendered by the
BlenderPipeline exporter (60 degree orthographic camera, Emberfall lights, transparent film). Every placed structure
is its own model (no repeats). Ruins are a pale, weathered limestone the settlement imported, set on Emberfall basalt;
the forest is old growth that took the caldera's edge after the settlement fell: dark bark, deep olive and ash-teal
foliage, hanging moss, a few violet celestial seed-lights (restrained emission).

    Zone A, Forest Entrance
    C01_ENV_RUINS_ANCIENTTREE_001  great ancient tree: buttress roots, broad layered canopy, hanging moss
    C01_ENV_RUINS_TREE_004         medium forest tree, leaning
    C01_ENV_RUINS_ARCH_001         ancient stone archway, ivy over the keystone, one fallen voussoir
    C01_ENV_RUINS_PILLARS_001      broken pillar group with a small violet crystal growth
    C01_ENV_RUINS_WALL_001         overgrown boundary wall with a gap and fallen blocks
    Zone B, Forgotten Settlement
    C01_ENV_RUINS_ANCIENTTREE_002  ancient tree whose roots have swallowed a broken column
    C01_ENV_RUINS_TREE_005         twin-trunk forest tree
    C01_ENV_RUINS_FALLENTREE_001   fallen trunk with torn roots, moss and shelf fungi
    C01_ENV_RUINS_TEMPLE_001       abandoned temple: stepped plinth, colonnade, half-collapsed roof, gold star frieze
    C01_ENV_RUINS_HOUSE_001        collapsed dwelling: three walls, a fallen lintel, roots through the floor
    C01_ENV_RUINS_STATUE_001       weathered robed statue holding a star disc, moss on the shoulders
    C01_ENV_RUINS_COLUMNS_001      fallen colonnade: drums and capitals in the leaf litter
    C01_ENV_RUINS_PLATFORM_001     cracked ceremonial platform with an engraved star circle
    C01_ENV_RUINS_CRYSTALS_001     purple and blue crystal formation with small glowing celestial plants
    Zone C, Ancient Observatory
    C01_ENV_RUINS_ANCIENTTREE_003  tall ancient tree with violet seed-lights, leaning over the observatory
    C01_ENV_RUINS_MACHINERY_001    partially buried astral machinery: geared ring, broken lens arm
    C01_ENV_RUINS_CONDUIT_001      energy conduit pylons with faint violet channels
    C01_ENV_RUINS_OBSERVATORY_001  the Ancient Observatory (modelled at 12.8 m, fitted into the 6.4 m frame; the 12.8 m
                                   frame would show the exporter's shadow-catcher edge lit by its conduit glow): broken dome ribs, armillary ring,
                                   celestial engravings, glowing conduit veins; the signal's origin
    Forest floor (any zone)
    C01_ENV_RUINS_UNDERGROWTH_001 / BOULDERS_001 / STUMP_001 / MUSHROOMS_001  undergrowth, mossy basalt boulders,
                                   an ancient stump with shelf fungi, a ring of faintly glowing mushrooms
    C01_ENV_RUINS_COMMDEVICE_001   inactive celestial communication device: stone pedestal, dark lens, gold
                                   antenna crown (the runtime lights it during the Stage 1-2 finale)

Ground contact z = 0, footprint centred on the origin (pivot 0.5, 0.64). Nothing outside the .blend is written.
"""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

HERE = Path(__file__).resolve().parent
_src = (HERE / 'prologue_structures.py').read_text(encoding='utf-8')
P = {'__file__': str(HERE / 'prologue_structures.py'), '__name__': 'prologue_structures_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'prologue_structures.py'), 'exec'), P)   # helpers only
_ns = P['_ns']
NB, block, lathe, torus, tube, star, crystal, cluster, scatter_rubble = (_ns[k] for k in ('NB', 'block', 'lathe', 'torus', 'tube', 'star', 'crystal', 'cluster', 'scatter_rubble'))
mat_stone, mat_metal, mat_crystal = _ns['mat_stone'], _ns['mat_metal'], _ns['mat_crystal']
marked, rock, taper_tube, limb = P['marked'], P['rock'], P['taper_tube'], P['limb']
sphere = _ns['sphere']
TAU = math.tau
BLENDER_ROOT = Path(__file__).resolve().parents[2]


# ============================================================================ materials
def mat_mossy(name, a, b, moss=(.03, .06, .02), cover=.5, scale=2.4, rough=.85):
    """Weathered stone or bark with moss settling on the up-facing surfaces (Chapter 1 forest edge)."""
    nb = NB(name)
    base = nb.ramp(nb.noise(scale, 10, .6).outputs['Fac'], [(.3, a), (.55, tuple(x * .55 + y * .45 for x, y in zip(a, b))), (.78, b)])
    v = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=scale * 2.0); nb.link(nb.co, v.inputs['Vector'])
    crack = nb.mrange(v.outputs['Distance'], 0, .025, 1, 0)
    base = nb.mixc(nb.math('MULTIPLY', crack, .6), base, tuple(x * .25 for x in a))
    g = nb.n('ShaderNodeNewGeometry'); sep = nb.n('ShaderNodeSeparateXYZ'); nb.link(g.outputs['Normal'], sep.inputs[0])
    up = nb.mrange(sep.outputs['Z'], .25, .75)
    m = nb.math('MULTIPLY', up, nb.mrange(nb.noise(7.5, 10, .72).outputs['Fac'], .52 - cover * .2, .66 - cover * .2))
    col = nb.mixc(nb.math('MULTIPLY', m, .75), base, moss)
    col = nb.mixc(nb.math('MULTIPLY', nb.cavity(.44, .52), .25), col, tuple(x * .45 for x in a), 'MULTIPLY')
    h = nb.math('SUBTRACT', nb.noise(scale * 5, 8, .6).outputs['Fac'], nb.math('MULTIPLY', crack, .8))
    return nb.bsdf(col, rough, 0.0, nb.bump(h, .5))


def mat_bark(name, a=(.022, .016, .012), b=(.075, .058, .045), moss=(.028, .05, .018), cover=.35):
    """Old bark: vertical fibrous grain (stretched noise), dark furrows, moss on the upper side."""
    nb = NB(name)
    mp = nb.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6.0, 6.0, 1.2); nb.link(nb.co, mp.inputs['Vector'])
    n = nb.n('ShaderNodeTexNoise', Scale=4.0, Detail=12, Roughness=.65); nb.link(mp.outputs['Vector'], n.inputs['Vector'])
    fur = nb.mrange(n.outputs['Fac'], .42, .6)
    col = nb.mixc(fur, a, b)
    g = nb.n('ShaderNodeNewGeometry'); sep = nb.n('ShaderNodeSeparateXYZ'); nb.link(g.outputs['Normal'], sep.inputs[0])
    m = nb.math('MULTIPLY', nb.mrange(sep.outputs['Z'], .1, .7), nb.mrange(nb.noise(6, 6, .7).outputs['Fac'], .55 - cover * .3, .62 - cover * .3))
    col = nb.mixc(m, col, moss)
    return nb.bsdf(col, .9, 0.0, nb.bump(n.outputs['Fac'], .8))


def mat_foliage(name, dark, mid, light, seed=0.0):
    """Foliage clumps: per-clump hue variation (object random); a fine Voronoi cell pattern breaks each clump into
    individual leaves (dark gaps between them, leaf-scale bump), so the canopy reads as foliage, never as smooth balls."""
    nb = NB(name)
    info = nb.n('ShaderNodeObjectInfo')
    tint = nb.ramp(info.outputs['Random'], [(0.0, dark), (.5, mid), (1.0, light)])
    v = nb.n('ShaderNodeTexVoronoi', Scale=52.0); nb.link(nb.co, v.inputs['Vector'])
    gap = nb.mrange(v.outputs['Distance'], .15, .55, 0.0, 1.0)
    col = nb.mixc(nb.math('MULTIPLY', gap, .8), tint, tuple(x * .25 for x in dark))
    fine = nb.noise(90.0, 3, .6)
    col = nb.mixc(nb.mrange(fine.outputs['Fac'], .4, .7, 0.0, .35), col, light)
    h = nb.math('SUBTRACT', nb.math('MULTIPLY', fine.outputs['Fac'], .3), v.outputs['Distance'])
    return nb.bsdf(col, .72, 0.0, nb.bump(h, .8, .01), sheen=.3)


def ruins_materials():
    M = P['volcanic_materials'](P['materials']())
    M['lime'] = mat_mossy('C01_WR_Limestone', (.13, .12, .1), (.38, .35, .3), (.06, .07, .035), .35)
    M['lime_old'] = mat_mossy('C01_WR_Limestone_Old', (.1, .092, .08), (.29, .27, .23), (.05, .062, .03), .55)
    M['basalt'] = mat_mossy('C01_WR_Basalt', (.03, .026, .025), (.12, .1, .095), (.04, .05, .026), .35, 3.0)
    M['bark'] = mat_bark('C01_WR_Bark')
    M['bark_old'] = mat_bark('C01_WR_Bark_Old', (.03, .024, .02), (.1, .085, .07), (.03, .055, .02), .55)
    M['leaf_a'] = mat_foliage('C01_WR_Foliage_A', (.016, .03, .008), (.04, .065, .018), (.08, .1, .03))       # deep olive
    M['leaf_b'] = mat_foliage('C01_WR_Foliage_B', (.016, .03, .016), (.035, .06, .032), (.065, .09, .05))     # ash-green
    M['leaf_c'] = mat_foliage('C01_WR_Foliage_C', (.03, .03, .01), (.06, .055, .02), (.09, .075, .03))       # ember-dried
    M['moss'] = mat_foliage('C01_WR_HangingMoss', (.035, .04, .022), (.06, .065, .035), (.085, .09, .05))
    M['ivy'] = mat_foliage('C01_WR_Ivy', (.012, .026, .008), (.03, .05, .016), (.055, .075, .025))
    M['fungus'] = NB('C01_WR_Fungus').bsdf((.13, .09, .055), .75, 0.0, None)
    M['seedlight'] = mat_crystal('C01_WR_SeedLight', (.3, .14, .5), (.6, .32, 1.0), 1.1)
    M['violet'] = mat_crystal('C01_WR_Crystal_Violet', (.26, .1, .5), (.55, .26, 1.0), 1.6)
    M['blue'] = mat_crystal('C01_WR_Crystal_Blue', (.08, .2, .45), (.25, .6, 1.0), 1.4)
    M['conduit'] = NB('C01_WR_Conduit').bsdf((.12, .06, .22), .3, 0.0, None, (.5, .24, 1.0), .7)
    M['conduit_dim'] = NB('C01_WR_ConduitDim').bsdf((.04, .03, .06), .45, .3, None, (.45, .25, 1.0), .12)
    M['lens'] = NB('C01_WR_DarkLens').bsdf((.01, .012, .025), .05, 0.0, None, coat=1.0)
    M['bronze'] = mat_metal('C01_WR_Bronze', (.3, .2, .1), .5, 1.0, .6, ((.04, .07, .05), .7))    # verdigris
    M['gold'] = mat_metal('C01_WR_Gold_Old', (.48, .34, .15), .5, .9, .55, ((.05, .06, .04), .7))
    M['soil'] = mat_mossy('C01_WR_Soil', (.02, .016, .012), (.06, .048, .035), (.025, .045, .015), .4, 5.0, .95)
    return M


# ============================================================================ geometry helpers
def blob(name, coll, mat, loc, size, seed, rough=.45, sub=3):
    """Leaf clump: a noise-displaced icosphere with a crinkled, broken silhouette (reads as a mass of leaves)."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    off = Vector((seed * 3.7, seed * 1.3, seed * 2.1))
    for v in bm.verts:
        p = v.co * 1.6 + off
        k = 1 + noise.noise(p) * rough + noise.noise(p * 3.1) * rough * .55 + noise.noise(p * 7.0) * rough * .3
        v.co = Vector((v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2] * k))
    o = _ns['obj'](name, coll, bm, mat, smooth=True); o.location = loc
    return o


def canopy(prefix, c, M, rng, anchors, spread, count, mats=('leaf_a', 'leaf_b'), lift=0.0, size=(.2, .34)):
    """Layered canopy: many small clumps around branch tips, denser and higher in the middle, never one big ball."""
    k = 0
    for ax, ay, az in anchors:
        for _ in range(int(count * 2.4)):
            a = rng.uniform(0, TAU); d = rng.uniform(0, spread) ** .8
            x, y = ax + math.cos(a) * d, ay + math.sin(a) * d * .9
            z = az + lift + rng.uniform(-.25, .35) - d * .25
            s = rng.uniform(*size)
            blob(f'{prefix}_{k}', c, M[mats[k % len(mats)]], (x, y, z), (s, s * rng.uniform(.85, 1.1), s * rng.uniform(.5, .7)), rng.uniform(0, 99), .62)
            k += 1


def tree(asset, desc, M, seed, height, girth, crown, spread, clumps, lean=(0, 0), moss=6, lights=0, buttress=6,
         mats=('leaf_a', 'leaf_b'), extra=None):
    c = marked(asset, 'structure512', desc)
    rng = random.Random(seed); out = []
    bark = {'charred': M['bark']}
    limb('Trunk', c, bark, rng, (0, 0, -.05), (lean[0], lean[1], 1), height, girth, 2, out, 7, .08)
    lathe('Flare', c, [(0, 0), (girth * 1.9, 0), (girth * 1.35, .14), (girth * 1.05, .45), (girth * .95, .75), (0, .75)], M['bark'], seg=12)
    for k in range(buttress):   # buttress roots gripping the ground and old stones
        a = TAU * k / buttress + rng.uniform(-.3, .3); L = rng.uniform(.5, .85) * girth / .32
        pts = [Vector((math.cos(a) * girth * .55, math.sin(a) * girth * .55, .55))]
        for i in range(1, 6):
            b = a + rng.uniform(-.2, .2) * i / 5; r = girth * .55 + L * i / 5
            pts.append(Vector((math.cos(b) * r, math.sin(b) * r * .9, max(-.05, .55 - i * .13))))
        taper_tube(f'Root_{k}', c, pts, [girth * .6, girth * .48, girth * .36, girth * .25, girth * .15, girth * .07], M['bark'], 7, k)
    tips = sorted([pts[-1] for pts, _ in out], key=lambda q: -q.z)[:crown]
    top = max((q.z for q in tips), default=height)
    anchors = [(q.x, q.y, min(q.z, top)) for q in tips] + [(lean[0] * height * .7, lean[1] * height * .7, top - .15)]
    canopy('Leaf', c, M, rng, anchors, spread, clumps, mats)
    for k in range(moss):   # hanging moss strands from the lower crown
        q = rng.choice(tips); x, y, z = q.x + rng.uniform(-.3, .3), q.y + rng.uniform(-.3, .3), q.z - .3
        L = rng.uniform(.5, 1.0)
        tube(f'Moss_{k}', c, [Vector((x, y, z)), Vector((x + .03, y, z - L * .5)), Vector((x + .05, y + .02, z - L))], .035, M['moss'], 6)
    for k in range(lights):
        q = rng.choice(tips); a = rng.uniform(0, TAU)
        sphere(f'Seed_{k}', c, .055, M['seedlight'], (q.x + math.cos(a) * .5, q.y + math.sin(a) * .5 - .2, q.z - .35))
    scatter_rubble('Litter', c, M['soil'], rng, 8, girth + .4, girth + 1.6, (.04, .1))
    if extra: extra(c, rng)
    return c


def column(prefix, c, M, x, y, h, r=.28, broken=True, mat='lime', fluted=True, seed=0):
    rng = random.Random(seed)
    lathe(f'{prefix}_Base', c, [(0, 0), (r * 1.45, 0), (r * 1.45, .16), (r * 1.2, .22), (0, .22)], M[mat], seg=24).location = (x, y, 0)
    prof = [(0, 0), (r, 0), (r * .94, h), (0, h)]
    o = lathe(f'{prefix}_Shaft', c, prof, M[mat], seg=20 if fluted else 16); o.location = (x, y, .2)
    if broken:   # jagged break: a few chipped blocks on top
        for k in range(3):
            block(f'{prefix}_Break_{k}', c, (r * .9, r * .7, .12), M[mat], (x + rng.uniform(-.08, .08), y + rng.uniform(-.08, .08), .2 + h + .04), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, 3)), rough=.04, seed=seed + k)
    else:
        lathe(f'{prefix}_Cap', c, [(0, 0), (r * 1.1, 0), (r * 1.5, .16), (r * 1.5, .3), (0, .3)], M[mat], seg=24).location = (x, y, .2 + h)


def ivy(prefix, c, M, rng, x0, x1, y, z0, z1, n):
    for k in range(n):
        x = rng.uniform(x0, x1); top = rng.uniform(z0, z1)
        pts = [Vector((x + math.sin(t * 5 + k) * .08, y - .05, top - t * top)) for t in [i / 5 for i in range(6)]]
        tube(f'{prefix}_{k}', c, pts, .018, M['bark'], 4)
        for j in range(5):
            blob(f'{prefix}_Leaf_{k}_{j}', c, M['ivy'], (x + rng.uniform(-.1, .1), y - .07, top - rng.uniform(0, top * .85)), (.1, .05, .09), rng.uniform(0, 50), .55, 2)


def glow_plants(prefix, c, M, rng, cx, cy, r, n):
    for k in range(n):
        a = rng.uniform(0, TAU); d = rng.uniform(0, r); x, y = cx + math.cos(a) * d, cy + math.sin(a) * d * .85
        h = rng.uniform(.12, .26)
        tube(f'{prefix}_Stem_{k}', c, [Vector((x, y, 0)), Vector((x + .02, y, h * .6)), Vector((x + .04, y - .01, h))], .01, M['ivy'], 4)
        sphere(f'{prefix}_Bud_{k}', c, .03, M['seedlight'] if k % 3 else M['blue'], (x + .04, y - .01, h + .02))


# ============================================================================ Zone A: Forest Entrance
def zone_a(M):
    tree('C01_ENV_RUINS_ANCIENTTREE_001', 'Stage 1-2: great ancient tree with buttress roots, layered canopy and hanging moss',
         M, 1201, 3.0, .42, 8, 1.15, 9, moss=9, buttress=7)
    tree('C01_ENV_RUINS_TREE_004', 'Stage 1-2: medium forest tree leaning toward the old road', M, 1241, 2.5, .26, 6, .9, 7,
         lean=(.18, -.06), moss=4, buttress=5, mats=('leaf_a', 'leaf_c'))

    # archway: two piers, a round arch of voussoirs (one fallen), ivy over the keystone
    c = marked('C01_ENV_RUINS_ARCH_001', 'structure512', 'Stage 1-2: ancient stone archway, overgrown, one voussoir fallen')
    rng = random.Random(1211)
    for s in (-1, 1):
        for j in range(5):
            block(f'Pier_{s}_{j}', c, (.62, .55, .4), M['lime'], (s * 1.25, 0, .2 + j * .41), (0, 0, rng.uniform(-.03, .03)), rough=.035, seed=j + s * 9, sub=1)
        block(f'Plinth_{s}', c, (.8, .72, .22), M['lime_old'], (s * 1.25, 0, .11), rough=.03, seed=30 + s)
    n = 11
    for k in range(n):
        if k == 7: continue   # the fallen voussoir
        a = math.pi * k / (n - 1); x, z = math.cos(a) * 1.25, 2.25 + math.sin(a) * 1.0
        block(f'Vous_{k}', c, (.42, .52, .3), M['lime'], (x, 0, z), (0, -(a - math.pi / 2), 0), rough=.03, seed=50 + k)
    block('Fallen', c, (.42, .52, .3), M['lime_old'], (.7, -.9, .16), (.4, .2, 1.1), rough=.04, seed=77)
    star('Keystone', c, .16, .05, M['gold'], 4, .02, (0, -.28, 3.2), (math.pi / 2, 0, 0))
    ivy('IvyL', c, M, rng, -1.55, -.95, -.32, 1.6, 2.9, 4); ivy('IvyR', c, M, rng, .95, 1.55, -.32, 1.2, 2.6, 3)
    canopy('Overgrowth', c, M, rng, [(-.6, 0, 3.15), (.4, .1, 3.25)], .45, 5, ('ivy', 'leaf_a'), size=(.18, .3))
    scatter_rubble('Rubble', c, M['lime_old'], rng, 10, 1.4, 2.3, (.05, .13))

    # broken pillar group with a small violet crystal growth between them
    c = marked('C01_ENV_RUINS_PILLARS_001', 'structure512', 'Stage 1-2: broken overgrown pillars with a violet crystal growth')
    rng = random.Random(1221)
    for k, (x, y, h) in enumerate(((-1.1, .3, 2.1), (.15, .55, 1.3), (1.15, .1, 2.6), (-.2, -.6, .55))):
        column(f'Col_{k}', c, M, x, y, h, .27, True, 'lime' if k % 2 == 0 else 'lime_old', seed=k * 7)
    cluster('Crystal', c, (.35, -.2, .05), M['violet'], rng, 5, .7, .45)
    ivy('Ivy', c, M, rng, -1.3, 1.3, 0, .6, 1.9, 6)
    glow_plants('Glow', c, M, rng, 0, -.4, 1.4, 9)
    scatter_rubble('Rubble', c, M['lime_old'], rng, 9, 1.2, 2.1, (.05, .14))

    # overgrown boundary wall with a gap and fallen blocks
    c = marked('C01_ENV_RUINS_WALL_001', 'structure512', 'Stage 1-2: overgrown boundary wall with a gap and fallen blocks')
    rng = random.Random(1231)
    for i in range(8):
        if i in (3, 4): rows = 1
        else: rows = 4 - (i % 3 == 0) - (i == 7) * 2
        for j in range(rows):
            block(f'Course_{i}_{j}', c, (.5, .45, .34), M['lime' if (i + j) % 3 else 'lime_old'], (-1.9 + i * .52, .2, .17 + j * .35), (0, 0, rng.uniform(-.05, .05)), rough=.03, seed=i * 5 + j)
    for k in range(6):
        block(f'Fallen_{k}', c, (.48, .42, .32), M['lime_old'], (rng.uniform(-1.4, 1.4), rng.uniform(-.5, -1.3), .14), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, 3)), rough=.04, seed=40 + k)
    ivy('Ivy', c, M, rng, -2.0, 2.0, -.05, .7, 1.35, 10)
    canopy('Shrub', c, M, rng, [(1.7, -.4, .35), (-1.8, -.5, .3)], .4, 4, ('leaf_a', 'ivy'), size=(.2, .32))
    glow_plants('Glow', c, M, rng, 0, -.8, .8, 5)


# ============================================================================ Zone B: Forgotten Settlement
def zone_b(M):
    def swallowed(c, rng):   # a broken column held up by the roots
        column('Held', c, M, .9, -.55, 1.1, .26, True, 'lime_old', seed=3)
        for k in range(4):
            a = k * 1.6
            pts = [Vector((.9 + math.cos(a + t * 2.4) * .32, -.55 + math.sin(a + t * 2.4) * .3, 1.2 - t * 1.25)) for t in [i / 6 for i in range(7)]]
            taper_tube(f'Grip_{k}', c, pts, [.09, .08, .07, .06, .05, .04, .03], M['bark'], 6, k)
    tree('C01_ENV_RUINS_ANCIENTTREE_002', 'Stage 1-2: ancient tree whose roots have swallowed a broken column', M, 1301, 2.8, .4, 8, 1.1, 8,
         lean=(-.06, .05), moss=7, buttress=6, mats=('leaf_b', 'leaf_a'), extra=swallowed)

    def twin(c, rng):
        out = []
        limb('Second', c, {'charred': M['bark']}, rng, (.25, .1, .2), (.35, .08, 1), 2.1, .2, 2, out, 6, .1)
        tips = [pts[-1] for pts, _ in out if pts[-1].z > 1.2][:5]
        canopy('SecondLeaf', c, M, rng, [(q.x, q.y, q.z) for q in tips], .8, 6, ('leaf_a', 'leaf_b'))
    tree('C01_ENV_RUINS_TREE_005', 'Stage 1-2: twin-trunk forest tree', M, 1311, 2.3, .24, 5, .85, 6, lean=(-.12, 0), moss=3, buttress=4, extra=twin)

    # fallen trunk: torn root plate at one end, moss along the top, shelf fungi
    c = marked('C01_ENV_RUINS_FALLENTREE_001', 'structure512', 'Stage 1-2: fallen ancient trunk with torn roots, moss and shelf fungi')
    rng = random.Random(1321)
    pts = [Vector((-2.1 + i * .7, .12 * math.sin(i), .38 - i * .02)) for i in range(7)]
    taper_tube('Trunk', c, pts, [.42, .4, .37, .34, .3, .26, .2], M['bark_old'], 12, 1)
    for k in range(9):
        a = TAU * k / 9; L = rng.uniform(.5, .95)
        taper_tube(f'Torn_{k}', c, [Vector((-2.1, 0, .38)), Vector((-2.3, math.cos(a) * L * .6, .38 + math.sin(a) * L * .6)), Vector((-2.4, math.cos(a) * L, .38 + math.sin(a) * L))],
                   [.12, .07, .03], M['bark_old'], 6, k)
    lathe('RootPlate', c, [(0, 0), (.9, 0), (.8, .12), (0, .14)], M['soil'], seg=18).location = (-2.35, 0, .0)
    for k in range(10):
        blob(f'Moss_{k}', c, M['ivy'], (-1.8 + k * .4, rng.uniform(-.1, .1), .7 + rng.uniform(-.04, .05)), (.22, .18, .08), rng.uniform(0, 50), .5, 1)
    for k in range(6):
        x = rng.uniform(-1.4, 1.6)
        o = lathe(f'Shelf_{k}', c, [(0, 0), (.2, 0), (.19, .015), (0, .03)], M['fungus'], seg=14, arc=math.pi, a0=math.pi); o.location = (x, -.3, rng.uniform(.3, .55))   # half-disc bracket on the bark
    glow_plants('Glow', c, M, rng, .3, -.8, 1.2, 6)
    scatter_rubble('Bark', c, M['soil'], rng, 8, .6, 2.2, (.04, .09))

    # temple: stepped plinth, eight columns (three fallen), half-collapsed roof, gold star frieze, steps toward -Y
    c = marked('C01_ENV_RUINS_TEMPLE_001', 'structure512', 'Stage 1-2: abandoned temple, colonnade and half-collapsed roof')
    rng = random.Random(1331)
    for j, (w, d) in enumerate(((4.3, 3.2), (3.9, 2.85), (3.5, 2.5))):
        block(f'Step_{j}', c, (w, d, .16), M['lime_old' if j == 0 else 'lime'], (0, .2, .08 + j * .16), rough=.02, seed=j, sub=2)
    cols = [(-1.45, -.7), (-.48, -.7), (.48, -.7), (1.45, -.7), (-1.45, 1.1), (-.48, 1.1), (.48, 1.1), (1.45, 1.1)]
    for k, (x, y) in enumerate(cols):
        if k in (2, 6): continue   # fallen
        h = 2.0 if k not in (3, 7) else 1.2
        column(f'Col_{k}', c, M, x, y, h, .2, k in (3, 7), 'lime', seed=k)
    for k, (x, y, rz) in enumerate(((.7, -1.7, .4), (1.6, 2.0, 1.2))):
        o = lathe(f'Drum_{k}', c, [(0, 0), (.2, 0), (.2, 1.3), (0, 1.3)], M['lime_old'], seg=16); o.location = (x, y, .2); o.rotation_euler = (0, math.pi / 2, rz)
    block('Entab_L', c, (2.4, .45, .28), M['lime'], (-.48, -.7, 2.68), rough=.02, seed=21)
    block('Entab_B', c, (2.4, .45, .28), M['lime'], (-.48, 1.1, 2.68), rough=.02, seed=22)
    for k in range(6): star(f'Frieze_{k}', c, .09, .03, M['gold'], 4, .015, (-1.45 + k * .38, -.94, 2.68), (math.pi / 2, 0, 0))
    o = block('Roof', c, (2.6, 2.2, .14), M['basalt'], (-.55, .2, 2.95), (.0, .1, 0), rough=.03, seed=23); o.rotation_euler = (.06, .12, 0)
    block('RoofFallen', c, (1.4, 1.2, .14), M['basalt'], (1.4, .4, .35), (.5, .3, .2), rough=.04, seed=24)
    lathe('Altar', c, [(0, 0), (.35, 0), (.3, .5), (.4, .58), (0, .58)], M['lime'], seg=8).location = (0, .2, .56)
    crystal('AltarCrystal', c, Vector((0, .2, 1.12)), (0, 0, 1), .45, .1, M['violet'], 6, rng)
    ivy('Ivy', c, M, rng, -2.0, 2.0, -.95, .8, 2.5, 6)
    canopy('Overgrowth', c, M, rng, [(-1.2, .2, 3.1), (1.8, -.4, .5)], .6, 6, ('ivy', 'leaf_a'), size=(.2, .35))
    scatter_rubble('Rubble', c, M['lime_old'], rng, 14, 2.3, 2.9, (.05, .14))

    # collapsed dwelling
    c = marked('C01_ENV_RUINS_HOUSE_001', 'structure512', 'Stage 1-2: collapsed dwelling, roots through the floor')
    rng = random.Random(1341)
    block('Floor', c, (2.8, 2.4, .12), M['lime_old'], (0, 0, .06), rough=.02, seed=1, sub=2)
    walls = [((-1.3, 0, 0), 2.3, 1.5), ((0, 1.12, math.pi / 2), 2.6, 1.9), ((1.3, .2, 0), 1.7, 1.0)]
    for k, ((x, y, rz), L, H) in enumerate(walls):
        n = int(L / .45)
        for i in range(n):
            hh = H * (1 - (i / n) * rng.uniform(.1, .6)) if k != 1 else H * (.6 + .4 * math.sin(i))
            for j in range(int(hh / .32)):
                off = -L / 2 + i * .45 + .22
                px, py = (x, y + off) if rz == 0 else (x + off, y)
                block(f'W{k}_{i}_{j}', c, (.42, .3, .3) if rz == 0 else (.3, .42, .3), M['lime' if (i + j) % 2 else 'lime_old'], (px, py, .17 + j * .31), rough=.03, seed=k * 50 + i * 5 + j)
    block('Lintel', c, (1.5, .3, .22), M['basalt'], (.2, -.9, .2), (0, .25, .3), rough=.04, seed=91)
    for k in range(5):
        a = rng.uniform(0, TAU)
        pts = [Vector((math.cos(a) * .2, math.sin(a) * .2, .12 + t * .05)) .lerp(Vector((math.cos(a) * 1.6, math.sin(a) * 1.4, .02)), t) for t in [i / 5 for i in range(6)]]
        taper_tube(f'Root_{k}', c, pts, [.08, .07, .06, .05, .04, .02], M['bark'], 6, k)
    canopy('Overgrowth', c, M, rng, [(-1.2, .9, 1.7), (.1, 1.1, 1.9)], .5, 5, ('ivy', 'leaf_b'), size=(.2, .32))
    scatter_rubble('Rubble', c, M['lime_old'], rng, 12, .3, 1.3, (.05, .14))

    # weathered statue
    c = marked('C01_ENV_RUINS_STATUE_001', 'structure512', 'Stage 1-2: weathered robed statue holding a star disc')
    rng = random.Random(1351)
    block('Plinth', c, (1.0, 1.0, .5), M['lime_old'], (0, 0, .25), rough=.03, seed=1, sub=2)
    lathe('Robe', c, [(0, 0), (.42, 0), (.36, .8), (.26, 1.45), (.2, 1.6), (0, 1.6)], M['lime'], seg=14).location = (0, 0, .5)
    lathe('Head', c, [(0, 0), (.1, 0), (.15, .12), (.13, .28), (0, .34)], M['lime'], seg=12).location = (0, 0, 2.1)
    lathe('Hood', c, [(0, 0), (.2, 0), (.19, .2), (.12, .36), (0, .4)], M['lime_old'], seg=12).location = (0, .03, 2.06)
    for s in (-1, 1):
        tube(f'Arm_{s}', c, [Vector((s * .25, 0, 1.85)), Vector((s * .3, -.2, 1.55)), Vector((s * .1, -.35, 1.45))], .07, M['lime'])
    torus('Disc', c, .22, .03, M['gold'], loc=(0, -.4, 1.5), rot=(math.pi / 2, 0, 0), seg=24, rseg=6)
    star('DiscStar', c, .17, .05, M['gold'], 4, .02, (0, -.42, 1.5), (math.pi / 2, 0, 0))
    for s in (-1, 1): blob(f'MossShoulder_{s}', c, M['ivy'], (s * .2, .05, 2.02), (.16, .14, .07), s * 3 + 9, .5, 1)
    ivy('Ivy', c, M, rng, -.45, .45, -.5, .4, .5, 4)
    glow_plants('Glow', c, M, rng, 0, -.4, 1.0, 7)
    scatter_rubble('Rubble', c, M['lime_old'], rng, 8, .8, 1.6, (.05, .12))

    # fallen colonnade
    c = marked('C01_ENV_RUINS_COLUMNS_001', 'structure512', 'Stage 1-2: fallen colonnade, drums and capitals in the leaf litter')
    rng = random.Random(1361)
    for k, (x, y, rz, L) in enumerate(((-1.0, .3, .3, 1.6), (.6, .7, -.2, 1.2), (.2, -.6, 1.3, 1.0))):
        o = lathe(f'Drum_{k}', c, [(0, 0), (.27, 0), (.27, L), (0, L)], M['lime' if k else 'lime_old'], seg=18); o.location = (x, y, .26); o.rotation_euler = (0, math.pi / 2, rz)
    for k, (x, y) in enumerate(((1.6, -.2), (-1.9, -.5))):
        lathe(f'Capital_{k}', c, [(0, 0), (.3, 0), (.42, .14), (.42, .3), (0, .3)], M['lime'], seg=18).location = (x, y, 0)
    column('Stump', c, M, -.1, 1.1, .5, .27, True, 'lime_old', seed=5)
    for k in range(9): blob(f'Moss_{k}', c, M['ivy'], (rng.uniform(-1.6, 1.6), rng.uniform(-.6, .9), .5), (.2, .16, .07), rng.uniform(0, 50), .5, 1)
    glow_plants('Glow', c, M, rng, 0, 0, 2.0, 6)
    scatter_rubble('Rubble', c, M['lime_old'], rng, 10, .4, 2.2, (.05, .12))

    # ceremonial platform with an engraved star circle
    c = marked('C01_ENV_RUINS_PLATFORM_001', 'structure512', 'Stage 1-2: cracked ceremonial platform with an engraved star circle')
    rng = random.Random(1371)
    for k in range(8):   # octagon slabs, a few tilted (cracked)
        a = TAU * k / 8
        o = lathe(f'Slab_{k}', c, [(0, 0), (2.0, 0), (2.0, .18), (0, .18)], M['lime' if k % 3 else 'lime_old'], seg=8, arc=TAU / 8, a0=a, cap=True, smooth=False)
        if k in (2, 5): o.rotation_euler = (rng.uniform(-.06, .06), rng.uniform(-.06, .06), 0); o.location = (0, 0, .03)
    torus('Ring', c, 1.4, .025, M['gold'], loc=(0, 0, .19), seg=48, rseg=6, flat=.4)
    torus('RingIn', c, .9, .02, M['gold'], loc=(0, 0, .19), seg=40, rseg=6, flat=.4)
    star('Glyph', c, .75, .2, M['gold'], 8, .02, (0, 0, .19))
    for k in range(12):
        a = TAU * k / 12
        star(f'Mark_{k}', c, .1, .03, M['gold'], 4, .015, (math.cos(a) * 1.68, math.sin(a) * 1.68, .19))
    for k in range(10): blob(f'Moss_{k}', c, M['ivy'], (rng.uniform(-1.7, 1.7), rng.uniform(-1.5, 1.5), .19), (.2, .17, .04), rng.uniform(0, 50), .5, 1)
    for s in (-1, 1): column(f'Post_{s}', c, M, s * 1.9, .9, .8 if s < 0 else .35, .18, True, 'lime_old', seed=s + 4)

    # crystal formation with glowing celestial plants
    c = marked('C01_ENV_RUINS_CRYSTALS_001', 'structure512', 'Stage 1-2: purple and blue crystal formation with glowing celestial plants')
    rng = random.Random(1381)
    rock('Bed', c, M['basalt'], (0, 0, 0), (1.3, 1.0, .35), 13, .3)
    cluster('Violet', c, (-.35, .1, .2), M['violet'], rng, 7, 1.25, .5)
    cluster('Blue', c, (.6, -.25, .15), M['blue'], rng, 5, .85, .45)
    cluster('Small', c, (-1.1, -.5, .05), M['violet'], rng, 3, .45, .4)
    glow_plants('Glow', c, M, rng, 0, -.3, 1.7, 14)
    scatter_rubble('Shards', c, M['basalt'], rng, 8, 1.1, 1.8, (.04, .09))


# ============================================================================ Zone C: Ancient Observatory
def zone_c(M):
    tree('C01_ENV_RUINS_ANCIENTTREE_003', 'Stage 1-2: tall ancient tree with violet seed-lights, leaning over the observatory', M, 1401, 3.2, .36, 7, 1.05, 8,
         lean=(-.1, .12), moss=8, lights=0, buttress=6, mats=('leaf_b', 'leaf_a', 'leaf_c'),
         extra=lambda c, rng: [sphere(f'SeedLight_{k}', c, .06, M['seedlight'], (rng.uniform(-1.1, .9), rng.uniform(-.6, .9), rng.uniform(2.2, 3.1))) for k in range(9)])

    # partially buried machinery: a geared ring half in the ground, a broken lens arm, conduit stubs
    c = marked('C01_ENV_RUINS_MACHINERY_001', 'structure512', 'Stage 1-2: partially buried astral machinery, geared ring and broken lens arm')
    rng = random.Random(1411)
    o = torus('Ring', c, 1.25, .16, M['bronze'], loc=(0, .3, .35), rot=(math.radians(70), 0, .3), seg=48, rseg=10)
    for k in range(24):   # gear teeth
        a = TAU * k / 24
        t = block(f'Tooth_{k}', c, (.12, .14, .12), M['bronze'], (0, 0, 0)); t.parent = o; t.location = (math.cos(a) * 1.43, math.sin(a) * 1.43, 0); t.rotation_euler = (0, 0, a)
    rock('Mound', c, M['soil'], (0, -.2, 0), (1.8, 1.0, .35), 21, .3)
    tube('Arm', c, [Vector((.6, -.3, .2)), Vector((1.1, -.6, .9)), Vector((1.4, -.4, 1.3))], .09, M['bronze'])
    torus('LensRim', c, .25, .05, M['gold'], loc=(1.45, -.42, 1.38), rot=(1.1, 0, .4), seg=24, rseg=6)
    sphere('Lens', c, .2, M['lens'], (1.45, -.42, 1.38))
    for k in range(3):
        tube(f'Conduit_{k}', c, [Vector((-1.4 + k * .3, -.5, .05)), Vector((-1.2 + k * .3, -.8, .25)), Vector((-1.0 + k * .3, -1.2, .02))], .05, M['conduit_dim'])
    for k in range(8): blob(f'Moss_{k}', c, M['ivy'], (rng.uniform(-1.4, 1.4), rng.uniform(-.6, .7), .4), (.2, .16, .06), rng.uniform(0, 50), .5, 1)
    scatter_rubble('Rubble', c, M['lime_old'], rng, 10, 1.4, 2.2, (.05, .12))

    # conduit pylons
    c = marked('C01_ENV_RUINS_CONDUIT_001', 'structure512', 'Stage 1-2: ancient energy conduit pylons with faint violet channels')
    rng = random.Random(1421)
    for k, (x, y, h) in enumerate(((-1.2, .2, 1.9), (0, .6, 2.4), (1.25, .0, 1.6))):
        block(f'Foot_{k}', c, (.6, .6, .25), M['lime_old'], (x, y, .125), rough=.03, seed=k)
        o = lathe(f'Pylon_{k}', c, [(0, 0), (.2, 0), (.12, h), (0, h + .25)], M['basalt'], seg=6, smooth=False); o.location = (x, y, .25)
        lathe(f'Channel_{k}', c, [(0, 0), (.21, 0), (.13, h * .9), (0, h * .9)], M['conduit'], seg=6, arc=.5, a0=-math.pi / 2 - .25, smooth=False).location = (x, y, .3)
        torus(f'Band_{k}', c, .19, .03, M['gold'], loc=(x, y, .25 + h * .4), seg=16, rseg=6)
        crystal(f'Tip_{k}', c, Vector((x, y, .25 + h + .2)), (0, 0, 1), .3, .07, M['violet'], 5, rng)
    tube('Link_0', c, [Vector((-1.2, .2, .1)), Vector((-.6, -.1, .02)), Vector((0, .6, .1))], .04, M['conduit'])
    tube('Link_1', c, [Vector((0, .6, .1)), Vector((.6, .1, .02)), Vector((1.25, 0, .1))], .04, M['conduit'])
    glow_plants('Glow', c, M, rng, 0, -.5, 1.6, 8)
    scatter_rubble('Rubble', c, M['basalt'], rng, 10, 1.3, 2.2, (.05, .12))

    # the Ancient Observatory (structure1024, 12.8 m frame)
    c = marked('C01_ENV_RUINS_OBSERVATORY_001', 'structure512', 'Stage 1-2: the Ancient Observatory, broken dome, armillary ring, celestial engravings and glowing conduit veins')
    rng = random.Random(1431)
    lathe('Base', c, [(0, 0), (4.2, 0), (4.2, .25), (4.0, .32), (3.6, .32), (3.6, .55), (0, .55)], M['lime_old'], seg=16, smooth=False)
    for k in range(16):   # engraved rim stones
        a = TAU * k / 16
        star(f'Engrave_{k}', c, .16, .05, M['gold'], 4, .015, (math.cos(a) * 3.85, math.sin(a) * 3.85, .33))
    torus('ConduitRing', c, 3.0, .06, M['conduit'], loc=(0, 0, .56), seg=64, rseg=8, flat=.5)
    for k in range(6):
        a = TAU * k / 6 + .3
        tube(f'Vein_{k}', c, [Vector((math.cos(a) * 1.0, math.sin(a) * 1.0, .57)), Vector((math.cos(a + .2) * 2.0, math.sin(a + .2) * 2.0, .57)), Vector((math.cos(a) * 3.0, math.sin(a) * 3.0, .57))], .045, M['conduit'])
    lathe('Wall', c, [(3.3, .55), (3.6, .55), (3.55, 2.2), (3.25, 2.2)], M['lime'], seg=24, arc=TAU * .62, a0=math.radians(10), smooth=False)   # broken drum (open to the south)
    for k in range(7):   # broken dome ribs rising from the wall
        a = math.radians(20) + k * TAU * .62 / 7
        L = rng.uniform(.4, 1.0)
        pts = [Vector((math.cos(a) * 3.4 * (1 - t * .7), math.sin(a) * 3.4 * (1 - t * .7), 2.2 + math.sin(t * math.pi / 2) * 2.4)) for t in [i / 6 * L for i in range(7)]]
        taper_tube(f'Rib_{k}', c, pts, [.18, .17, .16, .15, .14, .12, .1], M['lime'], 6, k)
    for k in range(10):
        block(f'DomeShard_{k}', c, (.6, .45, .12), M['lime_old'], (rng.uniform(-2.6, 2.6), rng.uniform(-3.6, -2.4), .65), (rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.uniform(0, 3)), rough=.04, seed=k)
    lathe('Pier', c, [(0, 0), (.8, 0), (.6, .9), (.5, 1.6), (0, 1.6)], M['basalt'], seg=8, smooth=False).location = (0, .4, .55)
    torus('Armillary_A', c, 1.6, .06, M['bronze'], loc=(0, .4, 3.1), rot=(math.radians(66), 0, .4), seg=64, rseg=8)
    torus('Armillary_B', c, 1.35, .05, M['gold'], loc=(0, .4, 3.1), rot=(math.radians(20), math.radians(50), 0), seg=64, rseg=8)
    torus('Armillary_C', c, 1.1, .045, M['bronze'], loc=(0, .4, 3.1), rot=(0, math.radians(80), .9), seg=64, rseg=8, arc=TAU * .7)
    sphere('Orrery', c, .32, M['lens'], (0, .4, 3.1))
    tube('Telescope', c, [Vector((0, .4, 2.3)), Vector((.6, -.2, 3.3)), Vector((1.2, -.8, 4.0))], .14, M['bronze'])
    torus('TeleRim', c, .2, .05, M['gold'], loc=(1.22, -.82, 4.02), rot=(.9, 0, .8), seg=24, rseg=6)
    for k in range(5):   # stairs up to the platform from the south (-Y)
        block(f'Stair_{k}', c, (1.6, .35, .11), M['lime'], (0, -4.3 + k * .3, .055 + k * .11), rough=.02, seed=60 + k)
    ivy('Ivy', c, M, rng, -3.0, 3.0, -2.4, 1.0, 2.1, 12)
    canopy('Overgrowth', c, M, rng, [(-3.0, 1.8, 2.3), (2.8, 2.2, 2.4), (-3.4, -1.0, .8)], .7, 6, ('ivy', 'leaf_a', 'leaf_b'), size=(.22, .4))
    cluster('Crystal', c, (2.9, -1.9, .55), M['violet'], rng, 5, .9, .45)
    cluster('CrystalB', c, (-2.7, -2.1, .55), M['blue'], rng, 4, .7, .45)
    scatter_rubble('Rubble', c, M['lime_old'], rng, 18, 4.2, 5.2, (.06, .18))

    # the inactive communication device
    c = marked('C01_ENV_RUINS_COMMDEVICE_001', 'structure512', 'Stage 1-2: inactive celestial communication device (lit by the finale)')
    rng = random.Random(1441)
    lathe('Step', c, [(0, 0), (1.1, 0), (1.1, .14), (.9, .18), (0, .18)], M['lime_old'], seg=8, smooth=False)
    lathe('Pedestal', c, [(0, 0), (.55, 0), (.42, .3), (.32, 1.0), (.45, 1.1), (0, 1.1)], M['basalt'], seg=8, smooth=False).location = (0, 0, .18)
    for k in range(8):
        a = TAU * k / 8
        star(f'Rune_{k}', c, .07, .02, M['gold'], 4, .01, (math.cos(a) * .4, math.sin(a) * .4, .7), (math.pi / 2, 0, a + math.pi / 2))
    sphere('Lens', c, .3, M['lens'], (0, 0, 1.55))
    torus('Cradle', c, .36, .05, M['gold'], loc=(0, 0, 1.45), seg=32, rseg=6)
    for k in range(4):   # antenna crown
        a = TAU * k / 4 + .4
        tube(f'Antenna_{k}', c, [Vector((math.cos(a) * .3, math.sin(a) * .3, 1.45)), Vector((math.cos(a) * .5, math.sin(a) * .5, 1.9)), Vector((math.cos(a) * .35, math.sin(a) * .35, 2.35))], .025, M['gold'])
    crystal('Tip', c, Vector((0, 0, 1.85)), (0, 0, 1), .55, .06, M['violet'], 5, rng)
    for k in range(3):
        tube(f'Cable_{k}', c, [Vector((.4, 0, .4)), Vector((.8 + k * .1, -.2 - k * .2, .1)), Vector((1.3 + k * .2, -.6 - k * .2, .02))], .035, M['bronze'])
    ivy('Ivy', c, M, rng, -.5, .5, -.5, .5, 1.1, 4)
    scatter_rubble('Rubble', c, M['lime_old'], rng, 7, 1.1, 1.8, (.05, .11))


# ============================================================================ forest floor (any zone): small undergrowth set pieces
def forest_floor(M):
    # undergrowth: low ferny shrubs and saplings around an old root
    c = marked('C01_ENV_RUINS_UNDERGROWTH_001', 'structure512', 'Stage 1-2: forest undergrowth, low shrubs and a sapling around an old root')
    rng = random.Random(1501)
    canopy('Shrub', c, M, rng, [(-.9, .2, .35), (.2, .5, .45), (.9, -.2, .3), (-.2, -.6, .25)], .5, 5, ('leaf_a', 'ivy', 'leaf_b'), size=(.14, .26))
    out = []; limb('Sapling', c, {'charred': M['bark']}, rng, (.3, .3, 0), (.1, 0, 1), 1.1, .05, 1, out, 5, .2)
    canopy('SapLeaf', c, M, rng, [tuple(pts[-1]) for pts, _ in out], .3, 3, ('leaf_a', 'leaf_b'), size=(.12, .2))
    taper_tube('OldRoot', c, [Vector((-1.6, .6, .02)), Vector((-.8, .3, .12)), Vector((0, .1, .1)), Vector((.9, .4, .03))], [.12, .11, .08, .04], M['bark_old'], 7, 3)
    glow_plants('Glow', c, M, rng, 0, -.2, 1.3, 6)
    # mossy boulders: Emberfall basalt the forest has grown over
    c = marked('C01_ENV_RUINS_BOULDERS_001', 'structure512', 'Stage 1-2: moss-covered basalt boulders with ferns')
    rng = random.Random(1511)
    for k, (x, y, sx, sy, sz) in enumerate(((-.5, .2, .9, .75, .6), (.7, -.1, .6, .55, .45), (.1, -.7, .4, .35, .28))):
        rock(f'Boulder_{k}', c, M['basalt'], (x, y, 0), (sx, sy, sz), 1511 + k * 7, .3)
    canopy('Fern', c, M, rng, [(-1.3, -.3, .2), (1.3, .4, .2), (.2, .9, .25)], .35, 3, ('ivy', 'leaf_a'), size=(.13, .22))
    scatter_rubble('Stones', c, M['basalt'], rng, 7, 1.0, 1.7, (.04, .1))
    # stump with shelf fungi, cut long ago
    c = marked('C01_ENV_RUINS_STUMP_001', 'structure512', 'Stage 1-2: ancient stump with shelf fungi and moss')
    rng = random.Random(1521)
    lathe('Stump', c, [(0, 0), (.75, 0), (.55, .12), (.48, .55), (.46, .7), (0, .66)], M['bark_old'], seg=14)
    lathe('Rings', c, [(0, .66), (.44, .69), (0, .7)], M['soil'], seg=14)
    for k in range(6):
        a = TAU * k / 6 + .3; L = rng.uniform(.6, 1.0)
        taper_tube(f'Root_{k}', c, [Vector((math.cos(a) * .45, math.sin(a) * .45, .2)), Vector((math.cos(a) * (.45 + L * .6), math.sin(a) * (.45 + L * .6), .05)), Vector((math.cos(a) * (.45 + L), math.sin(a) * (.45 + L), -.02))], [.13, .07, .03], M['bark_old'], 6, k)
    for k in range(5):
        a = rng.uniform(math.pi * .9, math.pi * 2.1)
        o = lathe(f'Shelf_{k}', c, [(0, 0), (.17, 0), (.16, .015), (0, .03)], M['fungus'], seg=12, arc=math.pi, a0=a - math.pi / 2); o.location = (math.cos(a) * .5, math.sin(a) * .5, rng.uniform(.2, .55))
    for k in range(4): blob(f'Moss_{k}', c, M['ivy'], (rng.uniform(-.3, .3), rng.uniform(-.3, .3), .7), (.16, .14, .05), rng.uniform(0, 40), .5, 2)
    # a ring of faintly glowing mushrooms around a fallen star-stone
    c = marked('C01_ENV_RUINS_MUSHROOMS_001', 'structure512', 'Stage 1-2: ring of faintly glowing mushrooms around a fallen star-stone')
    rng = random.Random(1531)
    rock('StarStone', c, M['lime_old'], (0, 0, 0), (.4, .35, .3), 1531, .25)
    star('Glyph', c, .16, .05, M['gold'], 4, .015, (0, -.1, .45), (.4, 0, 0))
    for k in range(14):
        a = TAU * k / 14 + rng.uniform(-.15, .15); r = rng.uniform(.95, 1.25); h = rng.uniform(.08, .2)
        x, y = math.cos(a) * r, math.sin(a) * r * .9
        lathe(f'Stem_{k}', c, [(0, 0), (.025, 0), (.02, h), (0, h)], M['lime'], seg=8).location = (x, y, 0)
        lathe(f'Cap_{k}', c, [(0, 0), (.08, 0), (.06, .04), (0, .06)], M['seedlight'] if k % 3 == 0 else M['fungus'], seg=10).location = (x, y, h)
    canopy('Moss', c, M, rng, [(0, 0, .05)], 1.0, 4, ('ivy',), size=(.12, .2))


# Frame fit: shrink a finished asset about its ground origin so the model and its cast shadow stay inside the
# render frame (structure512 = 6.4 m, structure1024 = 12.8 m); display size in the map is set per landmark.
FIT = {'C01_ENV_RUINS_ANCIENTTREE_001': .74, 'C01_ENV_RUINS_ANCIENTTREE_002': .74, 'C01_ENV_RUINS_ANCIENTTREE_003': .74,
       'C01_ENV_RUINS_TREE_004': .72, 'C01_ENV_RUINS_TREE_005': .76, 'C01_ENV_RUINS_TEMPLE_001': .82,
       'C01_ENV_RUINS_FALLENTREE_001': .84, 'C01_ENV_RUINS_OBSERVATORY_001': .5}


def fit_frames():
    for c in bpy.data.collections:
        if c.get('sb_asset_id') == 'C01_ENV_RUINS_OBSERVATORY_001':
            # the wide conduit ring would light the shadow-catcher ground out to the frame corners (faint alpha haze)
            for o in c.objects:
                if any(m and m.name.startswith(('C01_WR_Conduit', 'C01_WR_Crystal')) for m in getattr(o.data, 'materials', [])):
                    o.visible_diffuse = False
        k = FIT.get(c.get('sb_asset_id'))
        if not k: continue
        for o in c.objects:
            if o.parent is None:
                o.location = o.location * k; o.scale = o.scale * k


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    M = ruins_materials()
    zone_a(M); zone_b(M); zone_c(M); forest_floor(M)
    fit_frames()
    out = BLENDER_ROOT / 'Environment' / 'Chapter01' / 'C01_ENV_RUINS_001.blend'
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out)


main()
