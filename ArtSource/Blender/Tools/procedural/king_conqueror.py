"""Procedural source for KING, THE CONQUEROR (Chapter 3 boss, Aethergrove), user request 2026-12-10.

    blender -b --factory-startup --python king_conqueror.py -- --out <dir> [--quick] [--save] [--only Down,Right]

An ancient sovereign overtaken by the corrupted forest, deliberately unlike Jack (lean striding knight) and Queen (slender
gliding gown): a colossal, broad-shouldered figure in blackened obsidian plate fused with twisted bark and roots, muted-gold
engravings, moss growth, thorned layered pauldrons, a violet chest crystal, a weathered stone-and-metal mask with deep violet
eyes, a tall crown grown from twisted branches with thorn spires and violet crystal shards, a layered cape of dark purple
cloth and torn leaves with root tendrils, and a massive root-forged greatclub whose head holds a violet crystal.
Shares the camera, lights and pivot of jack_vanguard.py (orthographic 35 degrees above the ground, the existing enemy view).

Renders (transparent PNG, Cycles):
    <out>/<Dir>_<Mode>_<frame>.png   Dir = Down Up Left Right, Mode = Idle Move Attack Slam Prep Cast Recover Hit Death, 4 frames
    <out>/portrait.png               upper-body portrait (boss bar, Monster Index)
    <out>/RootSpike_<f>.png          modular Root Binding eruption segment, 4 growth frames (256 px)
    <out>/RootWrap_<f>.png           roots coiling around a tower base, 4 growth frames (256 px)
Cell 320x320, ground pivot at (0.5, 0.74). --save writes ArtSource/Blender/Characters/C03_BOSS_KING_001.blend.
tools/build-king.py composes the atlases.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
_src = (HERE / 'jack_vanguard.py').read_text(encoding='utf-8')
_ns = {'__file__': str(HERE / 'jack_vanguard.py'), '__name__': 'jack_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'jack_vanguard.py'), 'exec'), _ns)   # helpers only, no render
NB, lathe, torus, tube, star, crystal, sphere, block, obj = (_ns[k] for k in ('NB', 'lathe', 'torus', 'tube', 'star', 'crystal', 'sphere', 'block', 'obj'))
faceted, blade_shape, rig_scene, mat_metal = _ns['faceted'], _ns['blade_shape'], _ns['rig_scene'], _ns['mat_metal']
TAU = math.tau
BLENDER_ROOT = Path(__file__).resolve().parents[2]
DIRS = {'Down': 0.0, 'Right': math.pi / 2, 'Up': math.pi, 'Left': -math.pi / 2}
MODES = ['Idle', 'Move', 'Attack', 'Slam', 'Prep', 'Cast', 'Recover', 'Hit', 'Death']
W = {}

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(argv[argv.index('--out') + 1]) if '--out' in argv else BLENDER_ROOT / 'Renders' / 'King'
_ns['QUICK'] = '--quick' in argv


def smooth(o, levels=1):
    m = o.modifiers.new('Sub', 'SUBSURF'); m.levels = levels; m.render_levels = levels
    for p in getattr(o.data, 'polygons', []): p.use_smooth = True
    return o


def strand(name, coll, pts, r0, r1, mat, res=12):
    """A tapered curve (root, branch, thorn vine): radius r0 at the start to r1 at the tip."""
    o = tube(name, coll, pts, 1.0, mat, res); bp = o.data.splines[0].bezier_points
    for i, p in enumerate(bp): p.radius = r0 + (r1 - r0) * i / max(1, len(bp) - 1)
    return o


def twisted_root(name, coll, path, r0, r1, mat, strands=3, turns=1.6, seed=0, spread=.6):
    """Several tapered strands braided around a path: the root and branch look of the whole character."""
    rng = random.Random(seed); out = []; path = [Vector(p) for p in path]; n = 9
    def at(t):
        k = min(len(path) - 2, int(t * (len(path) - 1))); u = t * (len(path) - 1) - k; return path[k].lerp(path[k + 1], u)
    for s in range(strands):
        ph = TAU * s / strands + rng.uniform(-.3, .3); pts = []
        for i in range(n):
            t = i / (n - 1); c = at(t); d = (at(min(1, t + .05)) - at(max(0, t - .05))).normalized()
            a = d.orthogonal().normalized(); b = d.cross(a).normalized(); r = (r0 + (r1 - r0) * t) * spread; ang = ph + turns * TAU * t
            pts.append(tuple(c + a * math.cos(ang) * r + b * math.sin(ang) * r))
        out.append(strand('%s_%d' % (name, s), coll, pts, r0 * .62, max(.002, r1 * .55), mat))
    return out


def materials():
    nb = NB('King_ObsidianPlate'); n = nb.noise(16, 5).outputs['Fac']
    plate = nb.bsdf(nb.mixc(nb.mrange(n, .35, .7), (.035, .05, .035), (.13, .15, .105)), nb.mrange(n, .3, .7, .2, .34), .55, nb.bump(n, .09, .004), coat=.85)
    nb = NB('King_Bark'); b = nb.noise(40, 6).outputs['Fac']
    bark = nb.bsdf(nb.mixc(nb.mrange(b, .3, .72), (.04, .035, .02), (.14, .115, .065)), .8, 0.0, nb.bump(b, .5, .02))
    nb = NB('King_Moss'); m = nb.noise(120, 4).outputs['Fac']
    moss = nb.bsdf(nb.mixc(nb.mrange(m, .3, .7), (.03, .085, .015), (.11, .25, .04)), .95, 0.0, nb.bump(m, .4, .006), sheen=.1)
    nb = NB('King_Cape'); c = nb.noise(50, 3).outputs['Fac']
    cape = nb.bsdf(nb.mixc(nb.mrange(c, .3, .7), (.09, .025, .13), (.24, .07, .3)), .75, 0.0, nb.bump(c, .15, .003), sheen=.3)
    nb = NB('King_Leaf'); l = nb.noise(70, 3).outputs['Fac']
    leaf = nb.bsdf(nb.mixc(nb.mrange(l, .3, .7), (.03, .1, .02), (.12, .28, .06)), .65, 0.0, nb.bump(l, .2, .003), sheen=.05)
    nb = NB('King_Stone'); s = nb.noise(30, 5).outputs['Fac']
    stone = nb.bsdf(nb.mixc(nb.mrange(s, .3, .7), (.07, .075, .07), (.2, .2, .19)), .9, 0.0, nb.bump(s, .3, .005))
    return dict(
        plate=plate, bark=bark, moss=moss, cape=cape, leaf=leaf, stone=stone,
        gold=mat_metal('King_AncientGold', (.78, .58, .26), .3, 1.0, .3),
        steel=mat_metal('King_DarkMetal', (.06, .065, .06), .32, 1.0, .3),
        under=NB('King_Undersuit').bsdf((.016, .02, .014), .8),
        violet=NB('King_Violet').bsdf((.34, .08, .8), .2, 0.0, None, (.42, .06, 1.0), 1.5),
        vein=NB('King_Vein').bsdf((.5, .2, .95), .4, 0.0, None, (.52, .12, 1.0), 5.0),
        green=NB('King_Green').bsdf((.35, .9, .3), .4, 0.0, None, (.3, .95, .25), 1.6),
        eye=NB('King_Eye').bsdf((.6, .25, 1.0), .3, 0.0, None, (.55, .15, 1.0), 6.0),
    )


def cape_mesh(name, coll, mat, seed=7, W_=1.12, L=1.55, top=1.66, back=.3):
    """Heavy layered cape, torn into leaf-like tongues at the hem; shape keys Sway and Billow."""
    rng = random.Random(seed); cols, rows = 18, 12
    tear = [L * (.68 + .32 * rng.random()) if k % 2 else L * (.86 + .14 * rng.random()) for k in range(cols + 1)]
    def P(i, j, sway=0.0, billow=0.0):
        u = i / cols - .5; v = j / rows; w = W_ * (.72 + .5 * v); x = u * w + sway * .26 * v * v
        y = back + .12 * (1 - math.cos(u * math.pi)) + .05 * math.sin(u * 7 * math.pi) * v + .1 * v + billow * .5 * v * v
        return (x, y, top - tear[i] * v + billow * .25 * v * v)
    bm = bmesh.new(); vs = [[bm.verts.new(P(i, j)) for j in range(rows + 1)] for i in range(cols + 1)]
    for i in range(cols):
        for j in range(rows): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    o = obj(name, coll, bm, mat, True, [('SOLIDIFY', dict(thickness=.012))])
    o.shape_key_add(name='Basis')
    for key, kw in (('Sway', dict(sway=1.0)), ('Billow', dict(billow=1.0))):
        sk = o.shape_key_add(name=key); k = 0
        for i in range(cols + 1):
            for j in range(rows + 1): sk.data[k].co = P(i, j, **kw); k += 1
    return o


def leaf(name, coll, loc, normal, size, mat, rng):
    """A torn, slightly cupped leaf blade (cape layering, crown growth, moss tufts)."""
    pts = [(0, 0), (size * .34, size * .35), (size * .28, size * .78), (0, size), (-size * .3, size * .74), (-size * .36, size * .3)]
    o = blade_shape(name, coll, [(x, z) for x, z in pts], .006, mat)
    d = Vector(normal).normalized(); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.rotation_euler[2] += rng.uniform(-.6, .6)
    o.location = loc; return o


def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    coll = bpy.data.collections.new('C03_BOSS_KING_001'); bpy.context.scene.collection.children.link(coll)
    M = materials(); J = {}; rng = random.Random(3)

    def joint(name, loc, parent=None):
        e = bpy.data.objects.new('J_' + name, None); coll.objects.link(e); e.empty_display_size = .08
        e.location = loc
        if parent is not None: e.parent = J[parent]; e.location = Vector(loc) - W[parent]
        W[name] = Vector(loc); J[name] = e; return e

    def attach(o, j):
        if isinstance(o, list):
            for x in o: attach(x, j)
            return o
        o.location = Vector(o.location) - W[j]; o.parent = J[j]; return o
    joint('root', (0, 0, 0)); joint('hips', (0, 0, 1.05), 'root'); joint('torso', (0, 0, 1.12), 'hips'); joint('head', (0, 0, 1.86), 'torso')
    joint('cape', (0, .26, 1.74), 'torso')
    for s, side in ((-1, 'R'), (1, 'L')):
        joint('shoulder' + side, (.56 * s, 0, 1.7), 'torso'); joint('elbow' + side, (.62 * s, -.03, 1.34), 'shoulder' + side)
        joint('hand' + side, (.64 * s, -.1, 1.02), 'elbow' + side)
        joint('thigh' + side, (.21 * s, 0, 1.02), 'hips'); joint('knee' + side, (.22 * s, -.03, .55), 'thigh' + side)
    # legs: heavy greaves of obsidian plate bound with bark, root-wrapped knees, broad sabatons
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .22 * s
        attach(block('Thigh' + side, coll, (.25, .26, .46), M['under'], (x, 0, .8)), 'thigh' + side)
        attach(faceted('Cuisse' + side, coll, [(0, .6), (.14, .62), (.16, .8), (.14, .98), (0, 1.0)], M['plate'], 7, .9, (x, -.02, 0)), 'thigh' + side)
        attach(sphere('Knee' + side, coll, .1, M['steel'], (x, -.12, .55), seg=8, ring=6), 'knee' + side)
        attach(twisted_root('KneeRoot' + side, coll, [(x - .1, -.08, .64), (x, -.17, .55), (x + .1, -.08, .46)], .025, .012, M['bark'], 2, 1.0, 5), 'knee' + side)
        attach(faceted('Greave' + side, coll, [(0, .06), (.12, .07), (.14, .18), (.14, .36), (.11, .5), (0, .52)], M['plate'], 7, .92, (x, 0, 0)), 'knee' + side)
        attach(tube('GreaveGold' + side, coll, [(x - .1, -.11, .3), (x, -.135, .36), (x + .1, -.11, .3)], .008, M['gold']), 'knee' + side)
        attach(block('Sabaton' + side, coll, (.2, .36, .1), M['plate'], (x, -.08, .05)), 'knee' + side)
        for k in range(3): attach(strand('ToeRoot%s%d' % (side, k), coll, [(x + (k - 1) * .06, -.2, .06), (x + (k - 1) * .09, -.3, .02), (x + (k - 1) * .12, -.36, .0)], .018, .004, M['bark']), 'knee' + side)
    # hips: layered bark-and-plate tassets with a moss-hung front panel
    attach(faceted('Faulds', coll, [(.34, 1.14), (.38, 1.02), (.45, .84), (.5, .66), (.44, .62)], M['plate'], 9, .8), 'hips')
    attach(torus('Belt', coll, .37, .035, M['gold'], loc=(0, 0, 1.1), seg=9, rseg=6), 'hips').scale = (1, .8, 1)
    pan = blade_shape('Tabard', coll, [(-.16, 1.08), (.16, 1.08), (.14, .58), (0, .42), (-.14, .58)], .02, M['cape']); pan.location = (0, -.39, 0); attach(pan, 'hips')
    for k in range(5):
        a = math.pi * (.2 + .6 * k / 4) + math.pi
        attach(leaf('HipLeaf%d' % k, coll, (math.cos(a) * .42, math.sin(a) * .34, .8), (math.cos(a), math.sin(a), -.8), .26, M['leaf'], rng), 'hips')
    # torso: massive cuirass, root-fused, gold engraving, violet chest crystal in a root cage, moss on the plates
    attach(faceted('Cuirass', coll, [(0, 1.02), (.32, 1.04), (.38, 1.2), (.5, 1.44), (.53, 1.6), (.44, 1.74), (.22, 1.82), (0, 1.83)], M['plate'], 9, .74), 'torso')
    attach(faceted('Plackart', coll, [(0, 1.06), (.28, 1.08), (.32, 1.24), (.24, 1.34), (0, 1.36)], M['steel'], 9, .82, (0, -.03, 0)), 'torso')
    attach(crystal('ChestCrystal', coll, (0, -.36, 1.5), (0, -1, 0), .16, .085, M['violet'], 4, random.Random(1)), 'torso')
    J['chest'] = J.get('chest') or None
    cage = []
    for k in range(6):
        a = TAU * k / 6
        cage += twisted_root('ChestCage%d' % k, coll, [(math.cos(a) * .16, -.35, 1.5 + math.sin(a) * .16), (math.cos(a) * .1, -.4, 1.5 + math.sin(a) * .1)], .02, .008, M['bark'], 2, .6, 20 + k)
    attach(cage, 'torso')
    for s in (-1, 1):
        attach(tube('Engrave%d' % s, coll, [(.06 * s, -.37, 1.34), (.2 * s, -.34, 1.3), (.34 * s, -.27, 1.38), (.42 * s, -.2, 1.52)], .007, M['gold']), 'torso')
        attach(tube('Vein%d' % s, coll, [(.1 * s, -.37, 1.58), (.24 * s, -.32, 1.64), (.36 * s, -.24, 1.7)], .005, M['vein']), 'torso')
        attach(twisted_root('SideRoot%d' % s, coll, [(.42 * s, -.1, 1.1), (.5 * s, -.05, 1.35), (.5 * s, -.1, 1.6), (.4 * s, -.2, 1.76)], .035, .015, M['bark'], 3, 1.3, 30 + s), 'torso')
    for k in range(9):
        a = math.pi * (.15 + .7 * rng.random()) + math.pi; z = 1.2 + .5 * rng.random()
        for q in range(3):
            attach(sphere('Moss%d_%d' % (k, q), coll, .03 + .02 * rng.random(), M['moss'], (math.cos(a) * .47 + rng.uniform(-.04, .04), math.sin(a) * .35 + rng.uniform(-.03, .03), z + rng.uniform(-.04, .04)), seg=8, ring=6, squash=.6), 'torso')
    attach(faceted('Gorget', coll, [(.22, 1.76), (.27, 1.8), (.25, 1.9), (.15, 1.92)], M['plate'], 9, .9), 'torso')
    # pauldrons: three stacked thorned plates per side with root growth and a violet shard
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .58 * s; sh = 'shoulder' + side
        for k in range(3):
            r = .28 - .05 * k; z = 1.78 - .1 * k
            p = smooth(lathe('Pauldron%s%d' % (side, k), coll, [(0, .1), (r * .7, .08), (r, .02), (r * 1.04, -.03)], M['plate'], seg=9)); p.location = (x + .03 * s * k, 0, z); p.rotation_euler = (0, .5 * s, 0); attach(p, sh)
            attach(torus('PauldronGold%s%d' % (side, k), coll, r * 1.02, .01, M['gold'], loc=(x + .03 * s * k, 0, z - .025), rot=(0, .5 * s, 0), seg=9, rseg=4), sh)
        for k, (dx, dz, ax, L) in enumerate(((.0, .14, (.3 * s, .1, 1), .42), (.14, .08, (.95 * s, .1, .5), .34), (-.1, .12, (-.05 * s, .6, 1), .32), (.08, .02, (.8 * s, -.4, .2), .22))):
            attach(crystal('Thorn%s%d' % (side, k), coll, (x + dx * s, 0, 1.78 + dz), ax, L, .05, M['bark'], 5, random.Random(40 + k)), sh)
        attach(crystal('ShoulderShard' + side, coll, (x + .05 * s, -.12, 1.84), (.4 * s, -.5, 1), .2, .04, M['violet'], 4, random.Random(48)), sh)
        attach(twisted_root('ShoulderRoot' + side, coll, [(x - .1 * s, .1, 1.9), (x + .1 * s, .15, 2.0), (x + .25 * s, .12, 2.1)], .03, .006, M['bark'], 3, 1.0, 50), sh)
        for k in range(3): attach(leaf('ShoulderLeaf%s%d' % (side, k), coll, (x + (k - 1) * .1 * s, .14, 1.8), (.2 * s, .9, .5), .2, M['leaf'], rng), sh)
        attach(tube('UpperArm' + side, coll, [(x, 0, 1.6), (.62 * s, -.03, 1.34)], .09, M['under']), sh)
        attach(faceted('Vambrace' + side, coll, [(0, 0), (.1, .01), (.11, .15), (.09, .3), (0, .31)], M['plate'], 7, 1.0, (.63 * s, -.06, 1.02)), 'elbow' + side)
        attach(twisted_root('ArmRoot' + side, coll, [(.63 * s, -.06, 1.05), (.66 * s, -.12, 1.18), (.62 * s, -.08, 1.32)], .03, .015, M['bark'], 2, 1.6, 60), 'elbow' + side)
        attach(sphere('Couter' + side, coll, .085, M['gold'], (.62 * s, 0, 1.34), seg=7, ring=5), 'elbow' + side)
        attach(block('Gauntlet' + side, coll, (.14, .15, .16), M['steel'], (.64 * s, -.1, .99)), 'hand' + side)
    # head: weathered stone mask in a dark metal helm, deep violet eyes, root tendrils over the brow and jaw
    attach(faceted('Helm', coll, [(0, 1.83), (.15, 1.84), (.19, 1.95), (.18, 2.08), (.12, 2.16), (0, 2.18)], M['steel'], 7, .95), 'head')
    attach(faceted('Mask', coll, [(0, 1.86), (.12, 1.88), (.15, 1.98), (.14, 2.07), (0, 2.1)], M['stone'], 6, .62, (0, -.12, 0)), 'head')
    for s in (-1, 1):
        attach(block('Eye%d' % s, coll, (.065, .02, .024), M['eye'], (.058 * s, -.215, 2.02), (0, .25 * s, .18 * s), bevel=.004), 'head')
        attach(strand('Brow%d' % s, coll, [(.02 * s, -.2, 2.06), (.09 * s, -.19, 2.08), (.16 * s, -.12, 2.12)], .012, .004, M['bark']), 'head')
        attach(strand('Jaw%d' % s, coll, [(.13 * s, -.12, 1.92), (.08 * s, -.18, 1.87), (.02 * s, -.19, 1.85)], .014, .006, M['bark']), 'head')
        attach(tube('MaskCrack%d' % s, coll, [(.03 * s, -.2, 1.98), (.07 * s, -.19, 1.94), (.06 * s, -.19, 1.9)], .003, M['vein']), 'head')
    attach(crystal('Nose', coll, (0, -.2, 2.03), (0, -.2, -1), .1, .02, M['stone'], 4, random.Random(70)), 'head')
    # crown: a gold circlet from which twisted branch spires and thorns grow, tipped with violet crystal shards
    attach(torus('Circlet', coll, .175, .024, M['gold'], loc=(0, 0, 2.13), seg=9, rseg=5), 'head')
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * .44; h = (.62, .5, .4, .32, .26)[abs(k - 4)]
        bx, by = math.cos(a) * .175, math.sin(a) * .16; ox, oy = math.cos(a) * .1, math.sin(a) * .1
        path = [(bx, by, 2.14), (bx + ox * .4, by + oy * .4, 2.14 + h * .45), (bx + ox, by + oy, 2.14 + h)]
        attach(twisted_root('Spire%d' % k, coll, path, .03, .006, M['bark'], 2, 1.2, 80 + k, .5), 'head')
        if k % 2 == 0:
            attach(crystal('CrownShard%d' % k, coll, path[-1], (ox, oy, 1), .1 + .06 * (k == 4), .022, M['violet'], 4, random.Random(90 + k)), 'head')
        else:
            attach(crystal('CrownThorn%d' % k, coll, path[1], (ox * 3, oy * 3, .4), .1, .014, M['bark'], 4, random.Random(100 + k)), 'head')
    for k in range(4):
        a = math.pi / 2 + (k - 1.5) * .5
        attach(leaf('CrownLeaf%d' % k, coll, (math.cos(a) * .18, math.sin(a) * .16, 2.16), (math.cos(a), math.sin(a), .6), .14, M['leaf'], rng), 'head')
    attach(crystal('CrownJewel', coll, (0, -.18, 2.15), (0, -1, .4), .07, .03, M['violet'], 4, random.Random(110)), 'head')
    # cape: layered purple cloth with a torn leaf mantle and trailing root tendrils
    c = cape_mesh('Cape', coll, M['cape']); attach(c, 'cape'); J['capeobj'] = c
    for k in range(10):
        a = math.pi * (.1 + .8 * k / 9)
        attach(leaf('MantleLeaf%d' % k, coll, (math.cos(a) * .42, .26 + math.sin(a) * .12, 1.74 - .04 * (k % 3)), (math.cos(a) * .4, .9, -.6), .3, M['leaf'], rng), 'cape')
    for k in range(4):
        x0 = (k - 1.5) * .26
        attach(twisted_root('CapeRoot%d' % k, coll, [(x0, .4, 1.5), (x0 * 1.2, .5, 1.0), (x0 * 1.4, .62, .4)], .02, .004, M['bark'], 2, 1.8, 120 + k), 'cape')
    # greatclub (right hand): twisted root haft bound in gold, a heavy obsidian-and-bark head caging a violet crystal
    hx, hy, hz = -.64, -.16, .99; g = []
    g += twisted_root('ClubHaft', coll, [(hx, hy, hz - .7), (hx, hy, hz + .3), (hx, hy, hz + 1.15)], .05, .06, M['bark'], 3, 2.2, 130, .55)
    g.append(tube('ClubCore', coll, [(hx, hy, hz - .7), (hx, hy, hz + 1.15)], .032, M['steel']))
    for k, z in enumerate((-.6, .05, .9)): g.append(torus('ClubBand%d' % k, coll, .06, .016, M['gold'], loc=(hx, hy, hz + z), seg=8, rseg=4))
    head = faceted('ClubHead', coll, [(0, 0), (.13, .04), (.19, .2), (.17, .42), (.1, .54), (0, .58)], M['plate'], 6, .85, (hx, hy, hz + 1.1)); g.append(head)
    for k in range(6):
        a = TAU * k / 6
        g.append(crystal('ClubThorn%d' % k, coll, (hx + math.cos(a) * .17, hy + math.sin(a) * .14, hz + 1.38), (math.cos(a), math.sin(a), .35), .16, .03, M['bark'], 4, random.Random(140 + k)))
    gem = crystal('ClubCrystal', coll, (hx, hy - .14, hz + 1.38), (0, -1, 0), .12, .06, M['violet'], 4, random.Random(150)); g.append(gem)
    g += twisted_root('ClubRoots', coll, [(hx - .12, hy, hz + 1.12), (hx, hy - .16, hz + 1.4), (hx + .12, hy, hz + 1.66)], .025, .008, M['bark'], 3, 1.0, 160)
    g.append(tube('ClubVein', coll, [(hx, hy - .19, hz + 1.2), (hx + .04, hy - .19, hz + 1.38), (hx, hy - .19, hz + 1.56)], .006, M['vein']))
    aura = torus('ClubAura', coll, .2, .01, M['green'], loc=(hx, hy - .14, hz + 1.38), rot=(math.pi / 2, 0, 0), seg=24, rseg=4); g.append(aura); J['aura'] = aura
    for o in g: attach(o, 'handR')
    J['gem'] = gem; J['chest'] = bpy.data.objects['ChestCrystal']
    bpy.context.view_layer.update()
    return coll, J


POSE_KEYS = ['hips', 'torso', 'head', 'shoulderR', 'elbowR', 'handR', 'shoulderL', 'elbowL', 'handL', 'thighR', 'kneeR', 'thighL', 'kneeL', 'cape']


def pose(J, mode, f):
    p = f / 4.0; s, c = math.sin(TAU * p), math.cos(TAU * p)
    R = {k: [0.0, 0.0, 0.0] for k in POSE_KEYS}; hz = 0.0; sway = billow = 0.0; glow = 1.0; tilt = 0.0
    R['shoulderR'][1] = .06; R['shoulderL'][1] = -.1; R['shoulderR'][0] = -.12; R['elbowR'][0] = -.2   # club carried upright
    if mode == 'Idle':   # slow, patient breathing; the cape stirs
        hz = .012 * (1 - c) * .5; R['torso'][0] = .015 * s; R['head'][0] = -.02 * s; sway = .2 * s; billow = .12 + .06 * c
    elif mode == 'Move':   # heavy, deliberate stride
        R['thighR'][0] = -.36 * c; R['thighL'][0] = .36 * c
        R['kneeR'][0] = .1 + .45 * max(0.0, s); R['kneeL'][0] = .1 + .45 * max(0.0, -s)
        hz = -.035 + .025 * abs(s); R['torso'][0] = .1; R['torso'][2] = .05 * c; R['shoulderL'][0] = -.3 * c; R['elbowL'][0] = -.3
        R['shoulderR'][0] = -.12 + .08 * c; sway = .25 * c; billow = .55 + .12 * s
    elif mode == 'Attack':   # a wide horizontal sweep of the greatclub
        a = [-1.2, -1.5, -1.3, -.6][f]; yaw = [.9, .2, -.7, -.9][f]
        R['shoulderR'][0] = a; R['shoulderR'][2] = yaw; R['elbowR'][0] = -.25; R['torso'][2] = [.35, .05, -.35, -.3][f]
        R['shoulderL'][0] = -.5; R['shoulderL'][1] = -.5; R['thighR'][0] = -.2; R['thighL'][0] = .25; R['kneeL'][0] = .2
        hz = -.04; billow = [.3, .6, .9, .7][f]; sway = [-.4, 0, .4, .3][f]; glow = 1.4
    elif mode == 'Slam':     # overhead, down, impact into the ground, hold: the Root Binding eruption
        a = [-2.9, -1.6, -.9, -.95][f]; h = [.3, .6, 1.1, 1.1][f]
        R['shoulderR'][0] = a; R['handR'][0] = h; R['torso'][0] = [-.12, .2, .42, .4][f]; R['head'][0] = [-.15, .05, .1, .08][f]
        R['shoulderL'][0] = [-2.6, -1.5, -.95, -.95][f]; R['shoulderL'][2] = [-.4, -.3, -.2, -.2][f]; R['elbowL'][0] = -.2
        R['thighR'][0] = [-.1, -.4, -.55, -.55][f]; R['kneeR'][0] = [.1, .4, .6, .6][f]; R['thighL'][0] = [.1, .35, .45, .45][f]; R['kneeL'][0] = [.1, .5, .7, .7][f]
        hz = [0, -.08, -.14, -.13][f]; billow = [.4, 1.0, 1.2, .9][f]; glow = [2.0, 2.4, 3.0, 2.6][f]
    elif mode == 'Prep':     # raises the club, crystal and chest flare, energy gathers
        a = [-.8, -1.6, -2.3, -2.8][f]
        R['shoulderR'][0] = a; R['handR'][0] = -a * .3; R['torso'][0] = -.05 - .04 * f; R['head'][0] = -.12 - .04 * f
        R['shoulderL'][0] = -.8 - .25 * f; R['shoulderL'][1] = -.7; R['elbowL'][0] = -.25
        R['thighR'][0] = -.12; R['thighL'][0] = .14; R['kneeL'][0] = .2; hz = -.03 * f / 3; billow = .3 + .2 * f; sway = -.15
        glow = [1.3, 1.7, 2.1, 2.6][f]
    elif mode == 'Cast':     # the club planted in the ground, the free hand raised: commanding the roots
        R['shoulderR'][0] = -.75; R['handR'][0] = 1.0; R['torso'][0] = .22 + .02 * s; R['head'][0] = -.05
        R['shoulderL'][0] = -2.5 - .1 * s; R['shoulderL'][2] = -.4; R['elbowL'][0] = -.3; R['handL'][0] = -.3
        R['thighR'][0] = -.45; R['kneeR'][0] = .55; R['thighL'][0] = .4; R['kneeL'][0] = .6; hz = -.12; billow = .9 + .2 * s; sway = .2 * c
        glow = 2.4 + .4 * s
    elif mode == 'Recover':
        t = (f + 1) / 4.0; R['shoulderR'][0] = -.75 * (1 - t) - .12 * t; R['handR'][0] = 1.0 * (1 - t); R['torso'][0] = .22 * (1 - t)
        R['shoulderL'][0] = -2.0 * (1 - t); R['thighR'][0] = -.4 * (1 - t); R['thighL'][0] = .35 * (1 - t); R['kneeR'][0] = .5 * (1 - t); R['kneeL'][0] = .5 * (1 - t)
        hz = -.1 * (1 - t); billow = .7 * (1 - t) + .15; glow = 2.0 * (1 - t) + t
    elif mode == 'Hit':
        k = [1.0, .7, .35, .1][f]
        R['torso'][0] = -.22 * k; R['head'][0] = -.22 * k; R['shoulderR'][0] = -.12 + .2 * k; R['shoulderL'][0] = .25 * k; R['shoulderL'][1] = -.1 - .3 * k
        R['thighR'][0] = .1 * k; hz = -.015 * k; billow = .4 * k; sway = .25 * k
    elif mode == 'Death':    # falls to one knee, the club drops, he topples, the light drains
        hz = [-.05, -.38, -.6, -.82][f]
        R['torso'][0] = [-.2, .35, .7, 1.0][f]; R['head'][0] = [-.3, .3, .45, .3][f]; R['cape'][0] = [0, -.3, -.7, -1.0][f]
        R['thighR'][0] = [.1, -1.2, -1.35, -1.5][f]; R['kneeR'][0] = [0, 1.45, 1.8, 2.0][f]
        R['thighL'][0] = [-.05, .25, .1, -.3][f]; R['kneeL'][0] = [0, 1.55, 1.9, 2.1][f]
        R['shoulderR'][0] = [.3, -.2, .2, .5][f]; R['handR'][0] = [0, .6, 1.3, 1.5][f]; R['handR'][1] = [0, .3, .8, 1.2][f]
        R['shoulderL'][0] = [.3, -.4, -.2, .3][f]; R['shoulderL'][1] = [-.2, -.5, -.6, -.4][f]
        billow = [.5, .3, .1, 0][f]; sway = [.2, .3, .4, .4][f]; glow = [1.0, .6, .25, .05][f]; tilt = [0, 0, .08, .18][f]
    for k in POSE_KEYS: J[k].rotation_euler = R[k]
    J['hips'].location = (0, 0, W['hips'].z + hz)
    J['root'].rotation_euler[0] = tilt
    kb = J['capeobj'].data.shape_keys.key_blocks; kb['Sway'].value = max(-1, min(1, sway)); kb['Billow'].value = max(0, min(1.3, billow))
    for key in ('gem', 'chest'): J[key].scale = (max(.05, .7 + .3 * glow),) * 3
    J['aura'].scale = (max(.001, glow * .7),) * 3; J['aura'].hide_render = glow < 2.2


def render_roots(sc, cam):
    """Modular Root Binding sprites, rendered apart from the character at the enemy camera: an erupting root segment and roots
    coiling around a tower base, four growth frames each. The runtime places, scales and flips them per target."""
    for o in bpy.data.objects:
        if o.type not in ('CAMERA', 'LIGHT'): o.hide_render = True
    coll = bpy.data.collections.new('KingRoots'); sc.collection.children.link(coll); M = materials()
    cam.data.ortho_scale = 2.4; cam.data.shift_x = 0; cam.data.shift_y = .12; e = math.radians(35)
    cam.location = (0, -30 * math.cos(e), 30 * math.sin(e)); cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 256
    def clear():
        for o in list(coll.objects): bpy.data.objects.remove(o, do_unlink=True)
    for f in range(4):   # erupting root: a thick braided spike with side tendrils, thorns and a violet vein, plus ground cracks
        clear(); g = (f + 1) / 4.0; rng = random.Random(5)
        twisted_root('Spike', coll, [(0, 0, -.1), (.07, 0, .6 * g), (-.06, .02, 1.2 * g), (.14, -.03, 1.75 * g)], .17, .012, M['bark'], 4, 1.1, 1, .7)
        tube('SpikeVein', coll, [(0, -.16, .0), (.05, -.15, .5 * g), (0, -.12, 1.0 * g)], .02, M['vein'])
        for k in range(5):
            a = TAU * k / 5 + .3; z = (.2 + .15 * k) * g
            strand('Tendril%d' % k, coll, [(0, 0, z), (math.cos(a) * .25 * g, math.sin(a) * .2 * g, z + .1 * g), (math.cos(a) * .4 * g, math.sin(a) * .3 * g, z + .05)], .03, .004, M['bark'])
        for k in range(4):
            crystal('SpikeThorn%d' % k, coll, (.05 * (k % 2 * 2 - 1), -.05, (.25 + .22 * k) * g), (k % 2 * 2 - 1, -.4, .5), .12 * g, .02, M['bark'], 4, random.Random(k))
        for k in range(7):
            a = TAU * k / 7 + rng.uniform(-.2, .2); L = (.35 + .25 * rng.random()) * min(1, g * 1.6)
            block('Crack%d' % k, coll, (L, .03, .01), M['under'], (math.cos(a) * L / 2, math.sin(a) * L / 2, .005), (0, 0, a), bevel=.004)
        for k in range(6):
            a = TAU * k / 6 + .5; r = .18 + .05 * (k % 2)
            sphere('Debris%d' % k, coll, .035, M['stone'], (math.cos(a) * r, math.sin(a) * r, .02 + .25 * g * (1 - g) * 2), seg=6, ring=4)
        sc.render.filepath = str(OUT / f'RootSpike_{f}.png'); bpy.ops.render.render(write_still=True)
    for f in range(4):   # wrap: roots climbing and coiling around a tower base (an empty ring the tower sprite stands in)
        clear(); g = (f + 1) / 4.0
        for k in range(5):
            a0 = TAU * k / 5; pts = []
            for i in range(10):
                t = i / 9 * g; a = a0 + t * 3.2; r = .62 - .12 * t
                pts.append((math.cos(a) * r, math.sin(a) * r * .9, .05 + t * .75))
            strand('Coil%d' % k, coll, pts, .07, .02, M['bark'])
            tube('CoilVein%d' % k, coll, [(x * 1.06, y * 1.06, z) for x, y, z in pts[:max(2, int(8 * g))]], .008, M['vein'])
            crystal('CoilThorn%d' % k, coll, pts[len(pts) // 2], (math.cos(a0 + 1.6), math.sin(a0 + 1.6), .4), .14 * g, .022, M['bark'], 4, random.Random(k))
        for k in range(8):
            a = TAU * k / 8
            strand('Anchor%d' % k, coll, [(math.cos(a) * .58, math.sin(a) * .52, .02), (math.cos(a) * .8, math.sin(a) * .72, -.02), (math.cos(a) * .95, math.sin(a) * .85, -.05)], .05, .01, M['bark'])
        sc.render.filepath = str(OUT / f'RootWrap_{f}.png'); bpy.ops.render.render(write_still=True)
    clear(); bpy.data.collections.remove(coll)
    for o in bpy.data.objects: o.hide_render = False


def forest_lights():
    """Swap Jack's ember bounce for Aethergrove light: dim green bounce from below, violet rim."""
    for o in bpy.data.objects:
        if o.type != 'LIGHT': continue
        if o.name.endswith('Bounce'): o.data.color = (.35, .75, .3); o.data.energy = .8
        elif o.name.endswith('Fill'): o.data.energy = 1.4
        elif o.name.endswith('Rim'): o.data.color = (.62, .4, 1.0); o.data.energy = 3.6
        elif o.name.endswith('Key'): o.data.color = (1.0, .94, .85); o.data.energy = 5.0


