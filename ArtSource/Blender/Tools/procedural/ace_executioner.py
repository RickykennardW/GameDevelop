"""Procedural source for ACE, THE FROST EXECUTIONER (Chapter 4 boss, Frostvoid), user request 2026-12-10.

    blender -b --factory-startup --python ace_executioner.py -- --out <dir> [--quick] [--save] [--only Down,Right]

An ancient celestial executioner, deliberately unlike Jack (striding knight), Queen (gliding gown) and King (colossal,
root-bound): tall and lean, a narrow waist under long tapered plates of blackened silver and deep navy frosted steel, thin
white engravings and cold veins, pale ice-crystal growths along the pauldrons and forearms, a glowing ice chest core in a
spade-shaped frame, a dark silver executioner's mask with narrow ice-blue eyes, a crown of sharp frozen crystal spires on a
dark metal frame with a spade jewel, a long torn navy cape whose hem turns to translucent ice, and a ceremonial glaive: a
long dark shaft, a crescent guard ring and a crystalline blade with a blue-white core.
Shares the camera, lights and pivot of jack_vanguard.py (orthographic 35 degrees above the ground, the existing enemy view).

Renders (transparent PNG, Cycles):
    <out>/<Dir>_<Mode>_<frame>.png   Dir = Down Up Left Right, 11 modes (see MODES), 4 frames
    <out>/portrait.png               upper-body portrait (boss bar, Monster Index)
    <out>/IceShard_<f>.png           falling ice shard, 4 variants (256 px): Hailstorm (small) and Ice Rain (large)
    <out>/IceShell_<f>.png           ice shell around a tower base, crack stages 0 (intact) .. 3 (about to shatter) (256 px)
Cell 320x320, ground pivot at (0.5, 0.74). --save writes ArtSource/Blender/Characters/C04_BOSS_ACE_001.blend.
tools/build-ace.py composes the atlases.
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
MODES = ['Idle', 'Move', 'Attack', 'Ready', 'HailPrep', 'HailCast', 'RainPrep', 'RainCast', 'Recover', 'Hit', 'Death']
W = {}

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(argv[argv.index('--out') + 1]) if '--out' in argv else BLENDER_ROOT / 'Renders' / 'Ace'
_ns['QUICK'] = '--quick' in argv


def smooth(o, levels=1):
    m = o.modifiers.new('Sub', 'SUBSURF'); m.levels = levels; m.render_levels = levels
    for p in getattr(o.data, 'polygons', []): p.use_smooth = True
    return o


def ice_material(name, tint=(.3, .55, .9), alpha=.5, emit=.18):
    """Glacial crystal: pale frosted blue, slightly emissive at the core, partly see-through (mixed with a transparent BSDF,
    so the film keeps a real alpha against the transparent background)."""
    nb = NB(name); n = nb.noise(22, 6).outputs['Fac']
    col = nb.mixc(nb.mrange(n, .3, .75), tint, tuple(min(1, c * .6 + .25) for c in tint))
    m = nb.bsdf(col, nb.mrange(n, .3, .7, .04, .18), 0.0, nb.bump(n, .25, .004), (.3, .65, 1.0), emit, coat=.8)
    t = m.node_tree; princ = [x for x in t.nodes if x.type == 'BSDF_PRINCIPLED'][0]; out = [x for x in t.nodes if x.type == 'OUTPUT_MATERIAL'][0]
    mix = t.nodes.new('ShaderNodeMixShader'); tr = t.nodes.new('ShaderNodeBsdfTransparent'); mix.inputs['Fac'].default_value = alpha
    for l in list(out.inputs['Surface'].links): t.links.remove(l)
    t.links.new(tr.outputs[0], mix.inputs[1]); t.links.new(princ.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], out.inputs['Surface'])
    if hasattr(m, 'blend_method'): m.blend_method = 'BLEND'
    return m


def materials():
    nb = NB('Ace_GlacialPlate'); n = nb.noise(18, 6).outputs['Fac']
    plate = nb.bsdf(nb.mixc(nb.mrange(n, .35, .7), (.03, .04, .075), (.1, .12, .2)), nb.mrange(n, .3, .7, .18, .3), .7, nb.bump(n, .08, .003), coat=.9)
    nb = NB('Ace_Frost'); f = nb.noise(90, 4).outputs['Fac']
    frost = nb.bsdf(nb.mixc(nb.mrange(f, .35, .7), (.28, .38, .52), (.6, .7, .84)), .7, 0.0, nb.bump(f, .3, .004), sheen=.2)
    nb = NB('Ace_Cape'); c = nb.noise(50, 3).outputs['Fac']
    cape = nb.bsdf(nb.mixc(nb.mrange(c, .3, .7), (.025, .03, .08), (.08, .08, .2)), .75, 0.0, nb.bump(c, .15, .003), sheen=.35)
    nb = NB('Ace_Violet'); v = nb.noise(40, 3).outputs['Fac']
    violet = nb.bsdf(nb.mixc(nb.mrange(v, .3, .7), (.1, .06, .2), (.22, .14, .42)), .7, 0.0, None, sheen=.3)
    return dict(
        plate=plate, frost=frost, cape=cape, violet=violet,
        silver=mat_metal('Ace_BlackSilver', (.3, .32, .36), .26, 1.0, .35),
        dark=mat_metal('Ace_DarkSteel', (.05, .055, .07), .3, 1.0, .3),
        under=NB('Ace_Undersuit').bsdf((.012, .014, .025), .8),
        ice=ice_material('Ace_Ice'),
        edge=ice_material('Ace_CapeIce', (.35, .6, .9), .6, .1),
        core=NB('Ace_Core').bsdf((.2, .55, 1.0), .2, 0.0, None, (.2, .6, 1.0), 1.5),
        cyan=NB('Ace_Cyan').bsdf((.25, .7, 1.0), .3, 0.0, None, (.2, .7, 1.0), 1.6),
        etch=NB('Ace_Etch').bsdf((.55, .62, .72), .4, 0.0, None, (.55, .7, .9), .15),
        eye=NB('Ace_Eye').bsdf((.7, .95, 1.0), .3, 0.0, None, (.5, .9, 1.0), 7.0),
    )


def cape_mesh(name, coll, mat, seed=11, W_=.86, L=1.7, top=1.84, back=.2):
    """Long torn cape, sharp tongues at the hem (the frozen edge is a separate strip); shape keys Sway and Billow."""
    rng = random.Random(seed); cols, rows = 16, 12
    tear = [L * (.62 + .38 * rng.random()) if k % 2 else L * (.88 + .12 * rng.random()) for k in range(cols + 1)]
    def P(i, j, sway=0.0, billow=0.0):
        u = i / cols - .5; v = j / rows; w = W_ * (.8 + .55 * v); x = u * w + sway * .28 * v * v
        y = back + .1 * (1 - math.cos(u * math.pi)) + .04 * math.sin(u * 9 * math.pi) * v + .08 * v + billow * .55 * v * v
        return (x, y, top - tear[i] * v + billow * .25 * v * v)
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


def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    coll = bpy.data.collections.new('C04_BOSS_ACE_001'); bpy.context.scene.collection.children.link(coll)
    M = materials(); J = {}; rng = random.Random(4)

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
    def shard(name, base, axis, L, r, mat=None, seed=0): return crystal(name, coll, base, axis, L, r, mat or M['ice'], 4, random.Random(seed))
    joint('root', (0, 0, 0)); joint('hips', (0, 0, 1.12), 'root'); joint('torso', (0, 0, 1.18), 'hips'); joint('head', (0, 0, 1.98), 'torso')
    joint('cape', (0, .2, 1.84), 'torso')
    for s, side in ((-1, 'R'), (1, 'L')):
        joint('shoulder' + side, (.42 * s, 0, 1.82), 'torso'); joint('elbow' + side, (.47 * s, -.02, 1.44), 'shoulder' + side)
        joint('hand' + side, (.5 * s, -.08, 1.1), 'elbow' + side)
        joint('thigh' + side, (.15 * s, 0, 1.1), 'hips'); joint('knee' + side, (.16 * s, -.03, .58), 'thigh' + side)
    # legs: long tapered greaves of navy frosted steel, silver knee cops with ice spurs, pointed sabatons
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .16 * s
        attach(block('Thigh' + side, coll, (.17, .18, .5), M['under'], (x, 0, .86)), 'thigh' + side)
        attach(faceted('Cuisse' + side, coll, [(0, .62), (.1, .64), (.115, .86), (.1, 1.06), (0, 1.08)], M['plate'], 7, .9, (x, -.01, 0)), 'thigh' + side)
        attach(faceted('KneeCop' + side, coll, [(0, .5), (.08, .52), (.09, .6), (0, .64)], M['silver'], 6, .8, (x, -.08, 0)), 'knee' + side)
        attach(shard('KneeSpur' + side, (x, -.14, .6), (0, -.6, 1), .16, .025, seed=3), 'knee' + side)
        attach(faceted('Greave' + side, coll, [(0, .06), (.09, .07), (.1, .2), (.095, .38), (.08, .52), (0, .54)], M['plate'], 7, .92, (x, 0, 0)), 'knee' + side)
        attach(tube('GreaveEtch' + side, coll, [(x - .05, -.085, .18), (x, -.1, .34), (x + .05, -.085, .18)], .004, M['etch']), 'knee' + side)
        attach(crystal('Sabaton' + side, coll, (x, .02, .04), (0, -1, -.05), .36, .07, M['dark'], 4, random.Random(5)), 'knee' + side)
    # hips: long split tassets falling like blades, a spade-tipped navy tabard
    for k in range(6):
        a = math.pi * (.15 + .7 * k / 5) + math.pi
        p = faceted('Tasset%d' % k, coll, [(0, 1.16), (.07, 1.14), (.08, .9), (.05, .66), (0, .6)], M['plate'], 4, .4, (math.cos(a) * .27, math.sin(a) * .22, 0))
        p.rotation_euler = (0, 0, a + math.pi / 2); attach(p, 'hips')
    attach(torus('Belt', coll, .26, .026, M['silver'], loc=(0, 0, 1.16), seg=9, rseg=5), 'hips').scale = (1, .8, 1)
    tab = blade_shape('Tabard', coll, [(-.11, 1.14), (.11, 1.14), (.1, .6), (.16, .46), (0, .26), (-.16, .46), (-.1, .6)], .015, M['cape']); tab.location = (0, -.27, 0); attach(tab, 'hips')
    attach(tube('TabardEtch', coll, [(0, -.29, 1.1), (0, -.29, .72), (-.08, -.29, .52), (0, -.29, .36), (.08, -.29, .52), (0, -.29, .72)], .005, M['etch']), 'hips')
    # torso: narrow waisted cuirass, ribbed silver plackart, glowing ice core in a spade frame, cold veins and white engraving
    attach(faceted('Cuirass', coll, [(0, 1.1), (.22, 1.12), (.25, 1.28), (.34, 1.52), (.38, 1.7), (.32, 1.84), (.16, 1.92), (0, 1.93)], M['plate'], 9, .72), 'torso')
    for k in range(4): attach(torus('Rib%d' % k, coll, .2 + .02 * k, .012, M['silver'], loc=(0, -.02, 1.2 + .06 * k), seg=9, rseg=4), 'torso').scale = (1, .75, 1)
    frame = blade_shape('SpadeFrame', coll, [(0, 1.74), (.12, 1.6), (.1, 1.5), (.03, 1.48), (.05, 1.4), (-.05, 1.4), (-.03, 1.48), (-.1, 1.5), (-.12, 1.6)], .03, M['silver'])
    frame.location = (0, -.27, 0); attach(frame, 'torso')
    core = crystal('ChestCore', coll, (0, -.3, 1.6), (0, -1, 0), .12, .065, M['core'], 4, random.Random(1)); attach(core, 'torso')
    for s in (-1, 1):
        attach(tube('Etch%d' % s, coll, [(.05 * s, -.29, 1.36), (.18 * s, -.26, 1.42), (.28 * s, -.2, 1.58), (.3 * s, -.15, 1.76)], .004, M['etch']), 'torso')
        attach(tube('Vein%d' % s, coll, [(.08 * s, -.28, 1.66), (.17 * s, -.25, 1.74), (.24 * s, -.2, 1.84)], .004, M['cyan']), 'torso')
        for k in range(3): attach(shard('ChestFrost%d%d' % (s, k), (.26 * s, -.17, 1.3 + .12 * k), (s * .9, -.5, .4), .1 - .02 * k, .02, seed=10 + k), 'torso')
    attach(faceted('Gorget', coll, [(.15, 1.86), (.2, 1.9), (.19, 2.0), (.11, 2.03)], M['silver'], 9, .9), 'torso')
    # pauldrons: tall, swept-back blades of plate with rows of ice spikes rising from them
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .44 * s; sh = 'shoulder' + side
        for k in range(3):
            r = .2 - .035 * k; z = 1.9 - .08 * k
            p = smooth(lathe('Pauldron%s%d' % (side, k), coll, [(0, .09), (r * .7, .07), (r, .02), (r * 1.05, -.03)], M['plate'], seg=8)); p.location = (x + .025 * s * k, .02, z); p.rotation_euler = (0, .55 * s, 0); attach(p, sh)
            attach(torus('PauldronTrim%s%d' % (side, k), coll, r * 1.02, .008, M['silver'], loc=(x + .025 * s * k, .02, z - .025), rot=(0, .55 * s, 0), seg=8, rseg=4), sh)
        for k, (dx, dz, ax, L) in enumerate(((.02, .12, (.25 * s, .3, 1), .46), (.1, .08, (.6 * s, .35, 1), .38), (.17, .02, (.95 * s, .3, .55), .3), (-.06, .1, (0, .7, 1), .32), (.14, .1, (.5 * s, -.2, .9), .22))):
            attach(shard('IceSpike%s%d' % (side, k), (x + dx * s, .03, 1.9 + dz), ax, L, .04 - .004 * k, seed=40 + k), sh)
        attach(tube('UpperArm' + side, coll, [(x, 0, 1.74), (.47 * s, -.02, 1.44)], .065, M['under']), sh)
        attach(faceted('Rerebrace' + side, coll, [(0, 0), (.075, .01), (.08, .2), (0, .22)], M['plate'], 6, 1.0, (.46 * s, -.01, 1.48)), sh)
        attach(faceted('Vambrace' + side, coll, [(0, 0), (.07, .01), (.085, .16), (.07, .32), (0, .33)], M['plate'], 6, 1.0, (.49 * s, -.05, 1.1)), 'elbow' + side)
        for k in range(2): attach(shard('ArmIce%s%d' % (side, k), (.53 * s, -.04, 1.2 + .1 * k), (s, .3, .5), .14 - .03 * k, .02, seed=60 + k), 'elbow' + side)
        attach(crystal('Couter' + side, coll, (.47 * s, .02, 1.44), (0, .8, -.3), .16, .04, M['silver'], 4, random.Random(70)), 'elbow' + side)
        attach(block('Gauntlet' + side, coll, (.1, .11, .13), M['dark'], (.5 * s, -.08, 1.07)), 'hand' + side)
        for k in range(3): attach(crystal('Talon%s%d' % (side, k), coll, (.5 * s + (k - 1) * .03, -.12, 1.02), (0, -.4, -1), .08, .012, M['silver'], 4, random.Random(k)), 'hand' + side)
    # head: narrow helm, dark silver executioner's mask, narrow ice eyes, frost on the brow
    attach(faceted('Helm', coll, [(0, 1.95), (.12, 1.96), (.15, 2.07), (.14, 2.2), (.09, 2.27), (0, 2.29)], M['dark'], 7, .95), 'head')
    attach(faceted('Mask', coll, [(0, 1.97), (.1, 1.99), (.125, 2.08), (.115, 2.18), (0, 2.21)], M['silver'], 6, .6, (0, -.1, 0)), 'head')
    attach(crystal('MaskRidge', coll, (0, -.18, 2.04), (0, -.15, 1), .16, .015, M['silver'], 4, random.Random(2)), 'head')
    for s in (-1, 1):
        attach(block('Eye%d' % s, coll, (.06, .018, .016), M['eye'], (.048 * s, -.18, 2.12), (0, .3 * s, .22 * s), bevel=.003), 'head')
        attach(tube('MaskEtch%d' % s, coll, [(.03 * s, -.18, 2.07), (.08 * s, -.16, 2.03), (.1 * s, -.13, 1.99)], .003, M['etch']), 'head')
        attach(shard('Cheek%d' % s, (.12 * s, -.08, 2.04), (s, -.3, -.4), .1, .016, seed=80), 'head')
    # crown: a dark metal frame from which sharp frozen crystal spires rise, a pale spade jewel at the front
    attach(torus('CrownFrame', coll, .15, .018, M['dark'], loc=(0, 0, 2.24), seg=9, rseg=5), 'head')
    attach(torus('CrownTrim', coll, .152, .006, M['silver'], loc=(0, 0, 2.27), seg=9, rseg=4), 'head')
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * .5; h = (.5, .4, .32, .24, .18)[abs(k - 4)]
        bx, by = math.cos(a) * .15, math.sin(a) * .135
        attach(crystal('CrownBlade%d' % k, coll, (bx, by, 2.25), (math.cos(a) * .25, math.sin(a) * .25, 1), h * .55, .026, M['dark'], 4, random.Random(90 + k)), 'head')
        attach(shard('CrownIce%d' % k, (bx * 1.02, by * 1.02, 2.27 + h * .3), (math.cos(a) * .3, math.sin(a) * .3, 1), h, .028, seed=100 + k), 'head')
    jewel = blade_shape('CrownSpade', coll, [(0, .1), (.05, .03), (.02, 0), (.025, -.04), (-.025, -.04), (-.02, 0), (-.05, .03)], .012, M['cyan'])
    jewel.location = (0, -.16, 2.28); attach(jewel, 'head')
    # cape: long torn navy cape; its hem turns to translucent ice; ice fragments hang at the tips
    c, tear, P = cape_mesh('Cape', coll, M['cape']); attach(c, 'cape'); J['capeobj'] = c
    for k in range(0, 17, 2):
        tip = Vector(P(k, 12)); attach(shard('CapeIce%d' % k, tuple(tip + Vector((0, .03, .14))), (0, .2, -1), .1 + .04 * rng.random(), .02, M['edge'], 120 + k), 'cape')
    for k in range(3): attach(faceted('Mantle%d' % k, coll, [(0, 1.9), (.3 - .04 * k, 1.86), (.34 - .04 * k, 1.78), (.2, 1.74)], M['violet'], 9, .7, (0, .04 + .02 * k, -.04 * k)), 'cape')
    # glaive (right hand): long dark shaft with silver bands, a crescent guard ring with a blue-white core, a crystalline blade
    hx, hy, hz = -.5, -.12, 1.07; g = []
    g.append(tube('GlaiveShaft', coll, [(hx, hy, hz - 1.0), (hx, hy, hz + 1.25)], .022, M['dark']))
    for k, z in enumerate((-.95, -.3, .4, 1.05)): g.append(torus('GlaiveBand%d' % k, coll, .03, .009, M['silver'], loc=(hx, hy, hz + z), seg=8, rseg=4))
    g.append(crystal('GlaiveButt', coll, (hx, hy, hz - 1.0), (0, 0, -1), .14, .03, M['silver'], 4, random.Random(130)))
    ring = torus('GlaiveRing', coll, .16, .016, M['silver'], a0=-.2, arc=TAU - 1.0, loc=(hx, hy, hz + 1.42), rot=(math.pi / 2, 0, 0), seg=28, rseg=5); g.append(ring)
    for s in (-1, 1): g.append(crystal('GlaiveHook%d' % s, coll, (hx + .16 * s, hy, hz + 1.42), (s, 0, .6), .16, .02, M['silver'], 4, random.Random(131)))
    gem = sphere('GlaiveCore', coll, .05, M['core'], (hx, hy, hz + 1.42), seg=12, ring=8); g.append(gem)
    g.append(crystal('GlaiveBlade', coll, (hx, hy, hz + 1.5), (0, 0, 1), .72, .07, M['ice'], 4, random.Random(132)))
    g.append(crystal('GlaiveEdge', coll, (hx, hy, hz + 1.52), (0, 0, 1), .62, .03, M['cyan'], 4, random.Random(133)))
    for s in (-1, 1): g.append(crystal('GlaiveWing%d' % s, coll, (hx, hy, hz + 1.55), (s * .7, 0, 1), .26, .03, M['ice'], 4, random.Random(134 + s)))
    aura = torus('GlaiveAura', coll, .22, .008, M['cyan'], loc=(hx, hy, hz + 1.42), rot=(math.pi / 2, 0, 0), seg=28, rseg=4); g.append(aura); J['aura'] = aura
    for o in g: attach(o, 'handR')
    J['gem'] = gem; J['chest'] = core
    bpy.context.view_layer.update()
    return coll, J


POSE_KEYS = ['hips', 'torso', 'head', 'shoulderR', 'elbowR', 'handR', 'shoulderL', 'elbowL', 'handL', 'thighR', 'kneeR', 'thighL', 'kneeL', 'cape']


def pose(J, mode, f):
    p = f / 4.0; s, c = math.sin(TAU * p), math.cos(TAU * p)
    R = {k: [0.0, 0.0, 0.0] for k in POSE_KEYS}; hz = 0.0; sway = billow = 0.0; glow = 1.0; tilt = 0.0
    R['shoulderR'][1] = .05; R['shoulderL'][1] = -.08; R['shoulderR'][0] = -.1; R['elbowR'][0] = -.15   # glaive held upright
    if mode == 'Idle':   # still and patient; the cape and the ice hem stir
        hz = .01 * (1 - c) * .5; R['torso'][0] = .01 * s; R['head'][0] = -.015 * s; sway = .18 * s; billow = .1 + .05 * c
    elif mode == 'Move':   # a measured, gliding stride
        R['thighR'][0] = -.32 * c; R['thighL'][0] = .32 * c
        R['kneeR'][0] = .1 + .4 * max(0.0, s); R['kneeL'][0] = .1 + .4 * max(0.0, -s)
        hz = -.03 + .02 * abs(s); R['torso'][0] = .06; R['shoulderL'][0] = -.22 * c; R['elbowL'][0] = -.25
        R['shoulderR'][0] = -.1 + .05 * c; sway = .22 * c; billow = .5 + .1 * s
    elif mode == 'Attack':   # a fast horizontal glaive sweep
        a = [-1.3, -1.55, -1.35, -.7][f]; yaw = [1.0, .2, -.8, -1.0][f]
        R['shoulderR'][0] = a; R['shoulderR'][2] = yaw; R['elbowR'][0] = -.2; R['torso'][2] = [.4, .05, -.4, -.35][f]
        R['shoulderL'][0] = -.6; R['shoulderL'][1] = -.6; R['thighR'][0] = -.25; R['thighL'][0] = .3; R['kneeL'][0] = .25
        hz = -.04; billow = [.3, .7, 1.0, .8][f]; sway = [-.5, 0, .5, .4][f]; glow = 1.5
    elif mode == 'Ready':    # weapon preparation: the glaive levelled two-handed toward the enemy line
        R['shoulderR'][0] = -1.1 - .05 * s; R['shoulderR'][2] = .5; R['elbowR'][0] = -.5; R['handR'][1] = 1.2
        R['shoulderL'][0] = -1.0; R['shoulderL'][2] = -.6; R['elbowL'][0] = -.7; R['torso'][2] = .2; R['torso'][0] = .08
        R['thighR'][0] = -.25; R['kneeR'][0] = .3; R['thighL'][0] = .25; R['kneeL'][0] = .3; hz = -.05; billow = .35; glow = 1.3
    elif mode == 'HailPrep':  # the glaive drawn back and up, cold energy gathers at the core
        a = [-1.0, -1.6, -2.1, -2.4][f]
        R['shoulderR'][0] = a; R['shoulderR'][2] = .25; R['handR'][0] = -a * .2; R['torso'][0] = -.04 - .03 * f; R['head'][0] = -.08 - .03 * f
        R['shoulderL'][0] = -.9 - .2 * f; R['shoulderL'][1] = -.8; R['elbowL'][0] = -.2; R['handL'][1] = -.6
        R['thighR'][0] = -.12; R['thighL'][0] = .14; R['kneeL'][0] = .15; hz = -.02 * f / 3; billow = .3 + .2 * f; sway = -.15
        glow = [1.4, 1.8, 2.2, 2.6][f]
    elif mode == 'HailCast':  # thrusts the glaive forward and up, left hand spread: the storm falls
        R['shoulderR'][0] = -1.9 - .08 * s; R['shoulderR'][2] = -.2; R['handR'][0] = .4; R['torso'][0] = .14
        R['shoulderL'][0] = -1.4; R['shoulderL'][1] = -1.2; R['handL'][0] = -.4
        R['thighR'][0] = -.4; R['kneeR'][0] = .45; R['thighL'][0] = .35; R['kneeL'][0] = .4; hz = -.07; billow = .9 + .2 * s; sway = .25 * c
        glow = 2.4 + .3 * s
    elif mode == 'RainPrep':  # the glaive lifted straight to the sky with both hands, head raised
        a = [-1.4, -1.65, -1.85, -1.95][f]   # the hand counter-rotates so the blade stays up, leaning toward the viewer to stay in frame
        R['shoulderR'][0] = a; R['shoulderR'][1] = .25; R['handR'][0] = -a - .7; R['handR'][1] = .2
        R['shoulderL'][0] = a - .5; R['shoulderL'][1] = -.45; R['elbowL'][0] = -.3
        R['torso'][0] = -.08 - .03 * f; R['head'][0] = -.2 - .08 * f; hz = .01 * f; billow = .4 + .25 * f; sway = .1 * s
        glow = [1.6, 2.1, 2.6, 3.0][f]
    elif mode == 'RainCast':  # drives the glaive butt into the ice, one knee down, the sky answers
        R['shoulderR'][0] = -.9; R['handR'][0] = .7; R['torso'][0] = .3 + .02 * s; R['head'][0] = -.35
        R['shoulderL'][0] = -2.8 - .08 * s; R['shoulderL'][1] = -.4; R['elbowL'][0] = -.2; R['handL'][0] = -.5
        R['thighR'][0] = -1.0; R['kneeR'][0] = 1.4; R['thighL'][0] = .45; R['kneeL'][0] = 1.2; hz = -.3; billow = 1.0 + .2 * s; sway = .2 * c
        glow = 2.9 + .3 * s
    elif mode == 'Recover':
        t = (f + 1) / 4.0; R['shoulderR'][0] = -.9 * (1 - t) - .1 * t; R['handR'][0] = .7 * (1 - t); R['torso'][0] = .25 * (1 - t)
        R['shoulderL'][0] = -2.2 * (1 - t); R['thighR'][0] = -.6 * (1 - t); R['thighL'][0] = .35 * (1 - t); R['kneeR'][0] = .8 * (1 - t); R['kneeL'][0] = .6 * (1 - t)
        hz = -.18 * (1 - t); billow = .7 * (1 - t) + .15; glow = 2.0 * (1 - t) + t
    elif mode == 'Hit':
        k = [1.0, .7, .35, .1][f]
        R['torso'][0] = -.2 * k; R['head'][0] = -.2 * k; R['shoulderR'][0] = -.1 + .2 * k; R['shoulderL'][0] = .25 * k; R['shoulderL'][1] = -.1 - .3 * k
        R['thighR'][0] = .1 * k; hz = -.012 * k; billow = .4 * k; sway = .25 * k
    elif mode == 'Death':    # sinks to his knees leaning on the glaive, then falls; the light drains
        hz = [-.05, -.4, -.62, -.85][f]
        R['torso'][0] = [-.2, .35, .7, 1.0][f]; R['head'][0] = [-.3, .3, .45, .3][f]; R['cape'][0] = [0, -.3, -.7, -1.0][f]
        R['thighR'][0] = [.1, -1.2, -1.35, -1.5][f]; R['kneeR'][0] = [0, 1.45, 1.8, 2.0][f]
        R['thighL'][0] = [-.05, .25, .1, -.3][f]; R['kneeL'][0] = [0, 1.55, 1.9, 2.1][f]
        R['shoulderR'][0] = [.3, -.4, .1, .5][f]; R['handR'][0] = [0, .6, 1.3, 1.5][f]; R['handR'][1] = [0, .3, .8, 1.2][f]
        R['shoulderL'][0] = [.3, -.4, -.2, .3][f]; R['shoulderL'][1] = [-.2, -.5, -.6, -.4][f]
        billow = [.5, .3, .1, 0][f]; sway = [.2, .3, .4, .4][f]; glow = [1.0, .6, .25, .05][f]; tilt = [0, 0, .08, .18][f]
    for k in POSE_KEYS: J[k].rotation_euler = R[k]
    J['hips'].location = (0, 0, W['hips'].z + hz)
    J['root'].rotation_euler[0] = tilt
    kb = J['capeobj'].data.shape_keys.key_blocks; kb['Sway'].value = max(-1, min(1, sway)); kb['Billow'].value = max(0, min(1.3, billow))
    for key in ('gem', 'chest'): J[key].scale = (max(.05, .7 + .3 * glow),) * 3
    J['aura'].scale = (max(.001, glow * .7),) * 3; J['aura'].hide_render = glow < 2.2


def render_ice(sc, cam):
    """Modular ice sprites, rendered apart from the character at the enemy camera: falling shards (4 variants) and the shell
    that encases a frozen tower in four crack stages. The runtime places, scales, rotates and animates them."""
    for o in bpy.data.objects:
        if o.type not in ('CAMERA', 'LIGHT'): o.hide_render = True
    coll = bpy.data.collections.new('AceIce'); sc.collection.children.link(coll); M = materials()
    cam.data.ortho_scale = 2.4; cam.data.shift_x = 0; cam.data.shift_y = .12; e = math.radians(35)
    cam.location = (0, -30 * math.cos(e), 30 * math.sin(e)); cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 256
    def clear():
        for o in list(coll.objects): bpy.data.objects.remove(o, do_unlink=True)
    for f in range(4):   # a falling shard: a long crystal pointing down with a few splinters, centred in the cell
        clear(); rng = random.Random(10 + f)
        crystal('Shard', coll, (0, 0, 1.55), (rng.uniform(-.1, .1), 0, -1), 1.1 + .15 * f, .11 + .02 * (f % 2), M['ice'], 5, rng)
        crystal('ShardCore', coll, (0, -.02, 1.5), (0, 0, -1), .8 + .1 * f, .04, M['cyan'], 4, rng)
        for k in range(2 + f % 2):
            a = rng.uniform(0, TAU); crystal('Splinter%d' % k, coll, (math.cos(a) * .06, math.sin(a) * .05, 1.4 - .2 * k), (math.cos(a) * .5, math.sin(a) * .4, -1), .35, .04, M['ice'], 4, rng)
        sc.render.filepath = str(OUT / f'IceShard_{f}.png'); bpy.ops.render.render(write_still=True)
    for f in range(4):   # ice shell around a tower base: a ring of tall glacial spires and a frost ground disc; cracks grow per stage
        clear(); rng = random.Random(3)
        disc = lathe('Frost', coll, [(.5, .0), (.85, .0), (.9, .02), (.52, .03)], M['frost'], seg=40); disc.scale = (1, .9, 1)   # a frost ring; the tower base stays visible
        for k in range(11):
            a = TAU * k / 11 + rng.uniform(-.1, .1); r = .62 + .06 * (k % 2); h = (.75 + .45 * rng.random()) * (1 - .25 * (f == 3 and k % 3 == 0))
            lean = (math.cos(a) * .25, math.sin(a) * .25, 1)
            if f == 3 and k % 3 == 0: lean = (math.cos(a) * .9, math.sin(a) * .9, .6)   # about to shatter: spires splay outward
            crystal('Spire%d' % k, coll, (math.cos(a) * r, math.sin(a) * r * .9, 0), lean, h, .12 + .04 * rng.random(), M['ice'], 5, rng)
            if k % 2 == 0: crystal('Shoot%d' % k, coll, (math.cos(a) * (r + .14), math.sin(a) * (r + .14) * .9, 0), (math.cos(a) * .7, math.sin(a) * .7, 1), .35, .06, M['ice'], 4, rng)
            for q in range(f * 2):   # dark fracture lines across the front spires
                if math.sin(a) > -.1: continue
                z0 = rng.uniform(.1, h * .8); tube('Crack%d_%d' % (k, q), coll, [(math.cos(a) * (r - .02), math.sin(a) * r * .9 - .1, z0), (math.cos(a + .08) * (r - .02), math.sin(a + .08) * r * .9 - .1, z0 + .14), (math.cos(a - .04) * (r - .02), math.sin(a - .04) * r * .9 - .1, z0 + .26)], .009, M['dark'])
        sc.render.filepath = str(OUT / f'IceShell_{f}.png'); bpy.ops.render.render(write_still=True)
    clear(); bpy.data.collections.remove(coll)
    for o in bpy.data.objects: o.hide_render = False


def frost_lights():
    """Frostvoid light: cool white key, pale blue bounce from the snow, cyan rim."""
    for o in bpy.data.objects:
        if o.type != 'LIGHT': continue
        if o.name.endswith('Bounce'): o.data.color = (.55, .72, 1.0); o.data.energy = 1.0
        elif o.name.endswith('Fill'): o.data.color = (.8, .88, 1.0); o.data.energy = 1.5
        elif o.name.endswith('Rim'): o.data.color = (.45, .85, 1.0); o.data.energy = 3.8
        elif o.name.endswith('Key'): o.data.color = (.92, .96, 1.0); o.data.energy = 5.0


def main():
    coll, J = build(); cam = rig_scene(coll); frost_lights(); OUT.mkdir(parents=True, exist_ok=True); sc = bpy.context.scene
    cam.data.ortho_scale = 4.4   # tall: crown spires and glaive tip included
    only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
    modes = argv[argv.index('--modes') + 1].split(',') if '--modes' in argv else MODES
    for d, yaw in DIRS.items():
        if only and d not in only: continue
        for m in modes:
            for f in range(4):
                pose(J, m, f); J['root'].rotation_euler[2] = yaw
                sc.render.filepath = str(OUT / f'{d}_{m}_{f}.png'); bpy.ops.render.render(write_still=True)
    pose(J, 'HailPrep', 1); J['root'].rotation_euler = (0, 0, -.35)
    cam.data.ortho_scale = 1.9; cam.data.shift_x = 0; cam.data.shift_y = 0; e = math.radians(16)
    cam.location = (0, -30 * math.cos(e), 30 * math.sin(e) + 1.98); cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 384; sc.render.filepath = str(OUT / 'portrait.png'); bpy.ops.render.render(write_still=True)
    pose(J, 'Idle', 0); J['root'].rotation_euler = (0, 0, 0)
    if '--save' in argv:
        path = BLENDER_ROOT / 'Characters' / 'C04_BOSS_ACE_001.blend'; path.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    if '--noice' not in argv: render_ice(sc, cam)
    print('ACE RENDER DONE', OUT)


main()
