"""Procedural source for JOKER, THE FINAL CONDUCTOR (Chapter 5 final boss, Celestial Nexus), user request 2026-12-10.

    blender -b --factory-startup --python joker_conductor.py -- --out <dir> [--quick] [--save] [--only Down,Right] [--modes Idle,Cast]

The last Card Archon, deliberately unlike Jack (striding knight), Queen (gliding gown), King (colossal, root-bound) and Ace
(lean executioner): tall and elegant, he floats a hand's width above the ground with his feet pointed. Blackened silver
armour with muted gold engraving and a harlequin diamond pattern on the long coat panels; asymmetrical shoulders (a tall
gold-edged spiked pauldron on the right, a low plate with a violet crystal cluster on the left); an asymmetrical pale ivory
mask with violet eyes and dark markings; a royal jester crown of two long swept horns of dark metal with gold tips and
violet crystals around a central gold diamond; a violet chest crystal in a gold diamond frame ringed by four small gems
for the four Archons (crimson, cyan, emerald, ice); a long torn black and violet cape with a diamond pattern and four
coloured hem beads; a ceremonial conductor's scepter (dark shaft, gold bands, a card-shaped gold frame holding a violet
crystal) and, in the card poses, a card held in the left hand.
Shares the camera, lights and pivot of jack_vanguard.py (orthographic 35 degrees above the ground, the existing enemy view).

Renders (transparent PNG, Cycles):
    <out>/<Set>_<Dir>_<Mode>_<frame>.png   Set = Calm (Phase I) and Corrupt (Phases II-III: violet fractures glow in the
                                           armour and the mask), Dir = Down Up Left Right, 13 modes (see MODES), 4 frames
    <out>/portrait.png, <out>/portrait_corrupt.png   upper-body portraits (boss bar, Monster Index)
Cell 320x320, ground pivot at (0.5, 0.74). --save writes ArtSource/Blender/Characters/C05_BOSS_JOKER_001.blend.
tools/build-joker.py composes the atlases.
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
MODES = ['Idle', 'Move', 'Cards', 'JackPrep', 'QueenPrep', 'KingPrep', 'HailPrep', 'RainPrep', 'Cast', 'Transition', 'Recover', 'Hit', 'Death']
W = {}
CORRUPT = []   # Value nodes: 0 = Phase I (calm), 1 = Phases II-III (fractures glow)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(argv[argv.index('--out') + 1]) if '--out' in argv else BLENDER_ROOT / 'Renders' / 'Joker'
_ns['QUICK'] = '--quick' in argv


def smooth(o, levels=1):
    m = o.modifiers.new('Sub', 'SUBSURF'); m.levels = levels; m.render_levels = levels
    for p in getattr(o.data, 'polygons', []): p.use_smooth = True
    return o


def corrupt_value(nb):
    v = nb.n('ShaderNodeValue'); v.outputs[0].default_value = 0.0; CORRUPT.append(v); return v.outputs[0]


def harlequin(nb, scale):
    """1 on the dark diamonds, 0 on the light ones: floor((x+z)s) + floor((x-z)s), floored mod 2 (object space)."""
    sep = nb.n('ShaderNodeSeparateXYZ'); nb.link(nb.co, sep.inputs[0]); x, z = sep.outputs['X'], sep.outputs['Z']
    u = nb.math('FLOOR', nb.math('MULTIPLY', nb.math('ADD', x, z), scale), 0)
    v = nb.math('FLOOR', nb.math('MULTIPLY', nb.math('SUBTRACT', x, z), scale), 0)
    return nb.math('FLOORED_MODULO', nb.math('ADD', u, v), 2.0)


def fractured(name, base_a, base_b, rough, metal, coat, crack_scale=7.0, pattern=None, pat_col=None):
    """Plate with a fracture network: dark seams in Phase I, violet glowing seams when the corruption value is 1."""
    nb = NB(name); n = nb.noise(18, 6).outputs['Fac']
    col = nb.mixc(nb.mrange(n, .35, .7), base_a, base_b)
    if pattern: col = nb.mixc(nb.math('MULTIPLY', harlequin(nb, pattern), .85), col, pat_col)
    vor = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=crack_scale); nb.link(nb.co, vor.inputs['Vector'])
    seam = nb.mrange(vor.outputs['Distance'], 0, .016, 1, 0)
    mask = nb.mrange(nb.noise(2.2, 2).outputs['Fac'], .53, .6)   # only some seams are fractured
    crack = nb.math('MULTIPLY', seam, mask)
    col = nb.mixc(nb.math('MULTIPLY', crack, .7), col, (.01, .004, .02))
    es = nb.math('MULTIPLY', crack, nb.math('MULTIPLY', corrupt_value(nb), 4.5))
    return nb.bsdf(col, rough, metal, nb.bump(nb.math('SUBTRACT', n, crack), .1, .003), (.5, .1, 1.0), es, coat=coat)


def materials():
    plate = fractured('Joker_BlackSilver', (.035, .034, .045), (.12, .115, .14), .26, .85, .8)
    coat = fractured('Joker_Harlequin', (.012, .01, .018), (.035, .025, .05), .45, .3, .4, 5.0, 4.2, (.3, .28, .27))
    nb = NB('Joker_Cape'); c = nb.noise(50, 3).outputs['Fac']; h = harlequin(nb, 3.0)
    base = nb.mixc(nb.mrange(c, .3, .7), (.012, .008, .02), (.05, .02, .08))
    cape = nb.bsdf(nb.mixc(nb.math('MULTIPLY', h, .7), base, (.11, .04, .17)), .75, 0.0, nb.bump(c, .15, .003), sheen=.35)
    nb = NB('Joker_Ivory'); n = nb.noise(30, 6).outputs['Fac']
    vor = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=11); nb.link(nb.co, vor.inputs['Vector'])
    crack = nb.math('MULTIPLY', nb.mrange(vor.outputs['Distance'], 0, .02, 1, 0), nb.mrange(nb.noise(3, 2).outputs['Fac'], .52, .58))
    ivory = nb.bsdf(nb.mixc(crack, nb.mixc(nb.mrange(n, .3, .7), (.45, .42, .37), (.6, .56, .49)), (.05, .02, .07)), .35, 0.0, nb.bump(n, .08, .002),
                    (.65, .25, 1.0), nb.math('MULTIPLY', crack, nb.math('ADD', .6, nb.math('MULTIPLY', corrupt_value(nb), 8.0))), coat=.6)
    return dict(
        plate=plate, coat=coat, cape=cape, ivory=ivory,
        gold=mat_metal('Joker_MutedGold', (.55, .4, .2), .32, 1.0, .3),
        silver=mat_metal('Joker_DarkSilver', (.22, .22, .25), .28, 1.0, .3),
        dark=mat_metal('Joker_Obsidian', (.02, .018, .028), .18, .6, .2),
        under=NB('Joker_Undersuit').bsdf((.01, .008, .016), .8),
        violet=NB('Joker_Violet').bsdf((.35, .1, .7), .2, 0.0, None, (.5, .12, 1.0), 1.8),
        crystal=NB('Joker_Crystal').bsdf((.25, .06, .5), .1, 0.0, None, (.5, .14, 1.0), 1.1, coat=1.0),
        mark=NB('Joker_Mark').bsdf((.03, .02, .04), .5),
        eye=NB('Joker_Eye').bsdf((.85, .55, 1.0), .3, 0.0, None, (.7, .3, 1.0), 9.0),
        jack=NB('Joker_GemJack').bsdf((.8, .08, .12), .15, 0.0, None, (1.0, .1, .16), 2.5, coat=1.0),
        queen=NB('Joker_GemQueen').bsdf((.1, .7, .8), .15, 0.0, None, (.15, .85, 1.0), 2.5, coat=1.0),
        king=NB('Joker_GemKing').bsdf((.15, .7, .2), .15, 0.0, None, (.25, .9, .3), 2.5, coat=1.0),
        ace=NB('Joker_GemAce').bsdf((.6, .85, 1.0), .15, 0.0, None, (.55, .85, 1.0), 2.5, coat=1.0),
        cardface=NB('Joker_CardFace').bsdf((.05, .03, .08), .4, 0.0, None, (.5, .15, .9), .6),
    )


def cape_mesh(name, coll, mat, seed=23, W_=.92, L=1.75, top=1.86, back=.22):
    """Long torn cape with asymmetrical tongues at the hem; shape keys Sway and Billow."""
    rng = random.Random(seed); cols, rows = 16, 12
    tear = [L * (.55 + .45 * rng.random()) if k % 2 else L * (.85 + .15 * rng.random()) for k in range(cols + 1)]
    tear = [t * (1.0 + .12 * (k / cols)) for k, t in enumerate(tear)]   # asymmetric: longer on one side
    def P(i, j, sway=0.0, billow=0.0):
        u = i / cols - .5; v = j / rows; w = W_ * (.8 + .6 * v); x = u * w + sway * .3 * v * v
        y = back + .1 * (1 - math.cos(u * math.pi)) + .05 * math.sin(u * 8 * math.pi) * v + .08 * v + billow * .6 * v * v
        return (x, y, top - tear[i] * v + billow * .28 * v * v)
    bm = bmesh.new(); vs = [[bm.verts.new(P(i, j)) for j in range(rows + 1)] for i in range(cols + 1)]
    for i in range(cols):
        for j in range(rows): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    o = obj(name, coll, bm, mat, True, [('SOLIDIFY', dict(thickness=.01))])
    o.shape_key_add(name='Basis')
    for key, kw in (('Sway', dict(sway=1.0)), ('Billow', dict(billow=1.0))):
        sk = o.shape_key_add(name=key); k = 0
        for i in range(cols + 1):
            for j in range(rows + 1): sk.data[k].co = P(i, j, **kw); k += 1
    return o, tear, P


def horn(prefix, coll, pts, r0, r1, mat):
    """A tapering curved horn: consecutive tube segments of decreasing radius along a path."""
    out = []
    for k in range(len(pts) - 1):
        t = k / max(1, len(pts) - 2); out.append(tube('%s%d' % (prefix, k), coll, [pts[k], pts[k + 1]], r0 + (r1 - r0) * t, mat))
    return out


def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    coll = bpy.data.collections.new('C05_BOSS_JOKER_001'); bpy.context.scene.collection.children.link(coll)
    M = materials(); J = {}; rng = random.Random(5)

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
    joint('root', (0, 0, 0)); joint('hips', (0, 0, 1.14), 'root'); joint('torso', (0, 0, 1.2), 'hips'); joint('head', (0, 0, 2.0), 'torso')
    joint('cape', (0, .22, 1.86), 'torso')
    for s, side in ((-1, 'R'), (1, 'L')):
        joint('shoulder' + side, (.4 * s, 0, 1.84), 'torso'); joint('elbow' + side, (.45 * s, -.02, 1.46), 'shoulder' + side)
        joint('hand' + side, (.48 * s, -.08, 1.12), 'elbow' + side)
        joint('thigh' + side, (.14 * s, 0, 1.12), 'hips'); joint('knee' + side, (.15 * s, -.03, .6), 'thigh' + side)
    # legs: slender black-silver greaves, gold knee diamonds, long pointed sollerets (he floats, toes down)
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .15 * s
        attach(block('Thigh' + side, coll, (.15, .16, .5), M['under'], (x, 0, .88)), 'thigh' + side)
        attach(faceted('Cuisse' + side, coll, [(0, .64), (.09, .66), (.1, .86), (.09, 1.06), (0, 1.08)], M['plate'], 7, .9, (x, -.01, 0)), 'thigh' + side)
        kd = blade_shape('KneeDiamond' + side, coll, [(0, .66), (.05, .6), (0, .52), (-.05, .6)], .02, M['gold']); kd.location = (x, -.1, 0); attach(kd, 'knee' + side)
        attach(faceted('Greave' + side, coll, [(0, .08), (.08, .09), (.09, .22), (.085, .4), (.07, .54), (0, .56)], M['plate'], 7, .92, (x, 0, 0)), 'knee' + side)
        attach(crystal('Solleret' + side, coll, (x, -.02, .07), (0, -.55, -1), .3, .06, M['dark'], 4, random.Random(6)), 'knee' + side)
        attach(tube('GreaveGold' + side, coll, [(x - .05, -.08, .2), (x, -.09, .36), (x + .05, -.08, .2)], .005, M['gold']), 'knee' + side)
    # long coat: harlequin panels split front and sides, gold-edged; a gold diamond buckle
    for k in range(7):
        a = math.pi * (.12 + .76 * k / 6) + math.pi
        L = .9 if k in (0, 6) else .72 if k in (1, 5) else .56
        p = blade_shape('CoatPanel%d' % k, coll, [(-.07, 1.18), (.07, 1.18), (.1, 1.18 - L * .6), (.0, 1.18 - L - .08), (-.1, 1.18 - L * .6)], .018, M['coat'])
        p.location = (math.cos(a) * .23, math.sin(a) * .2, 0); p.rotation_euler = (-.12, 0, a + math.pi / 2); attach(p, 'hips')
    attach(torus('Belt', coll, .24, .024, M['gold'], loc=(0, 0, 1.18), seg=9, rseg=5), 'hips').scale = (1, .8, 1)
    bk = blade_shape('Buckle', coll, [(0, 1.26), (.06, 1.18), (0, 1.1), (-.06, 1.18)], .03, M['gold']); bk.location = (0, -.22, 0); attach(bk, 'hips')
    attach(crystal('BuckleGem', coll, (0, -.24, 1.18), (0, -1, 0), .04, .025, M['violet'], 4, random.Random(7)), 'hips')
    # torso: elegant cuirass, gold engraving, the violet chest crystal in a diamond frame ringed by the four Archon gems
    attach(faceted('Cuirass', coll, [(0, 1.12), (.2, 1.14), (.22, 1.3), (.32, 1.54), (.36, 1.72), (.3, 1.86), (.15, 1.94), (0, 1.95)], M['plate'], 9, .7), 'torso')
    frame = blade_shape('ChestFrame', coll, [(0, 1.8), (.13, 1.6), (0, 1.4), (-.13, 1.6)], .03, M['gold']); frame.location = (0, -.27, 0); attach(frame, 'torso')
    inner = blade_shape('ChestInner', coll, [(0, 1.76), (.1, 1.6), (0, 1.44), (-.1, 1.6)], .02, M['dark']); inner.location = (0, -.29, 0); attach(inner, 'torso')
    core = crystal('ChestCore', coll, (0, -.31, 1.6), (0, -1, 0), .1, .07, M['crystal'], 4, random.Random(1)); attach(core, 'torso')
    for k, (dx, dz, m) in enumerate(((-.17, 1.72, 'jack'), (.17, 1.72, 'queen'), (-.17, 1.48, 'king'), (.17, 1.48, 'ace'))):
        attach(sphere('ArchonGem%d' % k, coll, .026, M[m], (dx, -.27, dz), seg=10, ring=6), 'torso')
        attach(torus('ArchonSet%d' % k, coll, .032, .006, M['gold'], loc=(dx, -.27, dz), rot=(math.pi / 2, 0, 0), seg=10, rseg=4), 'torso')
    for s in (-1, 1):
        attach(tube('Engrave%d' % s, coll, [(.05 * s, -.28, 1.34), (.2 * s, -.24, 1.42), (.29 * s, -.19, 1.6), (.3 * s, -.14, 1.8)], .004, M['gold']), 'torso')
        attach(tube('Engrave2%d' % s, coll, [(.04 * s, -.27, 1.86), (.14 * s, -.24, 1.82), (.24 * s, -.2, 1.86)], .004, M['gold']), 'torso')
    attach(faceted('Gorget', coll, [(.14, 1.88), (.19, 1.92), (.18, 2.02), (.1, 2.05)], M['silver'], 9, .9), 'torso')
    ruff = [crystal('Ruff%d' % k, coll, (math.cos(k * TAU / 10) * .17, math.sin(k * TAU / 10) * .14, 1.98), (math.cos(k * TAU / 10), math.sin(k * TAU / 10), .25), .12, .03, M['silver'], 4, random.Random(20 + k)) for k in range(10)]
    attach(ruff, 'torso')
    # shoulders, asymmetrical: right = tall layered plate with three gold-edged spikes; left = low plate with violet crystals
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .42 * s; sh = 'shoulder' + side
        layers = 3 if side == 'R' else 2
        for k in range(layers):
            r = (.22 if side == 'R' else .17) - .035 * k; z = 1.92 - .08 * k
            p = smooth(lathe('Pauldron%s%d' % (side, k), coll, [(0, .1), (r * .7, .08), (r, .02), (r * 1.05, -.03)], M['plate'], seg=8)); p.location = (x + .025 * s * k, .02, z); p.rotation_euler = (0, .5 * s, 0); attach(p, sh)
            attach(torus('PauldronGold%s%d' % (side, k), coll, r * 1.02, .009, M['gold'], loc=(x + .025 * s * k, .02, z - .025), rot=(0, .5 * s, 0), seg=8, rseg=4), sh)
        if side == 'R':
            for k, (dx, ax, L) in enumerate(((0, (-.3, .25, 1), .42), (.09, (-.75, .2, .8), .34), (-.07, (.1, .45, 1), .3))):
                attach(crystal('ShoulderSpike%d' % k, coll, (x + dx * s, .03, 1.98), ax, L, .035, M['dark'], 4, random.Random(40 + k)), sh)
                attach(crystal('ShoulderTip%d' % k, coll, (x + dx * s + ax[0] * L * .7, .03 + ax[1] * L * .7, 1.98 + ax[2] * L * .62), ax, L * .3, .022, M['gold'], 4, random.Random(50 + k)), sh)
        else:
            for k in range(4):
                attach(crystal('ShoulderCrystal%d' % k, coll, (x + .04 * (k - 1.5), .02, 1.95), (.3 * (k - 1.5), .15, 1), .14 - .02 * abs(k - 1.5), .025, M['crystal'], 4, random.Random(60 + k)), sh)
        attach(tube('UpperArm' + side, coll, [(x, 0, 1.76), (.45 * s, -.02, 1.46)], .06, M['under']), sh)
        attach(faceted('Rerebrace' + side, coll, [(0, 0), (.07, .01), (.075, .2), (0, .22)], M['plate'], 6, 1.0, (.44 * s, -.01, 1.5)), sh)
        attach(faceted('Vambrace' + side, coll, [(0, 0), (.065, .01), (.08, .16), (.065, .32), (0, .33)], M['plate'], 6, 1.0, (.47 * s, -.05, 1.12)), 'elbow' + side)
        attach(torus('Cuff' + side, coll, .075, .01, M['gold'], loc=(.47 * s, -.05, 1.44), seg=8, rseg=4), 'elbow' + side)
        attach(block('Gauntlet' + side, coll, (.09, .1, .12), M['dark'], (.48 * s, -.08, 1.09)), 'hand' + side)
        for k in range(4): attach(crystal('Finger%s%d' % (side, k), coll, (.48 * s + (k - 1.5) * .025, -.12, 1.04), (0, -.3, -1), .1, .01, M['silver'], 4, random.Random(k)), 'hand' + side)
    # head: asymmetrical pale ivory mask, violet eyes (the right one higher), dark markings, a violet fracture
    attach(faceted('Hood', coll, [(0, 1.96), (.13, 1.98), (.16, 2.1), (.15, 2.22), (.09, 2.29), (0, 2.3)], M['dark'], 8, .95), 'head')
    attach(faceted('Mask', coll, [(0, 1.95), (.09, 1.98), (.12, 2.08), (.12, 2.18), (.07, 2.24), (0, 2.25)], M['ivory'], 8, .62, (0, -.1, 0)), 'head')
    attach(crystal('Chin', coll, (0, -.16, 1.99), (0, -.3, -1), .06, .03, M['ivory'], 4, random.Random(3)), 'head')
    for s, dz, tilt in ((-1, .015, .35), (1, -.01, .15)):
        attach(block('Eye%d' % s, coll, (.055, .018, .015), M['eye'], (.046 * s, -.185, 2.12 + dz), (0, .3 * s, tilt * s), bevel=.003), 'head')
    attach(tube('MarkTear', coll, [(.05, -.19, 2.1), (.06, -.185, 2.04), (.055, -.17, 1.99)], .006, M['mark']), 'head')
    attach(tube('MarkBrow', coll, [(-.1, -.165, 2.16), (-.05, -.19, 2.15), (0, -.195, 2.17), (.04, -.19, 2.19), (.09, -.17, 2.2)], .004, M['mark']), 'head')
    attach(tube('MaskCrack', coll, [(-.02, -.195, 2.22), (-.04, -.19, 2.17), (-.025, -.192, 2.13), (-.05, -.185, 2.07)], .0035, M['violet']), 'head')
    for s in (-1, 1): attach(tube('MaskGold%d' % s, coll, [(.11 * s, -.12, 2.2), (.12 * s, -.11, 2.08), (.09 * s, -.13, 1.99)], .004, M['gold']), 'head')
    # crown: a gold band, a central gold diamond with a violet crystal, two long swept jester horns ending in gold and violet
    attach(torus('CrownBand', coll, .15, .018, M['dark'], loc=(0, 0, 2.25), seg=10, rseg=5), 'head')
    attach(torus('CrownGold', coll, .152, .007, M['gold'], loc=(0, 0, 2.28), seg=10, rseg=4), 'head')
    cd = blade_shape('CrownDiamond', coll, [(0, 2.5), (.06, 2.38), (0, 2.27), (-.06, 2.38)], .02, M['gold']); cd.location = (0, -.15, 0); attach(cd, 'head')
    attach(crystal('CrownGem', coll, (0, -.17, 2.38), (0, -1, 0), .04, .035, M['crystal'], 4, random.Random(8)), 'head')
    for s, scale in ((-1, 1.0), (1, .86)):   # asymmetric horns
        pts = [(.1 * s, .02, 2.3)]
        for k in range(1, 8):
            t = k / 7; pts.append(((.1 + .42 * t - .08 * t * t) * s * scale, .02 + .22 * t * t, 2.3 + (.38 * t - .22 * t * t * t) * scale))
        attach(horn('Horn%d' % s, coll, pts, .045, .012, M['dark']), 'head')
        attach(tube('HornGold%d' % s, coll, pts[1:6], .006, M['gold']), 'head')
        tip = pts[-1]; attach(sphere('HornOrb%d' % s, coll, .03, M['gold'], tip, seg=10, ring=6), 'head')
        attach(crystal('HornCrystal%d' % s, coll, (tip[0], tip[1], tip[2] - .02), (0, 0, -1), .1, .022, M['crystal'], 4, random.Random(9)), 'head')
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * .45
        attach(crystal('CrownBlade%d' % k, coll, (math.cos(a) * .15, math.sin(a) * .135, 2.27), (math.cos(a) * .2, math.sin(a) * .2, 1), (.14, .1, .07, .1, .14)[k], .02, M['dark'], 4, random.Random(90 + k)), 'head')
    # cape: torn black and violet with diamonds; four coloured hem beads for the four Archons; violet fragments at the tips
    c, tear, P = cape_mesh('Cape', coll, M['cape']); attach(c, 'cape'); J['capeobj'] = c
    for k, m in zip((2, 6, 10, 14), ('jack', 'queen', 'king', 'ace')):
        tip = Vector(P(k, 12)); attach(sphere('HemBead%d' % k, coll, .022, M[m], tuple(tip + Vector((0, .03, .05))), seg=8, ring=5), 'cape')
    for k in (0, 4, 8, 12, 16): tip = Vector(P(k, 12)); attach(crystal('CapeShard%d' % k, coll, tuple(tip + Vector((0, .03, .08))), (0, .2, -1), .08, .015, M['crystal'], 4, random.Random(120 + k)), 'cape')
    for k in range(3): attach(faceted('Mantle%d' % k, coll, [(0, 1.92), (.3 - .04 * k, 1.88), (.34 - .04 * k, 1.8), (.2, 1.76)], M['coat'], 9, .7, (0, .05 + .02 * k, -.04 * k)), 'cape')
    # scepter (right hand): dark shaft, gold bands, a card-shaped gold frame holding a violet crystal, a thin halo ring
    hx, hy, hz = -.48, -.12, 1.09; g = []
    g.append(tube('ScepterShaft', coll, [(hx, hy, hz - .55), (hx, hy, hz + .75)], .02, M['dark']))
    for k, z in enumerate((-.5, -.1, .3, .7)): g.append(torus('ScepterBand%d' % k, coll, .027, .008, M['gold'], loc=(hx, hy, hz + z), seg=8, rseg=4))
    g.append(crystal('ScepterButt', coll, (hx, hy, hz - .55), (0, 0, -1), .1, .025, M['gold'], 4, random.Random(130)))
    head = blade_shape('ScepterFrame', coll, [(hx, hz + 1.12), (hx + .13, hz + .95), (hx, hz + .78), (hx - .13, hz + .95)], .025, M['gold']); head.location = (0, hy, 0); g.append(head)
    hole = blade_shape('ScepterInner', coll, [(hx, hz + 1.07), (hx + .09, hz + .95), (hx, hz + .83), (hx - .09, hz + .95)], .03, M['dark']); hole.location = (0, hy, 0); g.append(hole)
    gem = crystal('ScepterGem', coll, (hx, hy - .03, hz + .95), (0, -1, 0), .07, .06, M['crystal'], 4, random.Random(131)); g.append(gem)
    g.append(crystal('ScepterTop', coll, (hx, hy, hz + 1.12), (0, 0, 1), .14, .02, M['gold'], 4, random.Random(132)))
    halo = torus('ScepterHalo', coll, .15, .005, M['violet'], loc=(hx, hy, hz + .95), rot=(math.pi / 2, 0, 0), seg=28, rseg=4); g.append(halo); J['halo'] = halo
    for o in g: attach(o, 'handR')
    # a card in the left hand (shown only in the card poses)
    card = blade_shape('HandCard', coll, [(.46, 1.02), (.56, 1.02), (.56, .88), (.46, .88)], .006, M['cardface']); card.location = (0, -.16, 0)
    cg = blade_shape('HandCardEdge', coll, [(.455, 1.025), (.565, 1.025), (.565, .875), (.455, .875)], .004, M['gold']); cg.location = (0, -.155, 0)
    cs = crystal('HandCardSigil', coll, (.51, -.17, .95), (0, -1, 0), .02, .03, M['violet'], 4, random.Random(140))
    attach([card, cg, cs], 'handL'); J['card'] = [card, cg, cs]
    J['gem'] = gem; J['chest'] = core
    bpy.context.view_layer.update()
    return coll, J


POSE_KEYS = ['hips', 'torso', 'head', 'shoulderR', 'elbowR', 'handR', 'shoulderL', 'elbowL', 'handL', 'thighR', 'kneeR', 'thighL', 'kneeL', 'cape']
FLOAT = .16   # he hovers above the ground


def pose(J, mode, f):
    p = f / 4.0; s, c = math.sin(TAU * p), math.cos(TAU * p)
    R = {k: [0.0, 0.0, 0.0] for k in POSE_KEYS}; hz = FLOAT; sway = billow = 0.0; glow = 1.0; tilt = 0.0; card = False
    R['shoulderR'][1] = .05; R['shoulderR'][0] = -.15; R['elbowR'][0] = -.3   # scepter held at the side
    R['thighR'][0] = .12; R['thighL'][0] = .06; R['kneeR'][0] = .25; R['kneeL'][0] = .32   # legs hang, toes down
    R['shoulderL'][1] = -.1; R['elbowL'][0] = -.2
    if mode == 'Idle':   # suspended, poised; the cape breathes
        hz += .025 * s; R['torso'][0] = .01 * s; R['head'][1] = .04 * c; sway = .2 * s; billow = .2 + .06 * c
        R['shoulderL'][0] = -.3 - .05 * s; R['elbowL'][0] = -.6; R['handL'][1] = -.5
    elif mode == 'Move':   # a gliding float, leaning into the motion, the cape streaming
        hz += .02 * c; R['torso'][0] = .1; R['thighR'][0] = .25; R['thighL'][0] = .1; R['kneeR'][0] = .45; R['kneeL'][0] = .5
        R['shoulderL'][0] = .15 + .08 * s; R['shoulderL'][1] = -.25; R['shoulderR'][0] = -.05; sway = .25 * c; billow = .7 + .12 * s
    elif mode == 'Cards':   # card manipulation: the left hand turns, a card flips between the fingers
        card = True; R['shoulderL'][0] = -1.0 - .1 * s; R['shoulderL'][2] = -.5; R['elbowL'][0] = -.9; R['handL'][2] = TAU * p * .5; R['handL'][0] = .3 * s
        R['head'][0] = .08; R['head'][2] = -.15; R['torso'][2] = -.1; hz += .02 * s; billow = .3; sway = .1 * s; glow = 1.3
    elif mode in ('JackPrep', 'QueenPrep', 'KingPrep', 'HailPrep', 'RainPrep'):
        t = [0, .35, .7, 1.0][f]; glow = 1.4 + 1.2 * t; card = True; billow = .35 + .3 * t
        if mode == 'JackPrep':   # sweeps the scepter low and forward: a summons
            R['shoulderR'][0] = -.4 - .9 * t; R['shoulderR'][2] = .5 * t; R['elbowR'][0] = -.3; R['torso'][0] = .1 * t
            R['shoulderL'][0] = -.8; R['shoulderL'][1] = -.9 * t; R['elbowL'][0] = -.4; sway = -.3 * t
        elif mode == 'QueenPrep':   # both arms open and rise, palms up: a benediction
            R['shoulderR'][0] = -.5 - .6 * t; R['shoulderR'][1] = .7 * t; R['elbowR'][0] = -.4
            R['shoulderL'][0] = -.5 - .6 * t; R['shoulderL'][1] = -.8 * t; R['elbowL'][0] = -.4; R['head'][0] = -.15 * t; hz += .05 * t
        elif mode == 'KingPrep':   # raises the scepter high to strike the ground
            R['shoulderR'][0] = -1.6 - 1.0 * t; R['elbowR'][0] = -.2; R['handR'][0] = .4 * t; R['torso'][0] = -.06 * t
            R['shoulderL'][0] = -.6; R['shoulderL'][1] = -.6; R['elbowL'][0] = -.5; hz -= .04 * t
        elif mode == 'HailPrep':   # draws the scepter back across the body, the card held out
            R['shoulderR'][0] = -1.0 - .6 * t; R['shoulderR'][2] = -.6 * t; R['elbowR'][0] = -.7
            R['shoulderL'][0] = -1.3; R['shoulderL'][2] = -.4; R['elbowL'][0] = -.3; R['torso'][2] = .2 * t
        else:   # RainPrep: scepter lifted straight to the sky, head raised
            R['shoulderR'][0] = -1.5 - .35 * t; R['shoulderR'][1] = .2; R['handR'][0] = -.5 * t; R['shoulderL'][0] = -1.9 - .3 * t; R['shoulderL'][1] = -.4
            R['elbowL'][0] = -.3; R['head'][0] = -.2 - .1 * t; hz += .06 * t
    elif mode == 'Cast':   # executes: scepter thrust forward, card flung from the left hand, the cape flares
        R['shoulderR'][0] = -1.5 - .1 * s; R['shoulderR'][2] = .2; R['elbowR'][0] = -.1; R['handR'][0] = .3; R['torso'][0] = .14
        R['shoulderL'][0] = -1.2; R['shoulderL'][1] = -1.3; R['elbowL'][0] = -.1; R['handL'][0] = -.5
        billow = .95 + .2 * s; sway = .25 * c; glow = 2.4 + .3 * s; hz += .03
    elif mode == 'Transition':   # phase change: arms flung wide, head back, power erupts from the chest
        R['shoulderR'][0] = -.6; R['shoulderR'][1] = 1.3 + .1 * s; R['elbowR'][0] = -.2
        R['shoulderL'][0] = -.6; R['shoulderL'][1] = -1.4 - .1 * s; R['elbowL'][0] = -.2
        R['head'][0] = -.35; R['torso'][0] = -.15; hz += .1 + .02 * s; billow = 1.2; sway = .2 * s; glow = 3.2 + .3 * s
    elif mode == 'Recover':
        t = (f + 1) / 4.0; R['shoulderR'][0] = -1.4 * (1 - t) - .15 * t; R['torso'][0] = .12 * (1 - t)
        R['shoulderL'][0] = -1.0 * (1 - t) - .2 * t; R['shoulderL'][1] = -1.0 * (1 - t); billow = .7 * (1 - t) + .2; glow = 1.8 * (1 - t) + t
    elif mode == 'Hit':
        k = [1.0, .7, .35, .1][f]
        R['torso'][0] = -.22 * k; R['head'][0] = -.22 * k; R['shoulderR'][0] = -.15 + .25 * k; R['shoulderL'][0] = .2 * k; R['shoulderL'][1] = -.1 - .35 * k
        hz += .03 * k; billow = .45 * k; sway = .3 * k
    elif mode == 'Death':   # the float fails: he sinks, folds forward, the scepter falls, the light drains
        hz = [FLOAT, .02, -.35, -.75][f]
        R['torso'][0] = [-.3, .3, .7, 1.0][f]; R['head'][0] = [-.4, .3, .5, .35][f]; R['cape'][0] = [0, -.3, -.7, -1.0][f]
        R['thighR'][0] = [.1, -1.1, -1.35, -1.5][f]; R['kneeR'][0] = [.2, 1.4, 1.8, 2.0][f]
        R['thighL'][0] = [.05, .2, .1, -.3][f]; R['kneeL'][0] = [.3, 1.5, 1.9, 2.1][f]
        R['shoulderR'][0] = [-.6, .3, .5, .6][f]; R['shoulderR'][1] = [1.0, .5, .3, .2][f]; R['handR'][0] = [0, .8, 1.4, 1.6][f]
        R['shoulderL'][0] = [-.6, .3, .2, .3][f]; R['shoulderL'][1] = [-1.1, -.5, -.5, -.4][f]
        billow = [1.0, .5, .15, 0][f]; sway = [.2, .3, .4, .4][f]; glow = [3.0, 1.2, .4, .05][f]; tilt = [0, 0, .08, .18][f]
    for k in POSE_KEYS: J[k].rotation_euler = R[k]
    J['hips'].location = (0, 0, W['hips'].z + hz)
    J['root'].rotation_euler[0] = tilt
    kb = J['capeobj'].data.shape_keys.key_blocks; kb['Sway'].value = max(-1, min(1, sway)); kb['Billow'].value = max(0, min(1.3, billow))
    for key in ('gem', 'chest'): J[key].scale = (max(.05, .7 + .3 * glow),) * 3
    J['halo'].scale = (max(.001, glow * .6),) * 3; J['halo'].hide_render = glow < 2.0
    for o in J['card']: o.hide_render = not card


def nexus_lights():
    """Celestial Nexus light: warm white key, violet rim, deep purple bounce, cool fill."""
    for o in bpy.data.objects:
        if o.type != 'LIGHT': continue
        if o.name.endswith('Bounce'): o.data.color = (.55, .25, .9); o.data.energy = .8
        elif o.name.endswith('Fill'): o.data.color = (.78, .76, .95); o.data.energy = 1.2
        elif o.name.endswith('Rim'): o.data.color = (.75, .35, 1.0); o.data.energy = 4.0
        elif o.name.endswith('Key'): o.data.color = (1.0, .94, .86); o.data.energy = 4.6


def set_corrupt(v):
    for n in CORRUPT: n.outputs[0].default_value = v


def main():
    coll, J = build(); cam = rig_scene(coll); nexus_lights(); OUT.mkdir(parents=True, exist_ok=True); sc = bpy.context.scene
    cam.data.ortho_scale = 4.4   # tall: horns, scepter and float included
    only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
    modes = argv[argv.index('--modes') + 1].split(',') if '--modes' in argv else MODES
    sets = argv[argv.index('--sets') + 1].split(',') if '--sets' in argv else ['Calm', 'Corrupt']
    for name in sets:
        set_corrupt(1.0 if name == 'Corrupt' else 0.0)
        for d, yaw in DIRS.items():
            if only and d not in only: continue
            for m in modes:
                for f in range(4):
                    pose(J, m, f); J['root'].rotation_euler[2] = yaw
                    sc.render.filepath = str(OUT / f'{name}_{d}_{m}_{f}.png'); bpy.ops.render.render(write_still=True)
    pose(J, 'Cards', 1); J['root'].rotation_euler = (0, 0, -.3)
    cam.data.ortho_scale = 2.1; cam.data.shift_x = 0; cam.data.shift_y = 0; e = math.radians(16)
    cam.location = (0, -30 * math.cos(e), 30 * math.sin(e) + 2.12); cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 384
    for name, v in (('portrait', 0.0), ('portrait_corrupt', 1.0)):
        set_corrupt(v); sc.render.filepath = str(OUT / f'{name}.png'); bpy.ops.render.render(write_still=True)
    set_corrupt(0.0); pose(J, 'Idle', 0); J['root'].rotation_euler = (0, 0, 0)
    if '--save' in argv:
        path = BLENDER_ROOT / 'Characters' / 'C05_BOSS_JOKER_001.blend'; path.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    print('JOKER RENDER DONE', OUT)


main()
