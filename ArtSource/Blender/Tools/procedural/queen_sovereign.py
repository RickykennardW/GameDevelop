"""Procedural source for QUEEN, THE DROWNED SOVEREIGN (Chapter 2 boss, Tidelands), user request 2026-12-10.

    blender -b --factory-startup --python queen_sovereign.py -- --out <dir> [--quick] [--save] [--only Down,Right]

A tall, slender drowned ruler, deliberately unlike Jack's broad striding armour: she glides in a long armoured gown of
deep-navy abyssal plate with silver lames and bioluminescent cyan engravings, layered shell pauldrons with muted-violet coral
growth, a cyan chest core, a silver half-mask with glowing cyan eyes over a dark abyssal-violet face, long drifting hair, a
translucent tidal veil (shape keys for sway and billow), a tall coral crown with cyan crystal tips, and a slender royal scepter
whose silver ring holds a glowing aquatic orb (the focus of Royal Tide). Shares the camera, lights and pivot of
jack_vanguard.py (orthographic 35 degrees above the ground, the existing enemy view).

Renders (transparent PNG, Cycles):
    <out>/<Dir>_<Mode>_<frame>.png   Dir = Down Up Left Right, Mode = Idle Move Prep Cast Recover Hit Death, 4 frames
    <out>/portrait.png               upper-body portrait (boss bar, Monster Index)
    <out>/icon_royal_armor.png       Royal Armor status icon (a small cyan shell shield)
Cell 320x320, ground pivot at (0.5, 0.74). --save writes ArtSource/Blender/Characters/C02_BOSS_QUEEN_001.blend.
tools/build-queen.py composes the atlases.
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
MODES = ['Idle', 'Move', 'Prep', 'Cast', 'Recover', 'Hit', 'Death']
W = {}

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(argv[argv.index('--out') + 1]) if '--out' in argv else BLENDER_ROOT / 'Renders' / 'Queen'
_ns['QUICK'] = '--quick' in argv


def alpha(m, a):
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Alpha'].default_value = a
    try: m.blend_method = 'BLEND'
    except Exception: pass
    return m


def smooth(o, levels=1):
    m = o.modifiers.new('Sub', 'SUBSURF'); m.levels = levels; m.render_levels = levels
    for p in getattr(o.data, 'polygons', []): p.use_smooth = True
    return o


def strand(name, coll, pts, r0, r1, mat):
    """A tapered curve (hair lock, coral branch, filigree): radius r0 at the root to r1 at the tip."""
    o = tube(name, coll, pts, 1.0, mat, 12); bp = o.data.splines[0].bezier_points
    for i, p in enumerate(bp): p.radius = r0 + (r1 - r0) * i / max(1, len(bp) - 1)
    return o


def materials():
    nb = NB('Queen_AbyssPlate'); n = nb.noise(26, 5).outputs['Fac']
    plate = nb.bsdf(nb.mixc(nb.mrange(n, .3, .7), (.012, .022, .055), (.03, .055, .11)), nb.mrange(n, .3, .7, .24, .4), .65, nb.bump(n, .05, .002), coat=.35)
    nb = NB('Queen_Veil'); v = nb.noise(18, 4).outputs['Fac']
    veil = alpha(nb.bsdf(nb.mixc(nb.mrange(v, .3, .75), (.06, .2, .32), (.18, .5, .62)), .3, 0.0, None, (.05, .55, .7), nb.mrange(v, .4, .8, .1, .9), sheen=.5), .42)
    nb = NB('Queen_Tide'); v = nb.noise(12, 3).outputs['Fac']
    tide = alpha(nb.bsdf(nb.mixc(nb.mrange(v, .3, .75), (.01, .03, .08), (.03, .12, .2)), .4, 0.0, None, (.03, .4, .55), .12, sheen=.3), .7)
    nb = NB('Queen_Hair'); h = nb.noise(90, 2).outputs['Fac']
    hair = nb.bsdf(nb.mixc(nb.mrange(h, .3, .7), (.42, .4, .62), (.72, .72, .88)), .4, 0.0, nb.bump(h, .08, .002), sheen=.6)
    return dict(
        plate=plate, veil=veil, tide=tide, hair=hair,
        silver=mat_metal('Queen_Silver', (.7, .74, .8), .22, 1.0, .15),
        steel=mat_metal('Queen_DarkSteel', (.08, .1, .14), .28, 1.0, .2),
        skin=NB('Queen_Skin').bsdf((.55, .58, .72), .42, 0.0, None, None, 0.0, sheen=.3),
        under=NB('Queen_Undersuit').bsdf((.015, .02, .045), .6, 0.0, None, None, 0.0, sheen=.4),
        coral=NB('Queen_Coral').bsdf((.36, .2, .48), .5, 0.0, None, (.45, .2, .65), .8),
        cyan=NB('Queen_Cyan').bsdf((.25, .95, 1.0), .3, 0.0, None, (.1, .9, 1.0), 6.0),
        eye=NB('Queen_Eye').bsdf((.5, 1.0, 1.0), .3, 0.0, None, (.25, 1.0, 1.0), 20.0),
        orb=NB('Queen_Orb').bsdf((.1, .6, .7), .08, 0.0, None, (.05, .7, .85), 2.2, transmission=.5),
        glyph=NB('Queen_Glyph').bsdf((.2, .85, .95), .4, 0.0, None, (.1, .85, 1.0), 4.0),
    )


def veil_mesh(name, coll, mat, seed=5, top_w=.42, bot_w=1.25, length=1.62, top=1.6, back=.15, jag=.12, folds=5):
    """Tapered translucent veil: narrow at the shoulders, flaring into a long jagged tidal hem, with soft folds.
    Shape keys Sway (side) and Billow (back and up)."""
    rng = random.Random(seed); cols, rows = 22, 14
    hem = [length * (1 - jag * (.5 + .5 * math.sin(i * 1.7 + rng.random()))) for i in range(cols + 1)]

    def P(i, j, sway=0.0, billow=0.0):
        u = i / cols - .5; v = j / rows; L = hem[i] * v; w = top_w + (bot_w - top_w) * v ** 1.2
        x = u * w + sway * .32 * v * v
        y = back + .1 * (1 - math.cos(u * math.pi)) * (.4 + v) + .045 * math.sin(u * folds * math.pi) * v + .16 * v + billow * .65 * v * v
        return (x, y, top - L + billow * .32 * v * v)
    bm = bmesh.new(); vs = [[bm.verts.new(P(i, j)) for j in range(rows + 1)] for i in range(cols + 1)]
    for i in range(cols):
        for j in range(rows): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    o = obj(name, coll, bm, mat, True, [('SOLIDIFY', dict(thickness=.008))])
    o.shape_key_add(name='Basis')
    for key, kw in (('Sway', dict(sway=1.0)), ('Billow', dict(billow=1.0))):
        sk = o.shape_key_add(name=key); k = 0
        for i in range(cols + 1):
            for j in range(rows + 1): sk.data[k].co = P(i, j, **kw); k += 1
    return o


def skirt_panel(name, coll, mat, a, seed, top_z=.98, length=.95, w0=.12, w1=.3, out=.24):
    """A hanging tidal skirt panel around the hips: slightly flared, jagged hem."""
    rng = random.Random(seed); cols, rows = 6, 8; ca, sa = math.cos(a), math.sin(a)
    def P(i, j):
        u = i / cols - .5; v = j / rows; w = w0 + (w1 - w0) * v; r = out + .26 * v ** 1.3
        dz = length * v * (1 - .12 * (j == rows) * (.5 + .5 * math.sin(i * 2.3 + seed)))
        x, y = u * w, r
        return (x * ca - y * sa, x * sa + y * ca, top_z - dz)
    bm = bmesh.new(); vs = [[bm.verts.new(P(i, j)) for j in range(rows + 1)] for i in range(cols + 1)]
    for i in range(cols):
        for j in range(rows): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    return obj(name, coll, bm, mat, True, [('SOLIDIFY', dict(thickness=.008))])


def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    coll = bpy.data.collections.new('C02_BOSS_QUEEN_001'); bpy.context.scene.collection.children.link(coll)
    M = materials(); J = {}

    def joint(name, loc, parent=None):
        e = bpy.data.objects.new('J_' + name, None); coll.objects.link(e); e.empty_display_size = .08
        e.location = loc
        if parent is not None: e.parent = J[parent]; e.location = Vector(loc) - W[parent]
        W[name] = Vector(loc); J[name] = e; return e

    def attach(o, j):
        o.location = Vector(o.location) - W[j]; o.parent = J[j]; return o
    joint('root', (0, 0, 0)); joint('hips', (0, 0, 1.02), 'root'); joint('gown', (0, 0, 1.02), 'hips'); joint('torso', (0, 0, 1.06), 'hips')
    joint('head', (0, 0, 1.66), 'torso'); joint('veil', (0, .12, 1.56), 'torso')
    for s, side in ((-1, 'R'), (1, 'L')):
        joint('shoulder' + side, (.21 * s, 0, 1.5), 'torso'); joint('elbow' + side, (.25 * s, -.02, 1.22), 'shoulder' + side)
        joint('hand' + side, (.27 * s, -.08, .98), 'elbow' + side)
    # gown: smooth trumpet-flared abyssal plate, silver lames, a dark split front and a glowing hem
    gown = smooth(lathe('Gown', coll, [(.15, 1.08), (.19, .98), (.22, .86), (.24, .66), (.28, .42), (.36, .2), (.48, .05), (.52, .015), (0, .015)], M['plate'], seg=40), 1)
    for vtx in gown.data.vertices:   # deep vertical drapery folds that widen toward the hem
        a = math.atan2(vtx.co.y, vtx.co.x); depth = max(0.0, 1.0 - vtx.co.z / 1.0)
        k = 1 + (.07 * math.sin(a * 9) + .03 * math.sin(a * 17 + 1.3)) * depth ** 1.3; vtx.co.x *= k; vtx.co.y *= k
    gown.scale = (1, .82, 1); attach(gown, 'gown')
    for k, z in enumerate((.82,)):
        r = .225
        attach(torus('GownLame%d' % k, coll, r, .011, M['silver'], loc=(0, 0, z), seg=40, rseg=6), 'gown').scale = (1, .82, 1)
    attach(torus('GownHem', coll, .505, .01, M['glyph'], loc=(0, 0, .035), seg=40, rseg=4), 'gown').scale = (1, .82, 1)
    split = blade_shape('GownSplit', coll, [(-.05, .98), (.05, .98), (.17, .25), (.2, .02), (-.2, .02), (-.17, .25)], .012, M['under']); split.location = (0, -.235, 0)
    split.rotation_euler = (-.17, 0, 0); attach(split, 'gown')
    for k in range(5):
        z = .86 - k * .17; w = .035 + .025 * k
        attach(tube('SplitGlyph%d' % k, coll, [(-w, -.27 - .028 * k, z), (0, -.275 - .028 * k, z - .045), (w, -.27 - .028 * k, z)], .005, M['glyph']), 'gown')
    for k in range(5):   # layered translucent tidal skirts around the sides and back
        a = math.pi * (-.2 + 1.4 * k / 4) + math.pi / 2
        attach(skirt_panel('TideSkirt%d' % k, coll, M['tide'], a, k, length=.92 + .06 * (k % 2)), 'gown')
    for k in range(8):   # silver scale plates over the hips
        a = math.pi * (.15 + 1.7 * k / 7) + math.pi / 2
        p = blade_shape('HipScale%d' % k, coll, [(-.055, 1.02), (.055, 1.02), (.045, .84), (0, .78), (-.045, .84)], .012, M['silver'])
        p.location = (math.cos(a) * .2, math.sin(a) * .17, 0); p.rotation_euler = (-.25, 0, a + math.pi / 2); attach(p, 'hips')
    # torso: corseted bodice, cyan chest core in a silver star, engravings, high gorget
    body = smooth(lathe('Bodice', coll, [(0, 1.0), (.15, 1.02), (.14, 1.12), (.16, 1.24), (.2, 1.36), (.19, 1.46), (.12, 1.53), (0, 1.55)], M['plate'], seg=32), 1)
    body.scale = (1, .72, 1); attach(body, 'torso')
    attach(torus('Waist', coll, .15, .012, M['silver'], loc=(0, 0, 1.07), seg=32, rseg=5), 'torso').scale = (1, .74, 1)
    attach(crystal('ChestCore', coll, (0, -.14, 1.33), (0, -1, 0), .06, .045, M['cyan'], 6, random.Random(1)), 'torso')
    attach(star('ChestStar', coll, .1, .028, M['silver'], 4, .012, (0, -.13, 1.33), (math.pi / 2, 0, 0)), 'torso')
    for s in (-1, 1):
        attach(tube('Engrave%d' % s, coll, [(.03 * s, -.14, 1.25), (.08 * s, -.125, 1.17), (.11 * s, -.105, 1.08)], .004, M['glyph']), 'torso')
        attach(tube('EngraveUp%d' % s, coll, [(.04 * s, -.14, 1.41), (.1 * s, -.12, 1.46), (.15 * s, -.08, 1.48)], .004, M['glyph']), 'torso')
    attach(smooth(lathe('Gorget', coll, [(.07, 1.5), (.11, 1.53), (.1, 1.6), (.06, 1.63), (0, 1.63)], M['silver'], seg=24)), 'torso')
    attach(strand('Neck', coll, [(0, 0, 1.58), (0, -.005, 1.68)], .045, .04, M['skin']), 'torso')
    # layered shell pauldrons (silver-edged), coral growth rising behind
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .21 * s; sh = 'shoulder' + side
        for k in range(3):
            r = .13 - .02 * k; z = 1.55 - .065 * k
            d = smooth(lathe('Shell%s%d' % (side, k), coll, [(0, .05), (r * .7, .04), (r, 0), (r * 1.05, -.02)], M['plate'], seg=24), 1)
            d.location = (x + .025 * s * k, 0, z); d.rotation_euler = (0, .45 * s, 0); attach(d, sh)
            rim = torus('ShellRim%s%d' % (side, k), coll, r * 1.04, .007, M['silver'], loc=(x + .025 * s * k, 0, z - .02), rot=(0, .45 * s, 0), seg=24, rseg=4); attach(rim, sh)
        for k in range(4):
            bx = x + .02 * s; pts = [(bx, .04, 1.56), (bx + .05 * s, .07 + .02 * k, 1.66 + .02 * k), (bx + (.07 + .03 * k) * s, .1 + .03 * k, 1.78 + .03 * k)]
            attach(strand('Coral%s%d' % (side, k), coll, pts, .018, .004, M['coral']), sh)
        attach(strand('UpperArm' + side, coll, [(x, 0, 1.47), (.25 * s, -.02, 1.22)], .04, .034, M['under']), sh)
        attach(smooth(lathe('Vambrace' + side, coll, [(0, 0), (.042, .01), (.05, .12), (.038, .25), (0, .26)], M['plate'], seg=16)), 'elbow' + side).location += Vector((.26 * s, -.05, .98))
        attach(torus('Cuff' + side, coll, .046, .007, M['glyph'], loc=(.26 * s, -.05, 1.1), seg=16, rseg=4), 'elbow' + side)
        attach(sphere('Hand' + side, coll, .035, M['steel'], (.27 * s, -.08, .96), seg=12, ring=8, squash=1.2), 'hand' + side)
    # head: abyssal-violet face, curved silver half-mask with glowing eyes, long drifting hair
    attach(sphere('Head', coll, .085, M['skin'], (0, -.005, 1.76), seg=24, ring=16, squash=1.18), 'head')
    arc = math.pi * .8
    mask = smooth(lathe('Mask', coll, [(.094, 1.765), (.098, 1.79), (.096, 1.825), (.088, 1.86)], M['silver'], seg=32, arc=arc, a0=-math.pi / 2 - arc / 2, cap=False))
    mask.scale = (1, 1.05, 1); attach(mask, 'head')
    for s in (-1, 1):
        attach(sphere('Eye%d' % s, coll, .012, M['eye'], (.034 * s, -.096, 1.79), seg=10, ring=8, squash=.6), 'head')
        attach(tube('MaskGlyph%d' % s, coll, [(.012 * s, -.099, 1.835), (.05 * s, -.09, 1.83), (.08 * s, -.06, 1.815)], .003, M['glyph']), 'head')
    rng = random.Random(9)
    for k in range(18):   # long locks falling over the back and shoulders
        a = math.pi * (.08 + .84 * k / 17) + rng.uniform(-.05, .05); r = .085
        x0, y0 = math.cos(a) * r, abs(math.sin(a)) * r * .9 + .01; L = .7 + .35 * rng.random()
        pts = [(x0, y0, 1.84), (x0 * 1.5, y0 + .05, 1.7), (x0 * 1.7 + rng.uniform(-.03, .03), y0 + .1, 1.84 - L * .55), (x0 * 1.9 + rng.uniform(-.05, .05), y0 + .14, 1.84 - L)]
        attach(strand('Hair%d' % k, coll, pts, .028, .006, M['hair']), 'head')
    attach(smooth(lathe('HairCap', coll, [(0, 1.9), (.06, 1.89), (.09, 1.84), (.095, 1.78), (.085, 1.73)], M['hair'], seg=24, arc=math.pi * 1.1, a0=math.pi / 2 - math.pi * .55, cap=False)), 'head')
    # tall coral crown: silver circlet, filigree spires with cyan crystal tips and violet coral branches
    attach(torus('Circlet', coll, .092, .011, M['silver'], loc=(0, 0, 1.86), seg=32, rseg=5), 'head')
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * .36; h = (.4, .32, .25, .2, .16)[abs(k - 4)]
        bx, by = math.cos(a) * .092, math.sin(a) * .092; ox, oy = math.cos(a) * .05, math.sin(a) * .07
        pts = [(bx, by, 1.87), (bx + ox * .5, by + oy * .5, 1.87 + h * .5), (bx + ox, by + oy, 1.87 + h)]
        attach(strand('Spire%d' % k, coll, pts, .012, .004, M['silver']), 'head')
        attach(crystal('SpireTip%d' % k, coll, pts[-1], (ox, oy, 1), .05 + .04 * (k == 4), .012, M['cyan'], 5, random.Random(60 + k)), 'head')
        if k % 2 == 0 and k != 4:
            side = 1 if k > 4 else -1
            attach(strand('CrownCoral%d' % k, coll, [pts[1], (pts[1][0] + .05 * side, pts[1][1], pts[1][2] + .05), (pts[1][0] + .08 * side, pts[1][1], pts[1][2] + .12)], .008, .002, M['coral']), 'head')
    attach(crystal('CrownJewel', coll, (0, -.1, 1.88), (0, -1, .4), .035, .018, M['cyan'], 6, random.Random(80)), 'head')
    # tidal veil (translucent mantle)
    vl = veil_mesh('Veil', coll, M['veil']); attach(vl, 'veil'); J['veilobj'] = vl
    # scepter (right hand): silver shaft, ringed head with four points, a contained glowing orb
    hx, hy, hz = -.27, -.12, .96
    parts = [strand('ScepterShaft', coll, [(hx, hy, hz - .72), (hx, hy, hz + .1), (hx, hy, hz + .95)], .014, .018, M['silver'])]
    for k, z in enumerate((-.7, .0, .88)): parts.append(torus('ScepterBand%d' % k, coll, .024, .007, M['glyph'] if k == 2 else M['silver'], loc=(hx, hy, hz + z), seg=12, rseg=4))
    parts.append(torus('ScepterRing', coll, .11, .012, M['silver'], loc=(hx, hy, hz + 1.07), rot=(math.pi / 2, 0, 0), seg=40, rseg=6))
    parts.append(torus('ScepterRing2', coll, .085, .005, M['glyph'], loc=(hx, hy, hz + 1.07), rot=(math.pi / 2, 0, 0), seg=40, rseg=4))
    for k in range(4):
        a = k * math.pi / 2
        parts.append(crystal('ScepterPoint%d' % k, coll, (hx + math.cos(a) * .115, hy, hz + 1.07 + math.sin(a) * .115), (math.cos(a), 0, math.sin(a)), .09 if k != 1 else .16, .012, M['silver'], 4, random.Random(90 + k)))
    orb = sphere('ScepterOrb', coll, .05, M['orb'], (hx, hy, hz + 1.07), seg=20, ring=12); parts.append(orb); J['orb'] = orb
    halo = torus('ScepterHalo', coll, .065, .004, M['cyan'], loc=(hx, hy, hz + 1.07), rot=(math.pi / 2, 0, 0), seg=32, rseg=4); parts.append(halo); J['halo'] = halo
    for o in parts: attach(o, 'handR')
    bpy.context.view_layer.update()
    return coll, J


def tidal_lights():
    """Swap Jack's ember bounce for Tidelands light: teal bounce from below, cool violet rim."""
    for o in bpy.data.objects:
        if o.type != 'LIGHT': continue
        if o.name.endswith('Bounce'): o.data.color = (.15, .75, .85); o.data.energy = .9
        elif o.name.endswith('Rim'): o.data.color = (.45, .55, 1.0); o.data.energy = 3.6
        elif o.name.endswith('Key'): o.data.color = (.88, .92, 1.0)