def main():
    coll, J = build(); cam = rig_scene(coll); forest_lights(); OUT.mkdir(parents=True, exist_ok=True); sc = bpy.context.scene
    cam.data.ortho_scale = 4.4   # he towers over Jack and Queen (crown included)
    only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
    for d, yaw in DIRS.items():
        if only and d not in only: continue
        for m in MODES:
            for f in range(4):
                pose(J, m, f); J['root'].rotation_euler[2] = yaw
                sc.render.filepath = str(OUT / f'{d}_{m}_{f}.png'); bpy.ops.render.render(write_still=True)
    pose(J, 'Prep', 1); J['root'].rotation_euler = (0, 0, -.35)
    cam.data.ortho_scale = 1.9; cam.data.shift_x = 0; cam.data.shift_y = 0; e = math.radians(16)
    cam.location = (0, -30 * math.cos(e), 30 * math.sin(e) + 1.86); cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 384; sc.render.filepath = str(OUT / 'portrait.png'); bpy.ops.render.render(write_still=True)
    pose(J, 'Idle', 0); J['root'].rotation_euler = (0, 0, 0)
    if '--save' in argv:
        path = BLENDER_ROOT / 'Characters' / 'C03_BOSS_KING_001.blend'; path.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    render_roots(sc, cam)
    print('KING RENDER DONE', OUT)


main()
