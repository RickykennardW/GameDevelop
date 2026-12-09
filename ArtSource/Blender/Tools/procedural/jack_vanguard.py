"""Procedural source for JACK, THE VANGUARD (Chapter 1 boss, Emberfall), user request 2026-12-10.

    blender -b --factory-startup --python jack_vanguard.py -- --out <dir> [--quick] [--save]

Builds an armoured commander from the shared Emberfall helpers (astral_refinery.py): obsidian plate armour with
angular faceted lathes, crimson-bronze trim, a broken crown of obsidian shards on an angular helm with a crimson
visor slit, layered spiked pauldrons, a torn crimson cape (shape keys for sway and billow), a glowing diamond card
mark on the cuirass, and a ceremonial glaive with a crimson edge and a summoning core at the blade root.
A small rig of empties (hips, torso, head, shoulders, elbows, hands, thighs, knees, cape) is posed per frame.

Renders (transparent PNG, Cycles, Chapter 1 key / violet rim / ember bounce lights, orthographic camera 35 degrees
above the ground, the same front-on three-quarter view as the existing enemy sprites):
    <out>/<Dir>_<Mode>_<frame>.png   Dir = Down Up Left Right, Mode = Idle Move Prep Summon Recover Hit Death, 4 frames
    <out>/portrait.png               upper-body portrait (Monster Index, boss bar)
Cell 320x320, 89 px/m, ground pivot at (0.5, 0.74). --save also writes the editable source
ArtSource/Blender/Characters/C01_BOSS_JACK_001.blend (no .blend1). tools/build-jack.py composes the atlases.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
_src = (HERE / 'astral_refinery.py').read_text(encoding='utf-8')
_ns = {'__file__': str(HERE / 'astral_refinery.py'), '__name__': 'astral_refinery_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'astral_refinery.py'), 'exec'), _ns)   # helpers only
NB, lathe, torus, tube, star, crystal, sphere, block, obj, place = (_ns[k] for k in ('NB', 'lathe', 'torus', 'tube', 'star', 'crystal', 'sphere', 'block', 'obj', 'place'))
mat_metal, mat_cloth = _ns['mat_metal'], _ns['mat_cloth']
TAU = math.tau
BLENDER_ROOT = Path(__file__).resolve().parents[2]
DIRS = {'Down': 0.0, 'Right': math.pi / 2, 'Up': math.pi, 'Left': -math.pi / 2}
MODES = ['Idle', 'Move', 'Prep', 'Summon', 'Recover', 'Hit', 'Death']
CELL, ORTHO, PIVOT, ELEV = 320, 3.6, (0.5, 0.74), 35.0
W = {}   # rest-pose joint positions (world)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(argv[argv.index('--out') + 1]) if '--out' in argv else BLENDER_ROOT / 'Renders' / 'Jack'
QUICK = '--quick' in argv


def materials():
    nb = NB('Jack_ObsidianPlate')
    n = nb.noise(18, 4).outputs['Fac']
    col = nb.mixc(nb.mrange(n, .35, .7), (.012, .01, .016), (.05, .036, .05))
    obsidian = nb.bsdf(col, nb.mrange(n, .3, .7, .16, .34), .35, nb.bump(n, .08, .004), coat=1.0)
    return dict(
        obsidian=obsidian,
        plate=mat_metal('Jack_DarkSteel', (.07, .06, .08), .3, 1.0, .25),
        trim=mat_metal('Jack_CrimsonBronze', (.5, .17, .11), .34, 1.0, .3),
        gold=mat_metal('Jack_TarnishedGold', (.72, .48, .22), .3),
        under=NB('Jack_Undersuit').bsdf((.018, .012, .022), .75),
        cape=cape_cloth(),
        seam=NB('Jack_Seam').bsdf((.9, .2, .2), .4, 0.0, None, (1.0, .14, .16), 4.0),
        energy=NB('Jack_Crimson').bsdf((1.0, .2, .24), .4, 0.0, None, (1.0, .1, .18), 10.0),
        violet=NB('Jack_Violet').bsdf((.62, .3, 1.0), .4, 0.0, None, (.6, .22, 1.0), 8.0),
        visor=NB('Jack_Visor').bsdf((1.0, .3, .3), .3, 0.0, None, (1.0, .16, .22), 22.0),
    )


def cape_cloth():
    nb = NB('Jack_Cape'); n = nb.noise(60, 3).outputs['Fac']
    col = nb.mixc(nb.math('MULTIPLY', nb.mrange(n, .3, .7), .3), (.15, .008, .016), (.08, .004, .01))
    return nb.bsdf(col, .8, 0.0, nb.bump(n, .15, .003), sheen=.15)


def faceted(name, coll, prof, mat, seg=8, sy=1.0, loc=(0, 0, 0), a0=math.pi / 8):
    o = lathe(name, coll, prof, mat, seg=seg, a0=a0, smooth=False)
    o.scale = (1.0, sy, 1.0); o.location = loc; return o


def blade_shape(name, coll, pts, depth, mat):
    """Flat angular plate in the local XZ plane (a glaive blade), extruded along Y."""
    bm = bmesh.new()
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]
    back = [bm.verts.new((x, depth / 2, z)) for x, z in pts]
    bm.faces.new(front); bm.faces.new(list(reversed(back)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, coll, bm, mat, False, [('BEVEL', dict(width=.006, segments=1, limit_method='ANGLE'))])


def cape_mesh(name, coll, mat, seed=3):
    """Torn cape hanging from the shoulders; shape keys Sway (side) and Billow (back and up)."""
    rng = random.Random(seed); cols, rows, W, L = 14, 12, .92, 1.42
    tear = [L * (.72 + .28 * rng.random()) if k % 3 else L * (.55 + .2 * rng.random()) for k in range(cols + 1)]

    def P(i, j, sway=0.0, billow=0.0):
        u = i / cols - .5; v = j / rows; length = tear[i] * v
        x = u * W * (1 + .35 * v) + sway * .28 * v * v
        y = .2 + .06 * math.cos(u * math.pi) * -1 + .1 * v + billow * .55 * v * v + .05 * math.sin(v * 7 + u * 4) * v
        z = 1.62 - length + billow * .28 * v * v
        return (x, y, z)
    bm = bmesh.new(); vs = [[bm.verts.new(P(i, j)) for j in range(rows + 1)] for i in range(cols + 1)]
    for i in range(cols):
        for j in range(rows): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    o = obj(name, coll, bm, mat, True, [('SOLIDIFY', dict(thickness=.018))])
    o.shape_key_add(name='Basis')
    for key, kw in (('Sway', dict(sway=1.0)), ('Billow', dict(billow=1.0))):
        sk = o.shape_key_add(name=key); k = 0
        for i in range(cols + 1):
            for j in range(rows + 1): sk.data[k].co = P(i, j, **kw); k += 1
    return o


def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    coll = bpy.data.collections.new('C01_BOSS_JACK_001'); bpy.context.scene.collection.children.link(coll)
    M = materials(); J = {}

    def joint(name, loc, parent=None):
        e = bpy.data.objects.new('J_' + name, None); coll.objects.link(e); e.empty_display_size = .08
        e.location = loc
        if parent is not None:
            e.parent = J[parent]; e.location = Vector(loc) - W[parent]
        W[name] = Vector(loc); J[name] = e; return e

    def attach(o, j):
        w = W[j]; o.location = Vector(o.location) - w if o.parent is None else o.location
        o.parent = J[j]; return o
    joint('root', (0, 0, 0)); joint('hips', (0, 0, 1.0), 'root'); joint('torso', (0, 0, 1.08), 'hips'); joint('head', (0, 0, 1.7), 'torso')
    joint('cape', (0, .2, 1.62), 'torso')
    for s, side in ((-1, 'R'), (1, 'L')):
        joint('shoulder' + side, (.46 * s, 0, 1.56), 'torso'); joint('elbow' + side, (.5 * s, -.02, 1.24), 'shoulder' + side)
        joint('hand' + side, (.52 * s, -.08, .98), 'elbow' + side)
        joint('thigh' + side, (.17 * s, 0, .98), 'hips'); joint('knee' + side, (.17 * s, -.02, .52), 'thigh' + side)
    # legs
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .17 * s
        attach(block('Thigh' + side, coll, (.19, .2, .42), M['under'], (x, 0, .76)), 'thigh' + side)
        attach(block('ThighPlate' + side, coll, (.22, .1, .34), M['plate'], (x, -.08, .78)), 'thigh' + side)
        attach(sphere('KneeCop' + side, coll, .085, M['trim'], (x, -.1, .52), seg=8, ring=6), 'knee' + side)
        attach(crystal('KneeSpike' + side, coll, (x, -.16, .53), (0, -1, .5), .13, .035, M['obsidian'], 4, random.Random(2)), 'knee' + side)
        attach(faceted('Greave' + side, coll, [(0, .06), (.09, .07), (.105, .16), (.11, .32), (.085, .48), (0, .5)], M['obsidian'], 7, .9, (x, 0, 0)), 'knee' + side)
        for k, dz in enumerate((.18, .3)): attach(tube('GreaveSeam%s%d' % (side, k), coll, [(x - .06, -.1, dz), (x, -.115, dz + .05), (x + .06, -.1, dz)], .007, M['seam']), 'knee' + side)
        attach(block('Sabaton' + side, coll, (.16, .3, .09), M['plate'], (x, -.07, .045)), 'knee' + side)
        attach(crystal('Toe' + side, coll, (x, -.21, .05), (0, -1, -.1), .12, .05, M['plate'], 4, random.Random(3)), 'knee' + side)
    # hips: faulds and tassets (angular flared skirt) + crimson tabard
    attach(faceted('Faulds', coll, [(.3, 1.1), (.33, 1.0), (.38, .86), (.43, .7), (.38, .68)], M['obsidian'], 8, .78), 'hips')
    attach(torus('Belt', coll, .31, .03, M['trim'], loc=(0, 0, 1.07), seg=8, rseg=6, flat=1.0), 'hips').scale = (1, .78, 1)
    tab = blade_shape('Tabard', coll, [(-.13, 1.04), (.13, 1.04), (.11, .62), (0, .5), (-.11, .62)], .02, M['cape']); tab.location = (0, -.33, 0); attach(tab, 'hips')
    # torso
    attach(faceted('Cuirass', coll, [(0, 1.0), (.27, 1.02), (.31, 1.15), (.41, 1.36), (.43, 1.5), (.35, 1.62), (.17, 1.69), (0, 1.7)], M['obsidian'], 8, .72), 'torso')
    attach(faceted('Plackart', coll, [(0, 1.04), (.24, 1.06), (.28, 1.2), (.2, 1.3), (0, 1.32)], M['plate'], 8, .8, (0, -.03, 0)), 'torso')
    attach(star('CardMark', coll, .1, .045, M['energy'], 4, .02, (0, -.318, 1.42), (math.pi / 2, 0, 0)), 'torso')
    attach(torus('CardRing', coll, .13, .012, M['trim'], loc=(0, -.31, 1.42), rot=(math.pi / 2, 0, 0), seg=8, rseg=6), 'torso')
    for k, (x, z) in enumerate(((-.21, 1.27), (.21, 1.27), (0, 1.58))):
        attach(sphere('Rivet%d' % k, coll, .025, M['violet'], (x, -.27 if z < 1.5 else -.22, z), seg=6, ring=4), 'torso')
    attach(faceted('Gorget', coll, [(.18, 1.62), (.22, 1.66), (.2, 1.74), (.12, 1.76)], M['plate'], 8, .9), 'torso')
    for k in range(5):
        a = math.pi * (.15 + .7 * k / 4)
        attach(crystal('Collar%d' % k, coll, (math.cos(a) * .18, .03 + math.sin(a) * .14, 1.68), (math.cos(a) * .4, math.sin(a) * .6, 1), .16, .028, M['obsidian'], 4, random.Random(10 + k)), 'torso')
    # pauldrons and arms
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .47 * s; sh = 'shoulder' + side
        p = sphere('Pauldron' + side, coll, .2, M['obsidian'], (x, 0, 1.6), seg=8, ring=6, squash=.75); attach(p, sh)
        attach(torus('PauldronLame' + side, coll, .2, .028, M['trim'], loc=(x, 0, 1.52), seg=8, rseg=5), sh)
        attach(torus('PauldronSeam' + side, coll, .205, .009, M['seam'], loc=(x, 0, 1.555), seg=8, rseg=4), sh)
        attach(torus('PauldronLame2' + side, coll, .19, .022, M['plate'], loc=(x + .02 * s, 0, 1.45), seg=8, rseg=5), sh)
        for k, (dx, dz, ax) in enumerate(((.02, .12, (.35 * s, .1, 1)), (.12, .06, (.9 * s, 0, .55)), (-.06, .1, (.1 * s, .5, 1)))):
            attach(crystal('PauldronSpike%s%d' % (side, k), coll, (x + dx * s, .0, 1.6 + dz), ax, .3 - .06 * k, .045, M['obsidian'], 4, random.Random(20 + k)), sh)
        attach(tube('UpperArm' + side, coll, [(x + .03 * s, 0, 1.5), (.5 * s, -.02, 1.24)], .07, M['under']), sh)
        attach(faceted('Vambrace' + side, coll, [(0, .0), (.075, .01), (.085, .12), (.07, .24), (0, .25)], M['obsidian'], 6, 1.0, (.51 * s, -.05, .99)), 'elbow' + side)
        attach(sphere('Couter' + side, coll, .07, M['trim'], (.5 * s, 0, 1.24), seg=6, ring=4), 'elbow' + side)
        attach(block('Gauntlet' + side, coll, (.11, .12, .13), M['plate'], (.52 * s, -.08, .95)), 'hand' + side)
    # head: angular helm, visor slit, broken crown
    attach(faceted('Helm', coll, [(0, 1.68), (.12, 1.69), (.155, 1.78), (.15, 1.9), (.1, 1.99), (0, 2.01)], M['obsidian'], 7, .95), 'head')
    fg = blade_shape('FaceGuard', coll, [(-.12, 1.88), (.12, 1.88), (.09, 1.74), (0, 1.69), (-.09, 1.74)], .03, M['plate']); fg.location = (0, -.13, 0); attach(fg, 'head')
    for s in (-1, 1): attach(block('Visor%d' % s, coll, (.085, .016, .014), M['visor'], (.05 * s, -.152, 1.835), (0, -.32 * s, 0), bevel=.003), 'head')
    attach(crystal('BrowCrest', coll, (0, -.14, 1.9), (0, -.55, 1), .2, .04, M['obsidian'], 4, random.Random(60)), 'head')
    for s in (-1, 1): attach(crystal('Cheek%d' % s, coll, (.12 * s, -.1, 1.78), (.6 * s, -.4, -.5), .14, .035, M['plate'], 4, random.Random(61)), 'head')
    attach(torus('Crown', coll, .13, .018, M['gold'], loc=(0, 0, 1.97), seg=7, rseg=5), 'head')
    for k in range(7):
        a = TAU * k / 7 + .2; broken = k in (2, 5)
        attach(crystal('CrownShard%d' % k, coll, (math.cos(a) * .13, math.sin(a) * .12, 1.98), (math.cos(a) * .25, math.sin(a) * .25, 1), (.07 if broken else .2 + .07 * (k == 0)), .03, M['obsidian'], 4, random.Random(40 + k)), 'head')
    attach(sphere('CrownJewel', coll, .028, M['energy'], (0, -.13, 1.98), seg=6, ring=4), 'head')
    # cape
    c = cape_mesh('Cape', coll, M['cape']); attach(c, 'cape'); J['capeobj'] = c
    # glaive (right hand): shaft, gold bands, crescent blade, crimson edge, summoning core
    g = []
    hx, hy, hz = -.52, -.13, .95
    g.append(tube('GlaiveShaft', coll, [(hx, hy, hz - .85), (hx, hy, hz + 1.45)], .025, M['trim']))
    for k, z in enumerate((-.8, -.1, .12, 1.3)): g.append(torus('GlaiveBand%d' % k, coll, .03, .01, M['gold'], loc=(hx, hy, hz + z), seg=8, rseg=4))
    g.append(crystal('GlaivePommel', coll, (hx, hy, hz - .85), (0, 0, -1), .12, .035, M['obsidian'], 4, random.Random(7)))
    blade = blade_shape('GlaiveBlade', coll, [(0, 1.38), (.1, 1.47), (.22, 1.7), (.17, 1.97), (.03, 2.24), (-.04, 1.95), (-.06, 1.62), (-.16, 1.55), (-.28, 1.68), (-.12, 1.43)], .022, M['obsidian'])
    blade.location = (hx, hy, hz - .95); g.append(blade)
    g.append(tube('GlaiveEdge', coll, [(hx + .1, hy - .014, hz + .52), (hx + .22, hy - .014, hz + .75), (hx + .17, hy - .014, hz + 1.02), (hx + .03, hy - .014, hz + 1.29)], .008, M['energy']))
    core = sphere('SummonCore', coll, .055, M['energy'], (hx, hy - .03, hz + .52), seg=10, ring=6); g.append(core); J['core'] = core
    halo = torus('SummonHalo', coll, .1, .008, M['violet'], loc=(hx, hy - .03, hz + .52), rot=(math.pi / 2, 0, 0), seg=16, rseg=4); g.append(halo); J['halo'] = halo
    for o in g: attach(o, 'handR')
    bpy.context.view_layer.update()
    return coll, J


POSE_KEYS = ['hips', 'torso', 'head', 'shoulderR', 'elbowR', 'handR', 'shoulderL', 'elbowL', 'handL', 'thighR', 'kneeR', 'thighL', 'kneeL', 'cape']


def pose(J, mode, f):
    p = f / 4.0; s, c = math.sin(TAU * p), math.cos(TAU * p)
    R = {k: [0.0, 0.0, 0.0] for k in POSE_KEYS}; hz = 0.0; sway = billow = 0.0; core = 0.0; root_tilt = 0.0
    R['shoulderR'][1] = .08; R['shoulderL'][1] = -.08
    if mode == 'Idle':
        hz = .015 * (1 - c) * .5; R['torso'][0] = .02 * s; R['head'][0] = -.03 * s; sway = .25 * s; billow = .15 + .08 * c; core = .15
    elif mode == 'Move':
        R['thighR'][0] = -.42 * c; R['thighL'][0] = .42 * c
        R['kneeR'][0] = .1 + .55 * max(0.0, s); R['kneeL'][0] = .1 + .55 * max(0.0, -s)
        hz = -.03 + .03 * abs(s); R['torso'][0] = .12; R['torso'][2] = .06 * c; R['shoulderL'][0] = -.35 * c; R['elbowL'][0] = -.3
        R['shoulderR'][0] = .12 * c - .15; sway = .3 * c; billow = .75 + .15 * s; core = .15
    elif mode == 'Prep':
        a = [-.7, -1.5, -2.3, -2.75][f]
        R['shoulderR'][0] = a; R['handR'][0] = -a * .92; R['torso'][0] = -.05 - .04 * f; R['head'][0] = -.1 - .04 * f
        R['shoulderL'][0] = -.6 - .15 * f; R['shoulderL'][1] = -.5; R['elbowL'][0] = -.4
        R['thighR'][0] = -.12; R['thighL'][0] = .14; R['kneeL'][0] = .2; hz = -.03 * f / 3; billow = .3 + .2 * f; sway = -.15
        core = [.5, .9, 1.4, 1.9][f]
    elif mode == 'Summon':
        a = [-2.6, -1.8, -1.3, -1.25][f]; h = [2.4, 1.2, .2, -.1][f]
        R['shoulderR'][0] = a; R['handR'][0] = h; R['torso'][0] = [.0, .18, .26, .24][f]; R['head'][0] = .05
        R['shoulderL'][0] = [-1.0, -1.3, -1.45, -1.4][f]; R['shoulderL'][1] = -.35; R['elbowL'][0] = -.15
        R['thighR'][0] = -.35; R['kneeR'][0] = .25; R['thighL'][0] = .3; R['kneeL'][0] = .35; hz = -.07; billow = [.9, 1.2, 1.0, .8][f]
        core = [2.2, 1.8, 1.2, .8][f]
    elif mode == 'Recover':
        t = (f + 1) / 4.0; R['shoulderR'][0] = -1.0 * (1 - t); R['handR'][0] = 0.0; R['torso'][0] = .2 * (1 - t); R['shoulderL'][0] = -.8 * (1 - t)
        R['thighR'][0] = -.2 * (1 - t); R['thighL'][0] = .2 * (1 - t); hz = -.05 * (1 - t); billow = .6 * (1 - t) + .15; core = .5 * (1 - t) + .15
    elif mode == 'Hit':
        k = [1.0, .7, .35, .1][f]
        R['torso'][0] = -.3 * k; R['head'][0] = -.25 * k; R['shoulderR'][0] = .25 * k; R['shoulderL'][0] = .3 * k; R['shoulderL'][1] = -.35 * k
        R['thighR'][0] = .15 * k; R['thighL'][0] = -.1 * k; hz = -.02 * k; billow = .5 * k; sway = .3 * k; core = .1
    elif mode == 'Death':
        hz = [-.05, -.4, -.62, -.84][f]
        R['torso'][0] = [-.25, .35, .75, 1.05][f]; R['head'][0] = [-.3, .3, .45, .3][f]; R['cape'][0] = [0, -.35, -.75, -1.05][f]
        R['thighR'][0] = [.1, -1.2, -1.35, -1.5][f]; R['kneeR'][0] = [0, 1.45, 1.8, 2.0][f]
        R['thighL'][0] = [-.05, .25, .1, -.3][f]; R['kneeL'][0] = [0, 1.55, 1.9, 2.1][f]
        R['shoulderR'][0] = [.3, -.2, .2, .5][f]; R['handR'][0] = [0, .6, 1.3, 1.5][f]; R['handR'][1] = [0, .3, .8, 1.2][f]
        R['shoulderL'][0] = [.3, -.4, -.2, .3][f]; R['shoulderL'][1] = [-.2, -.5, -.6, -.4][f]
        billow = [.6, .4, .1, 0][f]; sway = [.2, .3, .4, .4][f]; core = [.6, .3, .05, 0][f]; root_tilt = [0, 0, .08, .18][f]
    for k in POSE_KEYS: J[k].rotation_euler = R[k]
    J['hips'].location = (0, 0, W['hips'].z + hz)
    J['root'].rotation_euler[0] = root_tilt
    kb = J['capeobj'].data.shape_keys.key_blocks; kb['Sway'].value = max(-1, min(1, sway)); kb['Billow'].value = max(0, min(1.2, billow))
    J['core'].scale = (max(.001, core),) * 3; J['halo'].scale = (max(.001, core * .9),) * 3
    J['halo'].hide_render = core < .4


def rig_scene(coll):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24 if QUICK else 64
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.filter_width = 1.2; sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = CELL; sc.render.resolution_percentage = 100
    st = sc.render.image_settings; st.file_format = 'PNG'; st.color_mode = 'RGBA'; st.color_depth = '8'; st.compression = 15
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.render.use_compositing = False; sc.render.use_sequencer = False
    rig = bpy.data.collections.new('JackRenderRig'); sc.collection.children.link(rig)
    cd = bpy.data.cameras.new('JackCam'); cd.type = 'ORTHO'; cd.ortho_scale = ORTHO; cd.clip_start = .1; cd.clip_end = 90
    cd.shift_x = .5 - PIVOT[0]; cd.shift_y = PIVOT[1] - .5
    cam = bpy.data.objects.new('JackCam', cd); rig.objects.link(cam); e = math.radians(ELEV)
    cam.location = (0, -30 * math.cos(e), 30 * math.sin(e)); cam.rotation_euler = (math.pi / 2 - e, 0, 0); sc.camera = cam
    for name, col, strength, ang, d, shadow in (('Key', (1.0, .9, .82), 4.0, 4, (.4, -.36, -.84), True), ('Rim', (.6, .38, 1.0), 3.2, 8, (-.4, .7, -.45), False),
                                                ('Bounce', (1.0, .36, .12), .5, 30, (0, .2, .98), False), ('Fill', (.75, .7, .9), .9, 20, (-.3, -.8, -.4), False)):
        L = bpy.data.lights.new('Jack' + name, 'SUN'); L.color = col; L.energy = strength; L.angle = math.radians(ang)
        try: L.use_shadow = shadow
        except Exception: pass
        o = bpy.data.objects.new('Jack' + name, L); rig.objects.link(o); o.rotation_euler = Vector(d).normalized().to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('JackWorld'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.055, .03, .09, 1); bg.inputs['Strength'].default_value = .7; sc.world = w
    return cam


def main():
    coll, J = build(); cam = rig_scene(coll); OUT.mkdir(parents=True, exist_ok=True); sc = bpy.context.scene
    only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
    for d, yaw in DIRS.items():
        if only and d not in only: continue
        J['root'].rotation_euler = (0, 0, yaw)
        for m in MODES:
            for f in range(4):
                pose(J, m, f); J['root'].rotation_euler[2] = yaw
                sc.render.filepath = str(OUT / f'{d}_{m}_{f}.png'); bpy.ops.render.render(write_still=True)
    # portrait: upper body, three-quarter front, slightly closer
    pose(J, 'Prep', 1); J['root'].rotation_euler = (0, 0, -.35)
    cam.data.ortho_scale = 1.55; cam.data.shift_x = 0; cam.data.shift_y = 0; e = math.radians(18)
    cam.location = (0, -30 * math.cos(e), 30 * math.sin(e) + 1.62); cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 384; sc.render.filepath = str(OUT / 'portrait.png'); bpy.ops.render.render(write_still=True)
    if '--save' in argv:
        pose(J, 'Idle', 0); J['root'].rotation_euler = (0, 0, 0)
        path = BLENDER_ROOT / 'Characters' / 'C01_BOSS_JACK_001.blend'; path.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    print('JACK RENDER DONE', OUT)


main()
