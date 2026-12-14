"""Chapter 3 Verdant Aethergrove environment library (2026-12-15): a celestial civilisation taken back by its forest.

    blender -b --factory-startup --python aethergrove_structures.py
    python ArtSource/Tools/BlenderPipeline/run_export.py --blend ArtSource/Blender/Environment/Chapter03/C03_ENV_GROVE_001.blend

Architecture: honey limestone, leaf-pointed arches, spiral and leaf inlays in old green copper, roofs of slate leaves.
Plants: pale-barked aether trees with blue-green crowns, lantern flowers, coiling roots; violet is the forest's own light.
  Shared       TREE_001 TREE_002 TREE_003 ROOTS FERNS FLOWERS FUNGI LOG RUBBLE STONES
  3-1 gate     GATE WAYSTONE GUARDIAN                              finish C03_ENV_BASE_101 the living gatehouse
  3-2 town     HOUSE_001 HOUSE_002 WELL ROOTWALL                   finish C03_ENV_BASE_102 hall inside the great trunk
  3-3 garden   GLASSHOUSE ORRERY PLANTER BLOOM PERGOLA             finish C03_ENV_BASE_103 garden pavilion
  3-4 blight   PODS THORNS FRACTURE MAW HEART                      finish C03_ENV_BASE_104 the split sanctuary
  3-5 throne   ROOTTHRONE KINGSTATUE THORNWALL VIOLET STANDARD     finish C03_ENV_BASE_105 crown of the forest
"""
import math
import random
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
globals().update({k: v for k, v in runpy.run_path(str(HERE / 'chapter_kit.py')).items() if not k.startswith('__')})
_src = (HERE / 'whispering_ruins_structures.py').read_text(encoding='utf-8')
R = {'__file__': str(HERE / 'whispering_ruins_structures.py'), '__name__': 'ruins_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'whispering_ruins_structures.py'), 'exec'), R)   # plant helpers only
mat_mossy, mat_bark, mat_foliage, blob, canopy = (R[k] for k in ('mat_mossy', 'mat_bark', 'mat_foliage', 'blob', 'canopy'))


def materials():
    M = dict(
        stone=mat_mossy('C03_GV_Honeystone', (.2, .16, .09), (.5, .43, .28), (.06, .1, .025), .4),
        stone_old=mat_mossy('C03_GV_HoneystoneOld', (.13, .115, .07), (.33, .3, .2), (.04, .085, .02), .7),
        slate=mat_mossy('C03_GV_LeafSlate', (.02, .045, .04), (.07, .13, .11), (.05, .09, .02), .5),
        soil=mat_mossy('C03_GV_Soil', (.025, .02, .012), (.07, .055, .032), (.035, .075, .015), .6, 5.0, .95),
        copper=mat_metal('C03_GV_GreenCopper', (.28, .2, .1), .5, .85, .6, ((.07, .24, .17), .85)),
        gold=mat_metal('C03_GV_LeafGold', (.72, .52, .22), .4, .95, .45, ((.1, .13, .05), .5)),
        bark=mat_bark('C03_GV_PaleBark', (.1, .085, .07), (.34, .3, .25), (.05, .1, .03), .3),
        rootwood=mat_bark('C03_GV_Root', (.035, .024, .016), (.13, .09, .055), (.04, .085, .02), .5),
        sick=mat_bark('C03_GV_SickRoot', (.02, .01, .02), (.1, .045, .085), (.07, .02, .1), .4),
        leaf_a=mat_foliage('C03_GV_LeafTeal', (.008, .04, .025), (.02, .1, .06), (.07, .2, .1)),
        leaf_b=mat_foliage('C03_GV_LeafGreen', (.015, .045, .008), (.05, .12, .02), (.14, .23, .05)),
        leaf_v=mat_foliage('C03_GV_LeafViolet', (.05, .015, .09), (.13, .05, .22), (.3, .14, .45)),
        leaf_s=mat_foliage('C03_GV_LeafSick', (.03, .015, .03), (.1, .04, .09), (.2, .08, .14)),
        fern=NB('C03_GV_Fern').bsdf((.05, .13, .025), .6, 0.0, None, sheen=.3),
        fern_b=NB('C03_GV_FernTeal').bsdf((.02, .1, .07), .6, 0.0, None, sheen=.3),
        petal=NB('C03_GV_Petal').bsdf((.45, .25, .7), .4, 0.0, None, (.55, .28, 1.0), .5, sheen=.4),
        petal_b=NB('C03_GV_PetalGold').bsdf((.85, .55, .2), .4, 0.0, None, (1.0, .6, .18), .5, sheen=.4),
        petal_c=NB('C03_GV_PetalIvory').bsdf((.7, .72, .6), .4, 0.0, None, (.75, 1.0, .65), .25, sheen=.4),
        glow=NB('C03_GV_Glow').bsdf((.6, .4, .95), .3, 0.0, None, (.5, .2, .95), 1.15),
        sun=NB('C03_GV_SunGlow').bsdf((1.0, .75, .35), .3, 0.0, None, (1.0, .5, .1), 1.15),
        cap=NB('C03_GV_FungusCap').bsdf((.1, .35, .38), .4, 0.0, None, (.1, .75, .8), .35, coat=.4),
        gill=NB('C03_GV_FungusGill').bsdf((.3, .8, .8), .4, 0.0, None, (.06, .7, .65), .7),
        flesh=NB('C03_GV_PodFlesh').bsdf((.28, .045, .16), .3, 0.0, None, (.9, .1, .5), .25, coat=.7),
        sickglow=NB('C03_GV_SickGlow').bsdf((.9, .2, .75), .3, 0.0, None, (1.0, .08, .5), 1.2),
        violet=mat_crystal('C03_GV_Violet', (.24, .08, .5), (.45, .13, .95), .8),
        glass=NB('C03_GV_Glass').bsdf((.5, .75, .65), .04, 0.0, None, (.3, .9, .6), .08, coat=1.0, transmission=.75, ior=1.3),
        water=mat_water('C03_GV_Spring', (.01, .06, .05), (.2, .8, .55), .25),
        dark=NB('C03_GV_Dark').bsdf((.01, .012, .008), .5, 0.0, None),
        banner=mat_cloth('C03_GV_ForestCloth', (.05, .13, .06)), timber=mat_stone('C03_GV_Timber', (.06, .04, .02), (.19, .13, .075), None, 0, scale=6.0, crevice=.02, rough=.85),
    )
    M['charred'] = M['bark']; return M


def gtree(prefix, c, M, rng, loc, height, girth, spread, clumps, crown=8, mats=('leaf_a', 'leaf_b'), bark='bark', size=(.2, .34), lights=0, lean=(0, 0)):
    out = []; limb(prefix + 'T', c, {'charred': M[bark]}, rng, (loc[0], loc[1], -.05), (lean[0], lean[1], 1), height, girth, 2, out, 7, .1)
    lathe(prefix + 'Fl', c, [(0, 0), (girth * 1.9, 0), (girth * 1.3, .14), (girth, .5), (0, .5)], M[bark], seg=12).location = (loc[0], loc[1], 0)
    for k in range(6): root(f'{prefix}R{k}', c, M[bark], rng, (loc[0], loc[1]), TAU * k / 6 + rng.uniform(-.3, .3), girth * 2.8, girth * .55)
    tips = sorted([p[-1] for p, _ in out], key=lambda q: -q.z)[:crown]
    if clumps: canopy(prefix + 'L', c, M, rng, [(q.x, q.y, q.z) for q in tips], spread, clumps, mats, size=size)
    for k in range(lights):
        q = rng.choice(tips); p = (q.x + rng.uniform(-.6, .6), q.y - rng.uniform(.2, .7), q.z - .45); tube(f'{prefix}H{k}', c, [V(p[0], p[1], p[2] + .4), V(*p)], .012, M['rootwood']); sphere(f'{prefix}S{k}', c, .075, M['glow'], p, 12, 8); fx(c, 'pulse', p, .45)
    return tips


def root(name, c, mat, rng, origin, a, L, r, arch_h=.0, sy=.85):
    pts = []; b = a
    for i in range(7):
        t = i / 6; b += rng.uniform(-.22, .22); d = L * t
        pts.append(V(origin[0] + math.cos(b) * d, origin[1] + math.sin(b) * d * sy, max(-.04, (1 - t) ** 2 * r * 2.2 + math.sin(t * PI) * arch_h - .03)))
    taper_tube(name, c, pts, [r * (1 - .13 * i) for i in range(7)], mat, 8, rng.randint(0, 99)); return pts


def fern(prefix, c, M, rng, x, y, s=.5, mat='fern', n=8):
    for k in range(n):
        a = TAU * k / n + rng.uniform(-.2, .2); L = s * rng.uniform(.75, 1.1); pts = [V(x + math.cos(a) * L * t, y + math.sin(a) * L * t * .9, .05 + s * .75 * math.sin(t * 2.4)) for t in (0, .25, .5, .75, 1)]
        for i in range(4):
            p, q = pts[i], pts[i + 1]; w = s * .16 * (1 - i * .22); m = (p + q) / 2; d = math.atan2(q.y - p.y, q.x - p.x)
            plate(f'{prefix}_{k}{i}', c, [(-.5 * (q - p).length, -w * .6), (.5 * (q - p).length, -w * .4), (.5 * (q - p).length, w * .4), (-.5 * (q - p).length, w * .6)], .008, M[mat], m, (0, -math.atan2(q.z - p.z, math.hypot(q.x - p.x, q.y - p.y)), d), 0)


def flower(prefix, c, M, x, y, h, r, mat='petal', n=7, z=0.0, heart='sun', stem='fern', tilt=.5):
    if h > .02: tube(prefix + '_St', c, [V(x, y, z), V(x + .05 * h, y, z + h * .5), V(x, y, z + h)], max(.014, r * .07), M[stem], 5)
    for k in range(n):
        a = TAU * k / n; L = lambda t, u: V(x + math.cos(a) * r * t, y + math.sin(a) * r * t, z + h + u * r)
        taper_tube(f'{prefix}_P{k}', c, [L(.1, 0), L(.5, tilt * .6), L(1.0, tilt)], [r * .12, r * .23, r * .04], M[mat], 6, k)
    sphere(prefix + '_H', c, r * .22, M[heart], (x, y, z + h + r * .12), 12, 8)


def leafarch(prefix, c, mat, w, h, loc=(0, 0, 0), depth=.4, t=.3, n=7, missing=(), seed=0):
    """Pointed leaf arch: two leaning curves meeting at a keystone."""
    rng = random.Random(seed)
    for s in (-1, 1):
        for k in range(n):
            u = (k + .5) / n; x = s * w / 2 * math.cos(u * 1.5) ** .75; z = h * math.sin(u * PI / 2)
            if (s, k) in missing: continue
            u2 = min(1, (k + 1) / n); dx = s * w / 2 * max(0, math.cos(u2 * 1.5)) ** .75 - x; dz = h * math.sin(u2 * PI / 2) - z
            block(f'{prefix}_{s}{k}', c, (t, depth, h / n * 1.35 * (1 - .25 * u)), mat, (loc[0] + x, loc[1], loc[2] + z), (0, math.atan2(dx, max(.02, dz)), rng.uniform(-.04, .04)), rough=.026, seed=seed + k + s * 9)


def vines(prefix, c, M, rng, x0, x1, y, z0, z1, n, mat='rootwood', leaf='leaf_b'):
    for k in range(n):
        x = rng.uniform(x0, x1); top = rng.uniform(z0, z1); tube(f'{prefix}{k}', c, [V(x + math.sin(t * 5 + k) * .07, y - .03, top * (1 - t)) for t in [i / 5 for i in range(6)]], .022, M[mat], 4)
        for j in range(4): blob(f'{prefix}L{k}{j}', c, M[leaf], (x + rng.uniform(-.1, .1), y - .06, top - rng.uniform(0, top * .85)), (.11, .06, .09), rng.uniform(0, 50), .55, 2)


def mound(c, M, rx, ry, seed, mat='soil'): sheet(f'Mound{seed}', c, M[mat], rx, ry, seed, .012)


# ============================================================================ shared
def shared(M):
    c = asset('C03_ENV_GROVE_TREE_001', 'Aethergrove: great aether tree, pale trunk and broad blue-green crown'); rng = random.Random(3001); mound(c, M, 1.6, 1.2, 1)
    gtree('A', c, M, rng, (0, 0), 2.7, .34, .95, 8, 9, lights=4); fern('F', c, M, rng, -1.1, -.5, .5); fern('G', c, M, rng, 1.0, -.7, .4, 'fern_b'); fx(c, 'leaf', (.2, -.4, 2.6), 1); fx(c, 'leaf', (-.6, -.3, 2.4), 1)
    c = asset('C03_ENV_GROVE_TREE_002', 'Aethergrove: twin-stemmed violet aether tree'); rng = random.Random(3011); mound(c, M, 1.3, 1.0, 2)
    gtree('A', c, M, rng, (-.25, 0), 2.3, .2, .7, 7, 6, ('leaf_v', 'leaf_a'), lean=(-.22, 0), lights=2); gtree('B', c, M, rng, (.3, -.1), 2.0, .17, .65, 6, 5, ('leaf_v', 'leaf_v'), lean=(.28, -.05)); fx(c, 'leaf', (0, -.4, 2.2), 1); fx(c, 'spore', (0, -.5, 1.0), 1)
    c = asset('C03_ENV_GROVE_TREE_003', 'Aethergrove: young green grove trees and fern undergrowth'); rng = random.Random(3021); mound(c, M, 1.9, 1.3, 3)
    for k, (x, y, h) in enumerate(((-1.0, .3, 1.7), (.1, .5, 2.1), (1.05, .1, 1.5))): gtree(f'T{k}', c, M, rng, (x, y), h, .14, .5, 6, 5, ('leaf_b', 'leaf_a'), size=(.18, .28))
    for k in range(5): fern(f'F{k}', c, M, rng, rng.uniform(-1.5, 1.5), rng.uniform(-1.0, -.3), rng.uniform(.3, .5), 'fern' if k % 2 else 'fern_b')

    c = asset('C03_ENV_GROVE_ROOTS_001', 'Aethergrove: enormous surfacing roots, arched over one another'); rng = random.Random(3031); mound(c, M, 2.1, 1.3, 4)
    for k in range(6): root(f'R{k}', c, M['rootwood'], rng, (-1.9 + k * .25, .9 - k * .34), rng.uniform(-.35, .25), 3.6, .26 - k * .015, .45 + .3 * (k % 3))
    for k in range(4): fern(f'F{k}', c, M, rng, rng.uniform(-1.5, 1.5), rng.uniform(-1, .8), .4)
    for k in range(5): flower(f'B{k}', c, M, rng.uniform(-1.6, 1.6), rng.uniform(-1.1, .6), rng.uniform(.2, .45), .12)
    fx(c, 'spore', (.2, -.2, .6), 1.2)

    c = asset('C03_ENV_GROVE_FERNS_001', 'Aethergrove: fern and moss carpet (flat)', shadow=False); rng = random.Random(3041); mound(c, M, 2.2, 1.5, 5)
    for k in range(13): a = rng.uniform(0, TAU); d = 1.9 * rng.random() ** .6; fern(f'F{k}', c, M, rng, math.cos(a) * d, math.sin(a) * d * .68, rng.uniform(.25, .45), 'fern' if k % 3 else 'fern_b', 7)
    for k in range(9): a = rng.uniform(0, TAU); d = 1.9 * rng.random() ** .6; flower(f'B{k}', c, M, math.cos(a) * d, math.sin(a) * d * .68, .16, .08, ('petal', 'petal_c', 'petal_b')[k % 3], 5)

    c = asset('C03_ENV_GROVE_FLOWERS_001', 'Aethergrove: lantern flowers that light the undergrowth'); rng = random.Random(3051); mound(c, M, 1.6, 1.1, 6)
    for k in range(11):
        x, y = rng.uniform(-1.3, 1.3), rng.uniform(-.8, .7); h = rng.uniform(.6, 1.5); q = V(x + .28, y - .1, h - .12); tube(f'S{k}', c, [V(x, y, 0), V(x + .02, y, h * .7), V(x + .15, y - .05, h + .06), q], .022, M['fern_b'], 5)
        o = lathe(f'L{k}', c, [(.03, 0), (.12, -.07), (.16, -.2), (.2, -.28)], M['petal'], seg=12, cap=False); o.location = q; sphere(f'G{k}', c, .07, M['glow'], (q.x, q.y, q.z - .2), 10, 8)
        if k % 3 == 0: fx(c, 'pulse', (q.x, q.y, q.z - .2), .75)
    for k in range(4): fern(f'F{k}', c, M, rng, rng.uniform(-1.2, 1.2), rng.uniform(-.9, -.1), .4)
    fx(c, 'spore', (0, -.2, .8), 1.2)

    c = asset('C03_ENV_GROVE_FUNGI_001', 'Aethergrove: luminous cap mushrooms on a rotting stump'); rng = random.Random(3061); mound(c, M, 1.5, 1.0, 7)
    lathe('Stump', c, [(0, 0), (.75, 0), (.55, .2), (.5, .6), (0, .55)], M['rootwood'], seg=12).location = (-.4, .25, 0)
    for k, (x, y, h, r) in enumerate(((.55, .2, 1.35, .55), (1.1, -.3, .85, .38), (-.45, -.55, .7, .34), (.1, -.75, .45, .24), (-1.05, -.2, .5, .22))):
        taper_tube(f'S{k}', c, [V(x, y, 0), V(x - .06, y, h * .5), V(x, y, h)], [r * .24, r * .17, r * .14], M['petal_c'], 8, k); dome(f'C{k}', c, M['cap'], r, (x, y, h - .08), r * .62, 24); lathe(f'G{k}', c, [(0, 0), (r * .96, 0)], M['gill'], seg=24, cap=False).location = (x, y, h - .07)
        for j in range(5): sphere(f'D{k}{j}', c, r * .08, M['gill'], (x + math.cos(j * 2.4) * r * .55, y + math.sin(j * 2.4) * r * .55, h - .08 + r * .5), 8, 6)
        fx(c, 'pulse', (x, y, h), r * 1.7)
    fx(c, 'spore', (.5, 0, 1.2), 1.2)

    c = asset('C03_ENV_GROVE_LOG_001', 'Aethergrove: a fallen giant, hollow and flowering'); rng = random.Random(3071); mound(c, M, 2.3, 1.0, 8)
    o = lathe('Log', c, [(.34, -2.0), (.52, -2.0), (.46, 0), (.4, 1.7), (.26, 1.7)], M['bark'], seg=18, cap=False); o.location = (0, 0, .42); o.rotation_euler = (PI / 2, 0, PI / 2 - .12); o = lathe('In', c, [(0, 0), (.35, 0)], M['dark'], seg=16, cap=False); o.location = (-1.9, .22, .42); o.rotation_euler = (PI / 2, 0, PI / 2 - .12)
    for k in range(6): a = 2.2 + k * .35; taper_tube(f'RT{k}', c, [V(1.6, -.2, .4), V(2.0, -.25 + math.cos(a) * .4, .45 + math.sin(a * 1.7) * .4), V(2.3, -.25 + math.cos(a) * .8, .45 + math.sin(a * 1.7) * .75)], [.14, .08, .03], M['rootwood'], 7, k)
    for k in range(8): blob(f'M{k}', c, M['leaf_b'], (-1.6 + k * .42, rng.uniform(-.15, .2), .84), (.22, .18, .07), k, .5, 2)
    for k in range(6): flower(f'B{k}', c, M, -1.4 + k * .5, rng.uniform(-.1, .1), .22, .12, ('petal', 'petal_b')[k % 2], z=.85)
    for k in range(4): fern(f'F{k}', c, M, rng, -1.5 + k * .95, -.65, .38)

    c = asset('C03_ENV_GROVE_RUBBLE_001', 'Aethergrove: mossy masonry sunk in the undergrowth (flat)'); rng = random.Random(3081); mound(c, M, 2.0, 1.2, 9); litter('L', c, [M['stone'], M['stone_old']], rng, 22, .2, 1.8, (.1, .28), .65)
    for k in range(5): fern(f'F{k}', c, M, rng, rng.uniform(-1.4, 1.4), rng.uniform(-.8, .8), .32)
    c = asset('C03_ENV_GROVE_STONES_001', 'Aethergrove: carved spiral floor stones half under grass (flat)', shadow=False); rng = random.Random(3091); mound(c, M, 2.1, 1.5, 10)
    lathe('D', c, [(0, 0), (1.7, 0), (1.66, .06), (0, .06)], M['stone_old'], seg=14, smooth=False); tube('Sp', c, [V(math.cos(t * .62) * (.1 + t * .072), math.sin(t * .62) * (.1 + t * .072), .07) for t in range(22)], .035, M['copper'], 5); torus('Rg', c, 1.55, .03, M['gold'], a0=.5, arc=4.9, loc=(0, 0, .07), seg=48, rseg=4, flat=.4)
    for k in range(7): a = rng.uniform(0, TAU); fern(f'F{k}', c, M, rng, math.cos(a) * 1.65, math.sin(a) * 1.25, .3)


# ============================================================================ 3-1 ancient forest entrance
def entrance(M):
    c = asset('C03_ENV_GROVE_GATE_001', 'Stage 3-1: leaf-pointed ancient gate grown through with roots'); rng = random.Random(3101); mound(c, M, 2.6, 1.2, 11)
    block('Sill', c, (4.2, 1.1, .2), M['stone_old'], (0, 0, .1), rough=.03, seed=1); leafarch('A', c, M['stone'], 2.9, 3.1, (0, 0, .15), .62, .46, 8, ((1, 5),), 11); leafarch('B', c, M['copper'], 2.3, 2.7, (0, -.12, .15), .3, .1, 8, (), 12)
    plate('Key', c, [(0, -.35), (.24, 0), (0, .5), (-.24, 0)], .18, M['gold'], (0, -.28, 3.2), (PI / 2, 0, 0)); sphere('KG', c, .12, M['glow'], (0, -.42, 3.2), 14, 10); fx(c, 'pulse', (0, -.45, 3.2), 1.1)
    for s in (-1, 1): col(f'Sd{s}', c, M['stone_old'], s * 1.95, .1, 1.5 if s < 0 else .9, .24, broken=True, seed=s + 5); root(f'Rt{s}', c, M['rootwood'], rng, (s * 1.35, .2), PI / 2 - s * 1.8, 1.7, .22, .5); fern(f'F{s}', c, M, rng, s * 1.7, -.8, .45)
    taper_tube('Over', c, [V(-1.9, .2, 0), V(-1.6, .1, 1.4), V(-.8, 0, 2.5), V(.2, -.1, 3.25), V(1.0, 0, 2.6), V(1.6, .1, 1.2)], [.22, .2, .17, .14, .11, .06], M['rootwood'], 9, 4); canopy('C', c, M, rng, [(-.9, 0, 2.6), (.4, .1, 3.2)], .5, 4, ('leaf_b', 'leaf_a'), size=(.15, .26)); vines('V', c, M, rng, -1.4, 1.2, -.3, 1.2, 2.3, 5); fx(c, 'leaf', (0, -.3, 2.8), 1); fx(c, 'spore', (0, -.3, .9), 1.4)
    c = asset('C03_ENV_GROVE_WAYSTONE_001', 'Stage 3-1: leaning waystone with a glowing leaf rune'); rng = random.Random(3111); mound(c, M, 1.2, .9, 12)
    block('Ft', c, (1.3, .9, .22), M['stone_old'], (0, 0, .11), rough=.04, seed=1); block('St', c, (.85, .4, 2.3), M['stone'], (0, 0, 1.3), (.03, .09, .05), rough=.05, seed=2, sub=3); plate('Rn', c, [(0, -.42), (.2, 0), (0, .45), (-.2, 0)], .05, M['glow'], (.1, -.24, 1.55), (PI / 2, .09, 0), .01); tube('Vn', c, [V(.05, -.27, 1.1), V(.1, -.28, 1.55), V(.17, -.27, 2.0)], .025, M['gold'])
    fx(c, 'pulse', (.1, -.3, 1.55), 1.4); vines('V', c, M, rng, -.35, .4, -.22, 1.0, 2.0, 2); fern('F', c, M, rng, -.7, -.5, .4); fern('G', c, M, rng, .75, -.4, .35, 'fern_b')
    c = asset('C03_ENV_GROVE_GUARDIAN_001', 'Stage 3-1: antlered forest guardian statue, shoulder deep in moss'); rng = random.Random(3121); mound(c, M, 1.5, 1.1, 13)
    statue('G', c, M, 0, 0, 2.7, M['stone'], 4, staff=True, gold='copper')
    for s in (-1, 1):
        p = [V(s * .15, 0, 2.75), V(s * .5, .02, 3.1), V(s * .62, 0, 3.55), V(s * .45, -.03, 3.95)]; taper_tube(f'An{s}', c, p, [.08, .07, .05, .025], M['copper'], 7, s + 2)
        for k in (1, 2): taper_tube(f'At{s}{k}', c, [p[k], p[k] + V(s * .25, -.03, .16), p[k] + V(s * .34, -.04, .4)], [.05, .035, .015], M['copper'], 6, k)
    for k in range(7): blob(f'M{k}', c, M['leaf_b'], (rng.uniform(-.45, .45), rng.uniform(-.2, .2), 1.95 + rng.uniform(-.1, .12)), (.16, .14, .07), k, .5, 2)
    vines('V', c, M, rng, -.4, .4, -.5, .7, 1.4, 3); fern('F', c, M, rng, -.95, -.5, .45); fx(c, 'glow', (.42, -.45, 3.0), .6); sphere('SO', c, .12, M['glow'], (.42, -.45, 3.0), 12, 8)
    c = asset('C03_ENV_BASE_101', 'Stage 3-1 finish: the living gatehouse, two aether trees grown into one tower'); rng = random.Random(3131); mound(c, M, 2.9, 2.0, 14)
    lathe('Pl', c, [(0, 0), (2.2, 0), (2.2, .2), (2.0, .28), (0, .28)], M['stone_old'], seg=10, smooth=False).scale = (1, .85, 1)
    lathe('Tw', c, [(0, .2), (1.1, .2), (1.0, .5), (.88, 2.1), (1.08, 2.25), (1.08, 2.45), (0, 2.45)], M['stone'], seg=10, smooth=False); lathe('Rf', c, [(0, 0), (1.3, 0), (.95, .35), (.5, 1.0), (.1, 1.7), (0, 1.75)], M['slate'], seg=12, smooth=False).location = (0, 0, 2.45); sphere('Fi', c, .13, M['sun'], (0, 0, 4.25), 12, 8); fx(c, 'gold', (0, 0, 4.25), 1)
    leafarch('D', c, M['copper'], 1.0, 1.35, (0, -1.02, .25), .22, .13, 6, (), 3); block('Dk', c, (.62, .1, .95), M['dark'], (0, -.94, .75), rough=0); block('Dg', c, (.4, .04, .7), M['sun'], (0, -1.0, .65), rough=0); fx(c, 'beacon', (0, -1.1, .9), .9)
    for s in (-1, 1): gtree(f'T{s}', c, M, rng, (s * 1.55, .25), 2.5, .24, .7, 6, 6, ('leaf_a', 'leaf_b'), lean=(-s * .12, 0), lights=2); taper_tube(f'Hug{s}', c, [V(s * 1.5, .1, .2), V(s * 1.2, -.6, .9), V(s * .6, -1.0, 1.6), V(-s * .2, -1.0, 2.1)], [.2, .17, .13, .07], M['bark'], 8, s + 3)
    for s in (-1, 1): block(f'W{s}', c, (.26, .06, .5), M['sun'], (s * .55, -.8, 1.55), (0, 0, s * .6), rough=0); fx(c, 'flicker', (s * .55, -.9, 1.55), .5)
    for k in range(5): fern(f'F{k}', c, M, rng, -1.9 + k * .95, -1.5, .4); fx(c, 'leaf', (0, -.5, 2.8), 1)


# ============================================================================ 3-2 forgotten settlement
def settlement(M):
    c = asset('C03_ENV_GROVE_HOUSE_001', 'Stage 3-2: round home with a leaf-slate roof, roots through the door'); rng = random.Random(3201); mound(c, M, 2.2, 1.6, 21)
    for j in range(4):
        for k in range(12):
            a = TAU * (k + .5 + j % 2 * .4) / 12
            if k in (8, 9) and j < 3: continue
            block(f'W{j}{k}', c, (.62, .26, .36), M['stone' if (j + k) % 3 else 'stone_old'], (math.cos(a) * 1.15, math.sin(a) * 1.15, .2 + j * .35), (0, 0, a + PI / 2), rough=.026, seed=j * 13 + k)
    for j in range(4): r = 1.5 - j * .37; lathe(f'Rf{j}', c, [(0, 0), (r, 0), (r * .72, .42), (0, .42)], M['slate'], seg=12 - j, smooth=False).location = (0, 0, 1.5 + j * .34)
    tube('Fin', c, [V(0, 0, 2.8), V(.05, 0, 3.2), V(.2, 0, 3.4)], .05, M['copper']); block('Dk', c, (.7, .1, 1.1), M['dark'], (0, -.95, .55), rough=0); root('Rt', c, M['rootwood'], rng, (0, -.9), -1.5, 1.2, .2, .25); root('Rs', c, M['rootwood'], rng, (.9, -.5), -.6, 1.2, .18, .3)
    for s in (-1, 1): block(f'Wn{s}', c, (.3, .07, .34), M['dark'], (s * .82, -.88, 1.0), (0, 0, s * .72), rough=0)
    gtree('T', c, M, rng, (1.0, .7), 2.3, .16, .6, 5, 5, ('leaf_b', 'leaf_a')); vines('V', c, M, rng, -.9, -.4, -1.1, .9, 1.5, 3); fern('F', c, M, rng, -1.4, -.8, .4); fx(c, 'leaf', (.8, .2, 2.2), 1)
    c = asset('C03_ENV_GROVE_HOUSE_002', 'Stage 3-2: roofless home, an aether tree standing where the hearth was'); rng = random.Random(3211); mound(c, M, 2.4, 1.7, 22)
    block('Fl', c, (3.0, 2.2, .14), M['stone_old'], (0, 0, .07), rough=.03, seed=1); courses('N', c, [M['stone'], M['stone_old']], -1.5, 1.5, .95, 5, seed=3, ruin=.2)
    for s, n in ((-1, 5), (1, 3)):
        for j in range(n):
            for k in range(4):
                if j > 1 and k == 0 or (s > 0 and j == 2 and k < 2): continue
                block(f'S{s}{j}{k}', c, (.42, .5, .32), M['stone' if (j + k) % 2 else 'stone_old'], (s * 1.42, -.75 + k * .48, .16 + j * .32), (0, 0, rng.uniform(-.04, .04)), rough=.025, seed=j * 5 + k)
    courses('SW', c, [M['stone']], -1.3, -.5, -.95, 2, seed=9); gtree('T', c, M, rng, (.15, .1), 2.6, .24, .75, 7, 6, ('leaf_a', 'leaf_b'), lights=2)
    for k in range(3): tube(f'Bm{k}', c, [V(-1.5, -.6 + k * .55, 1.6), V(-.6, -.6 + k * .5, .9), V(.1, -.7 + k * .4, .2)], .06, M['timber'])
    block('Tb', c, (.6, .4, .3), M['timber'], (-.7, -.4, .25), (.1, .2, .4), rough=.02); litter('L', c, [M['stone'], M['slate']], rng, 12, 1.5, 2.2); fx(c, 'leaf', (.1, -.2, 2.5), 1)
    c = asset('C03_ENV_GROVE_WELL_001', 'Stage 3-2: village well with a leaf roof and faint light in the water'); rng = random.Random(3221); mound(c, M, 1.5, 1.1, 23)
    for j in range(2):
        for k in range(9): a = TAU * (k + j * .5) / 9; block(f'W{j}{k}', c, (.56, .26, .32), M['stone' if k % 2 else 'stone_old'], (math.cos(a) * .72, math.sin(a) * .72, .16 + j * .31), (0, 0, a + PI / 2), rough=.026, seed=j * 9 + k)
    lathe('Wa', c, [(0, 0), (.62, 0)], M['water'], seg=24, cap=False).location = (0, 0, .42); fx(c, 'pulse', (0, 0, .45), 1.0)
    for s in (-1, 1): tube(f'P{s}', c, [V(s * .8, .05, 0), V(s * .74, .05, 1.8)], .07, M['timber']); plate(f'Rf{s}', c, [(-.62, -.55), (.62, -.55), (.62, .55), (-.62, .55)], .07, M['slate'], (s * .42, .05, 2.0), (0, s * .62, 0), .02)
    tube('Ax', c, [V(-.8, .05, 1.45), V(.8, .05, 1.45)], .05, M['timber']); tube('Rp', c, [V(.1, .05, 1.45), V(.1, .04, .95)], .02, M['timber']); lathe('Bk', c, [(0, 0), (.13, 0), (.17, .24), (.14, .24), (0, .05)], M['copper'], seg=14).location = (.1, .04, .72); fern('F', c, M, rng, -.95, -.6, .35); vines('V', c, M, rng, -.8, -.6, -.1, 1.0, 1.7, 1)
    c = asset('C03_ENV_GROVE_ROOTWALL_001', 'Stage 3-2: street wall split and held together by roots'); rng = random.Random(3231); mound(c, M, 2.6, .9, 24)
    courses('W', c, [M['stone'], M['stone_old']], -2.3, 2.3, .1, 5, seed=13, ruin=.4)
    for k in range(4): x = -1.7 + k * 1.1; taper_tube(f'R{k}', c, [V(x, .35, 1.75 - k % 2 * .3), V(x + .12, -.18, 1.35), V(x - .1, -.25, .75), V(x + .25, -.4, .25), V(x + .5, -.95, -.02)], [.1, .16, .15, .12, .05], M['rootwood'], 8, k)
    canopy('C', c, M, rng, [(-1.5, .2, 1.7), (.9, .2, 1.5)], .4, 3, ('leaf_b', 'leaf_a'), size=(.14, .24)); block('Nc', c, (.5, .06, .6), M['dark'], (1.65, -.14, .6), rough=0); sphere('Cn', c, .08, M['sun'], (1.65, -.25, .5), 10, 8); fx(c, 'flicker', (1.65, -.25, .5), .5)
    for k in range(3): fern(f'F{k}', c, M, rng, -1.9 + k * 1.6, -.7, .38)
    c = asset('C03_ENV_BASE_102', 'Stage 3-2 finish: the village hall, built into a hollow giant trunk'); rng = random.Random(3241); mound(c, M, 2.9, 2.0, 25)
    bark = M['bark']; lathe('Tr', c, [(1.55, 0), (1.35, .35), (1.15, 1.2), (1.1, 2.2), (1.3, 2.9), (1.18, 3.0), (.95, 2.2)], bark, seg=22, cap=False); lathe('In', c, [(0, 0), (1.0, 0)], M['dark'], seg=20, cap=False).location = (0, 0, 2.3)
    for k in range(11): root(f'R{k}', c, bark, rng, (math.cos(TAU * k / 11) * 1.1, math.sin(TAU * k / 11) * .95), TAU * k / 11, 1.5, .3, .1)
    for k in range(6): a = TAU * k / 6 + .4; taper_tube(f'Br{k}', c, [V(math.cos(a) * 1.15, math.sin(a) * 1.15, 2.6), V(math.cos(a) * 1.6, math.sin(a) * 1.5, 3.2), V(math.cos(a) * 1.95, math.sin(a) * 1.7, 3.5)], [.2, .13, .06], bark, 8, k)
    canopy('L', c, M, rng, [(math.cos(a) * 1.75, math.sin(a) * 1.35 + .35, 3.45) for a in (0, .9, 1.8, 2.7, 3.4)], .6, 6, ('leaf_a', 'leaf_b'), size=(.2, .32)); leafarch('D', c, M['stone'], 1.25, 1.7, (0, -1.2, 0), .35, .2, 6, (), 6); block('Dk', c, (.85, .1, 1.25), M['dark'], (0, -1.1, .62), rough=0); block('Dl', c, (.5, .05, .8), M['sun'], (0, -1.17, .5), rough=0); fx(c, 'beacon', (0, -1.3, .8), 1.1)
    for k, (x, z) in enumerate(((-.62, 1.75), (.6, 1.95), (0, 2.45))): o = lathe(f'W{k}', c, [(0, 0), (.15, 0), (.15, .08), (0, .08)], M['sun'], seg=14); o.location = (x, -1.02, z); o.rotation_euler = (PI / 2, 0, x * .7); torus(f'WR{k}', c, .18, .035, M['copper'], loc=(x, -1.08, z), rot=(PI / 2, 0, x * .7), seg=16, rseg=5); fx(c, 'flicker', (x, -1.15, z), .5)
    steps('S', c, M['stone_old'], 1.3, 1, 2, -1.3, .1, .25); fx(c, 'leaf', (-.5, -.5, 3.2), 1); fx(c, 'leaf', (1, -.4, 3.1), 1)


# ============================================================================ 3-3 garden of the ancients
def garden(M):
    c = asset('C03_ENV_GROVE_GLASSHOUSE_001', 'Stage 3-3: celestial glasshouse, still warm and overgrown inside'); rng = random.Random(3301); mound(c, M, 2.4, 1.8, 31)
    lathe('Pl', c, [(0, 0), (1.9, 0), (1.9, .3), (1.75, .38), (0, .38)], M['stone'], seg=12, smooth=False); dome('G', c, M['glass'], 1.65, (0, 0, .38), 1.9, 36, arc=TAU * .82, a0=-.3, thick=.03); ribs('R', c, M['copper'], 1.67, 1.92, (0, 0, .38), 12, .05); torus('Rm', c, 1.66, .07, M['copper'], loc=(0, 0, .42), seg=48); torus('Rt', c, 1.2, .045, M['copper'], loc=(0, 0, 1.72), seg=40)
    gtree('T', c, M, rng, (0, .1), 1.3, .12, .5, 5, 5, ('leaf_v', 'leaf_a'), size=(.14, .24))
    for k in range(6): a = TAU * k / 6; flower(f'B{k}', c, M, math.cos(a) * 1.1, math.sin(a) * 1.1, .5, .22, ('petal', 'petal_b', 'petal_c')[k % 3], z=.38)
    plate('Fin', c, [(0, -.1), (.14, .25), (0, .75), (-.14, .25)], .06, M['gold'], (0, 0, 2.35), (PI / 2, 0, 0)); fx(c, 'pulse', (0, -.3, 1.2), 2.6); fx(c, 'spore', (0, -.5, 1.0), 1.3); leafarch('D', c, M['stone'], .8, 1.3, (0, -1.72, .2), .25, .15, 5, (), 5)
    c = asset('C03_ENV_GROVE_ORRERY_001', 'Stage 3-3: botanical orrery, seeds in orbit around a living lamp'); rng = random.Random(3311); mound(c, M, 2.0, 1.5, 32)
    for j, r in enumerate((1.6, 1.25)): lathe(f'S{j}', c, [(0, 0), (r, 0), (r, .16), (0, .16)], M['stone' if j else 'stone_old'], seg=10, smooth=False).location = (0, 0, j * .16)
    lathe('Ped', c, [(0, 0), (.4, 0), (.25, .3), (.16, .9), (.3, 1.1), (0, 1.1)], M['copper'], seg=14).location = (0, 0, .32); sphere('Sun', c, .3, M['sun'], (0, 0, 1.75), 20, 14); fx(c, 'gold', (0, -.05, 1.75), 1.9)
    for k, (r, t, s) in enumerate(((.75, .3, 0), (1.15, -.25, 1), (1.5, .16, 2))): torus(f'O{k}', c, r, .035, M['gold' if k != 1 else 'copper'], loc=(0, 0, 1.75), rot=(t + .2, t * 1.2, 0), seg=64, rseg=6); a = 1.1 + k * 2.2; sphere(f'P{k}', c, .12 + k * .03, M[('glow', 'petal_c', 'violet')[k]], (math.cos(a) * r, math.sin(a) * r * .95, 1.75 + math.sin(a) * r * math.sin(t + .2) - math.cos(a) * r * t * 1.1), 14, 10)
    fx(c, 'energy', (0, 0, 1.75), 1.5); vines('V', c, M, rng, -.3, .3, -.3, .8, 1.3, 2)
    for k in range(5): a = 3.4 + k * .6; fern(f'F{k}', c, M, rng, math.cos(a) * 1.65, math.sin(a) * 1.3, .35)
    c = asset('C03_ENV_GROVE_PLANTER_001', 'Stage 3-3: raised bed of cosmic star flowers'); rng = random.Random(3321)
    block('B', c, (3.6, 1.5, .5), M['stone'], (0, 0, .25), rough=.03, seed=1, sub=3); block('So', c, (3.2, 1.15, .1), M['soil'], (0, 0, .5), rough=.03, seed=2); block('Tr', c, (3.64, 1.54, .06), M['copper'], (0, 0, .42), bevel=.01)
    for k in range(17): flower(f'F{k}', c, M, rng.uniform(-1.5, 1.5), rng.uniform(-.48, .48), rng.uniform(.25, .75), rng.uniform(.14, .27), ('petal', 'petal_c', 'petal_b', 'petal')[k % 4], 6 + k % 3, .5, 'glow' if k % 2 else 'sun')
    fx(c, 'pulse', (-.8, 0, 1.0), 1.3); fx(c, 'pulse', (.8, 0, 1.0), 1.3); fx(c, 'seed', (0, 0, 1.2), 1)
    c = asset('C03_ENV_GROVE_BLOOM_001', 'Stage 3-3: one colossal night bloom'); rng = random.Random(3331); mound(c, M, 2.0, 1.4, 33)
    for k in range(8): a = TAU * k / 8; taper_tube(f'Lf{k}', c, [V(0, 0, .1), V(math.cos(a) * .9, math.sin(a) * .75, .45), V(math.cos(a) * 1.7, math.sin(a) * 1.35, .1)], [.12, .34, .04], M['fern_b'], 7, k)
    taper_tube('St', c, [V(0, 0, 0), V(.1, .05, .7), V(0, 0, 1.3)], [.22, .17, .2], M['fern'], 9, 1)
    for ring, (n, r, h, m) in enumerate(((9, 1.25, .35, 'petal'), (8, .9, .75, 'petal'), (6, .5, .9, 'petal_c'))):
        for k in range(n): a = TAU * k / n + ring * .3; taper_tube(f'P{ring}{k}', c, [V(0, 0, 1.25), V(math.cos(a) * r * .55, math.sin(a) * r * .55, 1.3 + h * .55), V(math.cos(a) * r, math.sin(a) * r, 1.3 + h)], [.12, .3 * r, .04], M[m], 8, k)
    sphere('H', c, .24, M['sun'], (0, 0, 1.6), 16, 12); fx(c, 'gold', (0, -.1, 1.75), 1.6); fx(c, 'spore', (0, -.1, 1.9), 1.5); fx(c, 'pulse', (0, -.4, 1.4), 2.2)
    c = asset('C03_ENV_GROVE_PERGOLA_001', 'Stage 3-3: ruined pergola walk under flowering vines'); rng = random.Random(3341); mound(c, M, 2.6, 1.1, 34)
    for k in range(4):
        for s in (-1, 1): col(f'C{k}{s}', c, M['stone'], -1.8 + k * 1.2, s * .55, 1.75 if (k, s) != (3, -1) else .8, .13, broken=(k, s) == (3, -1), seed=k * 2 + s)
        if k < 3: block(f'X{k}', c, (.14, 1.6, .12), M['timber'], (-1.8 + k * 1.2, 0, 1.84), rough=.01, seed=k)
    for s in (-1, 1): block(f'L{s}', c, (3.3 if s < 0 else 4.0, .13, .13), M['timber'], (-.4 if s < 0 else 0, s * .55, 1.96), rough=.01, seed=s + 4)
    canopy('V', c, M, rng, [(-1.4, 0, 2.05), (-.3, .1, 2.1), (.8, .2, 2.05)], .55, 4, ('leaf_b', 'leaf_v'), size=(.13, .24))
    for k in range(7): flower(f'F{k}', c, M, rng.uniform(-1.8, 1.2), rng.uniform(-.5, .3), 0, .15, ('petal', 'petal_c')[k % 2], 6, 2.25)
    vines('W', c, M, rng, -1.8, 1.2, -.6, 1.3, 1.9, 5, leaf='leaf_v'); fx(c, 'leaf', (-.4, -.4, 1.9), 1)
    c = asset('C03_ENV_BASE_103', 'Stage 3-3 finish: the garden pavilion over the star spring'); rng = random.Random(3351); mound(c, M, 2.9, 2.1, 35)
    for j, r in enumerate((2.4, 2.05, 1.7)): lathe(f'S{j}', c, [(0, 0), (r, 0), (r, .16), (0, .16)], M['stone' if j % 2 == 0 else 'stone_old'], seg=8, smooth=False).location = (0, 0, j * .16)
    lathe('Wa', c, [(0, 0), (.85, 0)], M['water'], seg=32, cap=False).location = (0, 0, .53); torus('WR', c, .9, .09, M['gold'], loc=(0, 0, .52), seg=40); sphere('Star', c, .2, M['glow'], (0, 0, 1.2), 16, 12); fx(c, 'beacon', (0, -.1, 1.2), 1.3)
    for k in range(8): a = TAU * k / 8 + TAU / 16; col(f'C{k}', c, M['stone'], math.cos(a) * 1.4, math.sin(a) * 1.4, 1.75, .14, .48, seed=k); flower(f'F{k}', c, M, math.cos(a) * 2.05, math.sin(a) * 2.0, .3, .2, ('petal', 'petal_b')[k % 2], z=.3)
    torus('E', c, 1.42, .14, M['stone'], loc=(0, 0, 2.32), seg=8, rseg=8)
    for k in range(8): a = TAU * k / 8 + TAU / 16; taper_tube(f'Pt{k}', c, [V(math.cos(a) * 1.65, math.sin(a) * 1.65, 2.35), V(math.cos(a) * 1.15, math.sin(a) * 1.15, 3.05), V(math.cos(a) * .35, math.sin(a) * .35, 3.35), V(0, 0, 3.75)], [.1, .42, .26, .04], M['slate'], 8, k); tube(f'Pr{k}', c, [V(math.cos(a) * 1.62, math.sin(a) * 1.62, 2.42), V(math.cos(a) * 1.2, math.sin(a) * 1.2, 3.35), V(0, 0, 3.8)], .035, M['gold'], 6)
    plate('Fi', c, [(0, -.1), (.15, .3), (0, .85), (-.15, .3)], .07, M['gold'], (0, 0, 3.85), (PI / 2, 0, 0)); fx(c, 'spore', (0, -1, .8), 1.6); steps('St', c, M['stone_old'], 1.1, 1, 2, -2.25, .1, .22)


# ============================================================================ 3-4 corrupted sanctuary
def blight(M):
    c = asset('C03_ENV_GROVE_PODS_001', 'Stage 3-4: swollen blight pods breathing on sick roots'); rng = random.Random(3401); mound(c, M, 2.0, 1.4, 41)
    for k in range(7): root(f'R{k}', c, M['sick'], rng, (0, 0), TAU * k / 7, 1.9, .17, .2)
    for k, (x, y, r) in enumerate(((0, .2, .62), (-.95, -.15, .42), (.9, -.25, .48), (.25, -.8, .3), (-.5, .75, .34))):
        sphere(f'P{k}', c, r, M['flesh'], (x, y, r * .85), 24, 16, 1.25)
        for j in range(6): a = TAU * j / 6; taper_tube(f'S{k}{j}', c, [V(x + math.cos(a) * r * .95, y + math.sin(a) * r * .95, .05), V(x + math.cos(a) * r * 1.04, y + math.sin(a) * r * 1.04, r * .9), V(x + math.cos(a) * r * .25, y + math.sin(a) * r * .25, r * 2.08)], [.09, .07, .03], M['sick'], 6, j)
        sphere(f'E{k}', c, r * .2, M['sickglow'], (x, y, r * 2.1), 12, 8); fx(c, 'voidpulse', (x, y - .1, r * 1.3), r * 2.3)
    fx(c, 'spore', (0, 0, 1.6), 1.6)
    c = asset('C03_ENV_GROVE_THORNS_001', 'Stage 3-4: aggressive thorn roots coiling out of the ground'); rng = random.Random(3411); mound(c, M, 2.2, 1.4, 42)
    for k in range(6):
        x, y, s = rng.uniform(-1.3, 1.0), rng.uniform(-.7, .7), rng.uniform(.8, 1.25); d = rng.choice((-1, 1)); pts = [V(x, y, -.1), V(x - d * .25, y, .9 * s), V(x + d * .25, y - .1, 1.75 * s), V(x + d * .95, y - .2, 1.85 * s), V(x + d * 1.25, y - .25, 1.2 * s)]; taper_tube(f'T{k}', c, pts, [.24, .2, .15, .1, .03], M['sick'], 9, k)
        for i in range(4):
            for j in range(3): p = pts[i].lerp(pts[i + 1], (j + .5) / 3); a = rng.uniform(0, TAU); crystal(f'N{k}{i}{j}', c, p, (math.cos(a), -.4, math.sin(a)), .3, .045, M['rootwood'], 4)
    fx(c, 'voidspark', (0, -.2, .8), 1); fx(c, 'voidpulse', (0, -.2, .3), 1.8); cluster('V', c, (.1, -.3, .05), M['violet'], rng, 5, .5, .4)
    c = asset('C03_ENV_GROVE_FRACTURE_001', 'Stage 3-4: sanctuary pillars torn open by a blight rift'); rng = random.Random(3421); mound(c, M, 2.4, 1.6, 43)
    block('Fa', c, (1.9, 2.1, .26), M['stone_old'], (-1.15, 0, .13), (.04, .06, 0), rough=.05, seed=1, sub=3); block('Fb', c, (1.9, 2.1, .26), M['stone_old'], (1.15, 0, .13), (-.04, -.08, .03), rough=.05, seed=2, sub=3); plate('Rift', c, [(-.2, -1.2), (.12, -.8), (-.02, -.2), (.22, .3), (-.05, 1.2), (-.28, .5), (-.12, 0), (-.3, -.6)], .04, M['sickglow'], (0, 0, .1), (0, 0, 0), 0)
    for k, (x, y, h, t) in enumerate(((-1.5, .65, 2.4, -.12), (-.75, .75, 1.7, .05), (.8, .75, 2.2, .16), (1.6, .6, 1.2, -.05), (-1.6, -.6, .9, .1))): o = col(f'C{k}', c, M['stone'], x, y, h, .22, .25, broken=k != 0, seed=k); o.rotation_euler = (0, t, 0)
    for k in range(4): root(f'R{k}', c, M['sick'], rng, (0, .4 - k * .3), (0.3, 2.8, -.5, 3.6)[k], 2.0, .2, .6)
    fx(c, 'voidpulse', (0, -.1, .3), 2.6); fx(c, 'voidspark', (0, .2, .5), 1.3); fx(c, 'mist', (0, -.2, .3), 1.2)
    c = asset('C03_ENV_GROVE_MAW_001', 'Stage 3-4: abnormal pitcher plant with too many teeth'); rng = random.Random(3431); mound(c, M, 1.7, 1.2, 44)
    for k in range(7): a = TAU * k / 7; taper_tube(f'L{k}', c, [V(0, 0, .1), V(math.cos(a) * .8, math.sin(a) * .65, .5), V(math.cos(a) * 1.5, math.sin(a) * 1.15, .05)], [.1, .26, .03], M['leaf_s'], 7, k)
    o = lathe('B', c, [(0, 0), (.35, 0), (.65, .5), (.6, 1.1), (.42, 1.5), (.62, 1.75), (.54, 1.75), (.35, 1.5), (0, 1.2)], M['flesh'], seg=26); o.rotation_euler = (.28, 0, 0); o = lathe('I', c, [(0, 0), (.38, 0)], M['sickglow'], seg=22, cap=False); o.location = (0, -.42, 1.4); o.rotation_euler = (.28, 0, 0)
    for k in range(13): a = TAU * k / 13; b = V(math.cos(a) * .58, math.sin(a) * .58 - .48, 1.68 + math.sin(a) * .16); crystal(f'T{k}', c, b, (-math.cos(a) * .8, -math.sin(a) * .8, .75), .34, .05, M['petal_c'], 4)
    taper_tube('Lid', c, [V(0, .05, 1.8), V(0, .15, 2.35), V(0, -.3, 2.7), V(0, -.7, 2.55)], [.12, .3, .32, .04], M['leaf_s'], 9, 3); fx(c, 'voidpulse', (0, -.5, 1.5), 1.6); fx(c, 'bubble', (0, -.5, 1.6), .8)
    for k in range(3): taper_tube(f'Td{k}', c, [V(0, .1, .4), V((k - 1) * .9, -.3, 1.3), V((k - 1) * 1.4, -.5, .9), V((k - 1) * 1.2 + .1, -.7, .5)], [.08, .06, .045, .02], M['sick'], 7, k)
    c = asset('C03_ENV_GROVE_HEART_001', 'Stage 3-4: the blight heart, hung in a cage of roots'); rng = random.Random(3441); mound(c, M, 2.3, 1.6, 45)
    for k in range(9): a = TAU * k / 9; taper_tube(f'R{k}', c, [V(math.cos(a) * 1.9, math.sin(a) * 1.4, -.05), V(math.cos(a) * 1.4, math.sin(a) * 1.1, .9), V(math.cos(a) * .95, math.sin(a) * .8, 2.0), V(math.cos(a) * .25, math.sin(a) * .2, 2.9)], [.22, .17, .12, .06], M['sick'], 8, k)
    o = sphere('H', c, .7, M['flesh'], (0, 0, 1.45), 28, 20, 1.2); sphere('H2', c, .42, M['flesh'], (.42, -.1, 1.85), 20, 14)
    for k in range(7): a = TAU * k / 7; tube(f'V{k}', c, [V(0, -.1, 2.35), V(math.cos(a) * .6, math.sin(a) * .6 - .05, 1.8), V(math.cos(a) * .7, math.sin(a) * .72, 1.3), V(math.cos(a) * .25, math.sin(a) * .25, .62)], .04, M['sickglow'], 6)
    fx(c, 'voidpulse', (0, -.3, 1.45), 3.2); fx(c, 'voidspark', (0, -.3, 1.5), 1.5); fx(c, 'mist', (0, -.4, .2), 1.4)
    c = asset('C03_ENV_BASE_104', 'Stage 3-4 finish: the split sanctuary, its sun disc held by sick roots'); rng = random.Random(3451); mound(c, M, 2.9, 2.0, 46)
    for j, (w, d) in enumerate(((5.0, 3.3), (4.4, 2.8), (3.8, 2.3))): block(f'P{j}', c, (w, d, .18), M['stone_old' if j % 2 == 0 else 'stone'], (0, 0, .09 + j * .18), rough=.03, seed=j, sub=3)
    for s in (-1, 1):
        for k in range(3): col(f'C{s}{k}', c, M['stone'], s * (.95 + k * .42), -.75 + k * .65, 2.2 - (.9 if (s, k) == (1, 0) else 0), .17, .54, broken=(s, k) == (1, 0), seed=k + s * 4)
        block(f'R{s}', c, (1.6, 2.1, .2), M['slate'], (s * 1.25, .1, 2.95 + (.1 if s < 0 else -.15)), (0, s * .32 + (.12 if s > 0 else 0), 0), rough=.04, seed=s + 7, sub=3)
    torus('Sun', c, .8, .13, M['gold'], loc=(0, .5, 2.1), rot=(PI / 2, 0, 0), seg=40); sphere('Sc', c, .45, M['sickglow'], (0, .45, 2.1), 22, 16)
    for k in range(12): a = TAU * k / 12; crystal(f'Ry{k}', c, (math.cos(a) * .9, .5, 2.1 + math.sin(a) * .9), (math.cos(a), 0, math.sin(a)), .4 if k % 2 else .25, .06, M['gold'], 4)
    for k in range(6): a = PI * .1 + k * PI * .16; taper_tube(f'Rt{k}', c, [V(math.cos(a) * 2.4, -.4 - k % 2 * .5, 0), V(math.cos(a) * 1.8, -.3, 1.2), V(math.cos(a) * 1.0, 0, 2.0), V(math.cos(a) * .5, .3, 2.2)], [.24, .19, .13, .05], M['sick'], 8, k)
    fx(c, 'beacon', (0, .4, 2.1), .9); fx(c, 'voidpulse', (0, .4, 2.1), 2.0); fx(c, 'voidspark', (0, 0, 1.8), 1.4); fx(c, 'mist', (0, -1, .4), 1.6)


# ============================================================================ 3-5 the king's living throne
def court(M):
    c = asset('C03_ENV_GROVE_ROOTTHRONE_001', 'Stage 3-5: the living throne, woven of roots under a thorn halo'); rng = random.Random(3501); mound(c, M, 2.5, 1.8, 51)
    for j, r in enumerate((2.0, 1.6)): o = lathe(f'S{j}', c, [(0, 0), (r, 0), (r, .2), (0, .2)], M['stone_old' if j == 0 else 'stone'], seg=9, smooth=False); o.location = (0, 0, j * .2); o.scale = (1, .8, 1)
    block('Seat', c, (1.15, .9, .5), M['rootwood'], (0, .1, .65), rough=.06, seed=2, sub=3); block('Ms', c, (.9, .7, .1), M['leaf_b'], (0, .02, .93), rough=.04, seed=3)
    for s in (-1, 1):
        for k in range(5): x = s * (.45 + k * .16); taper_tube(f'B{s}{k}', c, [V(x * 1.9, .7, 0), V(x * 1.15, .65, 1.0 + k * .05), V(x * .75, .6, 2.2 - k * .12), V(x * 1.5, .5, 3.0 - k * .28)], [.2, .17, .13, .04], M['rootwood'], 8, k + s * 6)
        taper_tube(f'Ar{s}', c, [V(s * .7, .6, 1.3), V(s * .78, 0, 1.25), V(s * .75, -.5, 1.1), V(s * .85, -.7, .5)], [.13, .13, .12, .06], M['rootwood'], 8, s + 3); root(f'Rt{s}', c, M['rootwood'], rng, (s * .9, -.4), -PI / 2 + s * .8, 1.5, .2, .2)
    torus('Ha', c, .85, .06, M['gold'], loc=(0, .5, 2.35), rot=(PI / 2, 0, 0), seg=40)
    for k in range(13): a = PI * k / 12; crystal(f'Hp{k}', c, (math.cos(a) * .9, .5, 2.35 + math.sin(a) * .9), (math.cos(a), 0, math.sin(a)), .55 if k % 2 == 0 else .32, .06, M['violet' if k % 2 == 0 else 'gold'], 5)
    sphere('Ey', c, .17, M['glow'], (0, .42, 2.35), 16, 12); fx(c, 'pulse', (0, .35, 2.4), 2.2); fx(c, 'spore', (0, -.2, 1.2), 1.4); cluster('V1', c, (-1.5, -.2, .1), M['violet'], rng, 6, .8, .35); cluster('V2', c, (1.5, -.1, .1), M['violet'], rng, 6, .7, .35)
    c = asset('C03_ENV_GROVE_KINGSTATUE_001', 'Stage 3-5: root-fused statue of a crowned forest king'); rng = random.Random(3511); mound(c, M, 1.6, 1.2, 52); statue('K', c, M, 0, 0, 3.0, M['stone'], 8, staff=True, crown=True)
    for k in range(6): a = TAU * k / 6; taper_tube(f'R{k}', c, [V(math.cos(a) * 1.3, math.sin(a) * 1.0, -.05), V(math.cos(a) * .7, math.sin(a) * .6, .5), V(math.cos(a + .9) * .48, math.sin(a + .9) * .46, 1.2), V(math.cos(a + 1.8) * .36, math.sin(a + 1.8) * .36, 1.8)], [.17, .14, .1, .03], M['rootwood'], 8, k)
    cluster('V', c, (.45, -.5, 3.05), M['violet'], rng, 4, .35, .1); fx(c, 'pulse', (.45, -.55, 3.2), 1.0); vines('W', c, M, rng, -.35, .35, -.5, 1, 1.9, 3)
    c = asset('C03_ENV_GROVE_THORNWALL_001', 'Stage 3-5: thorn hedge wall with violet buds'); rng = random.Random(3521); mound(c, M, 2.5, .9, 53)
    for k in range(9):
        x = -2.0 + k * .5; pts = [V(x - .4, rng.uniform(-.2, .3), 0), V(x, rng.uniform(-.25, .25), .8), V(x + .5, rng.uniform(-.2, .2), 1.35 + rng.uniform(-.2, .25)), V(x + 1.0, rng.uniform(-.2, .2), .7), V(x + 1.1, 0, 0)]; pts = [V(min(2.4, p.x), p.y, p.z) for p in pts]; taper_tube(f'B{k}', c, pts, [.15, .13, .11, .1, .08], M['rootwood'], 8, k)
        for i in range(3): p = pts[i].lerp(pts[i + 1], .5); crystal(f'N{k}{i}', c, p, (rng.uniform(-.6, .6), -.7, rng.uniform(.1, 1)), .42, .05, M['gold' if k % 3 == 0 else 'rootwood'], 4)
    canopy('L', c, M, rng, [(-1.3, .1, .9), (0, .1, 1.1), (1.3, .1, .9)], .5, 3, ('leaf_b', 'leaf_v'), size=(.12, .22))
    for k in range(4): flower(f'F{k}', c, M, -1.5 + k, -.35, 0, .17, 'petal', 6, 1.05); fx(c, 'pulse', (-1.5 + k, -.4, 1.1), .6)
    c = asset('C03_ENV_GROVE_VIOLET_001', 'Stage 3-5: violet crystal outcrop gripped by roots'); rng = random.Random(3531); mound(c, M, 1.7, 1.2, 54); cluster('A', c, (0, .1, 0), M['violet'], rng, 11, 1.9, .65); cluster('B', c, (-.9, -.3, 0), M['violet'], rng, 5, .8, .35)
    for k in range(6): a = TAU * k / 6 + .3; taper_tube(f'R{k}', c, [V(math.cos(a) * 1.5, math.sin(a) * 1.1, -.05), V(math.cos(a) * .8, math.sin(a) * .7, .35), V(math.cos(a) * .35, math.sin(a) * .35, 1.0)], [.13, .12, .04], M['rootwood'], 7, k)
    fx(c, 'pulse', (0, -.1, .9), 2.2); fx(c, 'glint', (.2, -.2, 1.5), 1); fx(c, 'spore', (0, 0, .8), 1.2)
    c = asset('C03_ENV_GROVE_STANDARD_001', 'Stage 3-5: royal standards with the leaf crown'); rng = random.Random(3541); mound(c, M, 1.6, .9, 55)
    for s in (-1, 1):
        x = s * .75; block(f'Ft{s}', c, (.5, .5, .25), M['stone_old'], (x, 0, .12), rough=.03, seed=s + 2); tube(f'P{s}', c, [V(x, 0, .2), V(x, 0, 2.9)], .05, M['copper']); tube(f'Cr{s}', c, [V(x - .42, -.03, 2.5), V(x + .42, -.03, 2.5)], .04, M['gold']); plate(f'Bn{s}', c, [(-.38, 0), (.38, 0), (.34, -1.4), (0, -1.75), (-.34, -1.4)], .03, M['banner'], (x, -.06, 2.48), (PI / 2 - .04, 0, 0), 0)
        for k in range(5): a = PI * (.1 + .2 * k); crystal(f'L{s}{k}', c, (x, -.1, 1.75), (math.cos(a), -.05, math.sin(a)), .32 if k != 2 else .42, .045, M['gold'], 4)
        sphere(f'O{s}', c, .1, M['glow'], (x, 0, 3.0), 12, 8); fx(c, 'glow', (x, 0, 3.0), .6)
    c = asset('C03_ENV_BASE_105', "Stage 3-5 finish: the forest king's crown hall, roots rising into a crown"); rng = random.Random(3551); mound(c, M, 3.0, 2.1, 56)
    for j, r in enumerate((2.5, 2.15)): o = lathe(f'S{j}', c, [(0, 0), (r, 0), (r, .2), (0, .2)], M['stone_old' if j == 0 else 'stone'], seg=9, smooth=False); o.location = (0, 0, j * .2); o.scale = (1, .82, 1)
    lathe('Hl', c, [(0, .35), (1.25, .35), (1.15, .7), (1.0, 1.9), (1.2, 2.1), (1.2, 2.3), (0, 2.3)], M['stone'], seg=9, smooth=False); torus('Cr', c, 1.2, .1, M['gold'], loc=(0, 0, 2.35), seg=40)
    for k in range(9):
        a = TAU * k / 9 - PI / 2; tall = k % 2 == 0; taper_tube(f'C{k}', c, [V(math.cos(a) * 1.9, math.sin(a) * 1.55, 0), V(math.cos(a) * 1.35, math.sin(a) * 1.25, 1.2), V(math.cos(a) * 1.2, math.sin(a) * 1.2, 2.5), V(math.cos(a) * 1.6, math.sin(a) * 1.5, 3.5 if tall else 3.0)], [.26, .22, .17, .03], M['rootwood'], 9, k)
        if tall: crystal(f'V{k}', c, (math.cos(a) * 1.18, math.sin(a) * 1.18, 2.4), (math.cos(a) * .3, math.sin(a) * .3, 1), .85, .13, M['violet'], 6)
    sphere('Or', c, .42, M['glow'], (0, 0, 2.85), 22, 16); fx(c, 'beacon', (0, -.1, 2.85), 1.1); fx(c, 'pulse', (0, -.1, 2.85), 2.4); leafarch('D', c, M['gold'], 1.0, 1.4, (0, -1.2, .35), .24, .13, 6, (), 8); block('Dk', c, (.65, .1, 1.0), M['dark'], (0, -1.08, .85), rough=0); block('Dg', c, (.35, .05, .7), M['glow'], (0, -1.15, .72), rough=0)
    canopy('L', c, M, rng, [(-1.6, .4, 2.0), (1.6, .4, 2.0)], .5, 4, ('leaf_b', 'leaf_v'), size=(.16, .28)); steps('St', c, M['stone_old'], 1.1, 1, 3, -1.6, .13, .24); fx(c, 'leaf', (-1, -.5, 2.2), 1); fx(c, 'spore', (0, -1, 1), 1.6)


def main():
    start(); M = materials()
    shared(M); entrance(M); settlement(M); garden(M); blight(M); court(M)
    finish(3, 'GROVE', sway={'C03_ENV_GROVE_TREE_001': .35, 'C03_ENV_GROVE_TREE_002': .5, 'C03_ENV_GROVE_TREE_003': .6, 'C03_ENV_GROVE_FERNS_001': .4, 'C03_ENV_GROVE_FLOWERS_001': .7,
                             'C03_ENV_GROVE_PODS_001': .25, 'C03_ENV_GROVE_MAW_001': .5, 'C03_ENV_GROVE_BLOOM_001': .35, 'C03_ENV_GROVE_STANDARD_001': .25})


if __name__ == '__main__': main()