POSE_KEYS = ['hips', 'gown', 'torso', 'head', 'shoulderR', 'elbowR', 'handR', 'shoulderL', 'elbowL', 'handL', 'veil']


def pose(J, mode, f):
    p = f / 4.0; s, c = math.sin(TAU * p), math.cos(TAU * p)
    R = {k: [0.0, 0.0, 0.0] for k in POSE_KEYS}; hz = 0.0; sway = billow = 0.0; orb = 1.0; tilt = 0.0
    R['shoulderR'][0] = -.2; R['elbowR'][0] = -.25   # scepter carried upright
    R['shoulderL'][0] = -.15; R['shoulderL'][1] = -.12; R['elbowL'][0] = -.35
    if mode == 'Idle':
        hz = .012 * (1 - c) * .5; R['torso'][0] = .015 * s; R['head'][0] = -.02 * s; sway = .2 * s; billow = .2 + .08 * c
    elif mode == 'Move':   # a gliding walk: the gown sways, the veil streams back, the scepter keeps time
        hz = .015 * abs(s); R['gown'][0] = .05 * c; R['gown'][1] = .05 * s; R['torso'][0] = .06; R['torso'][2] = .04 * c
        R['shoulderR'][0] = -.28 + .08 * c; R['shoulderL'][0] = -.15 - .12 * c; sway = .3 * c; billow = .7 + .15 * s
    elif mode == 'Prep':   # raises the scepter, energy gathers in the orb
        a = [-.8, -1.6, -2.3, -2.7][f]
        R['shoulderR'][0] = a; R['elbowR'][0] = -.1; R['handR'][0] = -a * .85; R['torso'][0] = -.06 - .03 * f; R['head'][0] = -.12 - .03 * f
        R['shoulderL'][0] = -.5 - .2 * f; R['shoulderL'][1] = -.6; R['elbowL'][0] = -.3; billow = .35 + .25 * f; sway = -.1
        orb = [1.15, 1.35, 1.55, 1.75][f]
    elif mode == 'Cast':   # the scepter sweeps down and forward: the Royal Tide pulse
        a = [-2.8, -1.9, -1.2, -1.0][f]; h = [2.3, 1.1, .3, .1][f]
        R['shoulderR'][0] = a; R['handR'][0] = h; R['torso'][0] = [-.08, .1, .16, .14][f]; R['head'][0] = .05
        R['shoulderL'][0] = [-1.2, -1.4, -1.0, -.8][f]; R['shoulderL'][1] = [-.9, -1.1, -1.0, -.8][f]; R['elbowL'][0] = -.1
        hz = -.03; billow = [1.2, 1.4, 1.1, .8][f]; sway = [.2, -.2, .1, 0][f]; orb = [1.9, 1.6, 1.35, 1.15][f]
    elif mode == 'Recover':
        t = (f + 1) / 4.0; R['shoulderR'][0] = -1.0 * (1 - t) - .2 * t; R['torso'][0] = .14 * (1 - t); R['shoulderL'][0] = -.8 * (1 - t) - .15 * t
        billow = .7 * (1 - t) + .2; orb = 1.15 * (1 - t) + t
    elif mode == 'Hit':
        k = [1.0, .7, .35, .1][f]
        R['torso'][0] = -.28 * k; R['head'][0] = -.3 * k; R['shoulderR'][0] = -.2 + .25 * k; R['shoulderL'][0] = -.15 + .3 * k; R['shoulderL'][1] = -.12 - .4 * k
        hz = -.015 * k; billow = .5 * k; sway = .35 * k
    elif mode == 'Death':  # the sovereign sinks: knees fold inside the gown, the veil collapses, the orb fades
        hz = [-.04, -.3, -.52, -.7][f]; R['torso'][0] = [-.2, .3, .65, .95][f]; R['head'][0] = [-.3, .25, .4, .3][f]
        R['gown'][0] = [0, .1, .2, .25][f]; R['veil'][0] = [0, -.15, -.3, -.4][f]
        R['shoulderR'][0] = [.2, -.3, .1, .4][f]; R['handR'][0] = [0, .7, 1.3, 1.5][f]; R['handR'][1] = [0, .3, .8, 1.2][f]
        R['shoulderL'][0] = [.3, -.5, -.3, .2][f]; R['shoulderL'][1] = [-.2, -.5, -.6, -.4][f]
        billow = [.6, .4, .1, 0][f]; sway = [.2, .3, .4, .4][f]; orb = [1.2, .7, .3, .05][f]; tilt = [0, 0, .07, .15][f]
    for k in POSE_KEYS: J[k].rotation_euler = R[k]
    J['hips'].location = (0, 0, W['hips'].z + hz)
    J['root'].rotation_euler[0] = tilt
    kb = J['veilobj'].data.shape_keys.key_blocks; kb['Sway'].value = max(-1, min(1, sway)); kb['Billow'].value = max(0, min(1.4, billow))
    J['orb'].scale = (max(.001, orb),) * 3; J['halo'].scale = (max(.001, orb * .9),) * 3; J['halo'].hide_render = orb < 1.12


def render_icon(sc, cam):
    """Royal Armor status icon: a small faceted cyan shell shield, rendered apart from the character."""
    for o in bpy.data.objects:
        if o.type not in ('CAMERA', 'LIGHT'): o.hide_render = True
    coll = bpy.data.collections.new('QueenIcon'); sc.collection.children.link(coll); M = materials()
    n = Vector((0, -math.sin(math.radians(55)), math.cos(math.radians(55)))); c = Vector((0, 0, .7)); rot = (math.radians(55), 0, 0)
    sh = smooth(lathe('IconShell', coll, [(0, .14), (.24, .12), (.38, .06), (.42, 0)], M['plate'], seg=8, a0=math.pi / 8, smooth=False)); sh.rotation_euler = rot; sh.location = c
    torus('IconRim', coll, .42, .028, M['silver'], loc=tuple(c), rot=rot, seg=8, rseg=4)
    star('IconStar', coll, .22, .07, M['cyan'], 4, .04, tuple(c + n * .16), rot)
    cam.data.ortho_scale = 1.3; cam.data.shift_x = 0; cam.data.shift_y = 0; e = math.radians(35)
    cam.location = (0, -30 * math.cos(e), 30 * math.sin(e) + .7); cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 128; sc.render.filepath = str(OUT / 'icon_royal_armor.png'); bpy.ops.render.render(write_still=True)
    for o in list(coll.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(coll)
    for o in bpy.data.objects: o.hide_render = False


def main():
    coll, J = build(); cam = rig_scene(coll); tidal_lights(); OUT.mkdir(parents=True, exist_ok=True); sc = bpy.context.scene
    cam.data.ortho_scale = 3.8   # she stands taller than Jack (crown included)
    only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
    for d, yaw in DIRS.items():
        if only and d not in only: continue
        for m in MODES:
            for f in range(4):
                pose(J, m, f); J['root'].rotation_euler[2] = yaw
                sc.render.filepath = str(OUT / f'{d}_{m}_{f}.png'); bpy.ops.render.render(write_still=True)
    pose(J, 'Prep', 1); J['root'].rotation_euler = (0, 0, -.35)
    cam.data.ortho_scale = 1.6; cam.data.shift_x = 0; cam.data.shift_y = 0; e = math.radians(16)
    cam.location = (0, -30 * math.cos(e), 30 * math.sin(e) + 1.62); cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 384; sc.render.filepath = str(OUT / 'portrait.png'); bpy.ops.render.render(write_still=True)
    pose(J, 'Idle', 0); J['root'].rotation_euler = (0, 0, 0)
    if '--save' in argv:
        path = BLENDER_ROOT / 'Characters' / 'C02_BOSS_QUEEN_001.blend'; path.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    render_icon(sc, cam)
    print('QUEEN RENDER DONE', OUT)


main()
