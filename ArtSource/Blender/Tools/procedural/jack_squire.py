"""Procedural source for the VANGUARD SQUIRE, the troop only Jack summons (Chapter 1 boss mob), user request 2026-12-10.

    blender -b --factory-startup --python jack_squire.py -- --out <dir> [--quick] [--save]

Jack's own soldier, not one of the regular mobs: a lean card-soldier in Jack's obsidian and crimson-bronze, with a tall
playing-card kite shield (crimson face, gold border, glowing diamond suit), a half helm with a single crimson visor slit and
a swept obsidian crest, a short ember-tipped pike and a crimson tabard. Shares materials and lights with jack_vanguard.py.

Renders (transparent PNG, Cycles, same camera, lights and pivot as Jack so both sit on the road the same way):
    <out>/<Dir>_<Mode>_<frame>.png   Dir = Down Up Left Right, Mode = Idle Move Hit Death, 4 frames
    <out>/portrait.png               upper-body portrait (Monster Index)
Cell 320x320, ground pivot at (0.5, 0.74). --save writes ArtSource/Blender/Characters/C01_MOB_JACK_SQUIRE_001.blend.
tools/build-jack-squire.py composes the atlases.
"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
_src = (HERE / 'jack_vanguard.py').read_text(encoding='utf-8')
_ns = {'__file__': str(HERE / 'jack_vanguard.py'), '__name__': 'jack_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'jack_vanguard.py'), 'exec'), _ns)   # helpers only, no render
NB, lathe, torus, tube, star, crystal, sphere, block = (_ns[k] for k in ('NB', 'lathe', 'torus', 'tube', 'star', 'crystal', 'sphere', 'block'))
faceted, blade_shape, jack_materials, rig_scene = _ns['faceted'], _ns['blade_shape'], _ns['materials'], _ns['rig_scene']
mat_metal = _ns['mat_metal']
TAU = math.tau
BLENDER_ROOT = Path(__file__).resolve().parents[2]
DIRS = {'Down': 0.0, 'Right': math.pi / 2, 'Up': math.pi, 'Left': -math.pi / 2}
MODES = ['Idle', 'Move', 'Hit', 'Death']
W = {}

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(argv[argv.index('--out') + 1]) if '--out' in argv else BLENDER_ROOT / 'Renders' / 'JackSquire'
_ns['QUICK'] = '--quick' in argv


def materials():
    M = jack_materials()
    nb = NB('Squire_CardFace'); n = nb.noise(40, 3).outputs['Fac']
    M['card'] = nb.bsdf(nb.mixc(nb.mrange(n, .3, .7), (.32, .02, .04), (.2, .01, .025)), .45, 0.0, nb.bump(n, .06, .002))
    M['ivory'] = NB('Squire_Ivory').bsdf((.78, .7, .58), .5)
    M['ember'] = NB('Squire_Ember').bsdf((1.0, .45, .15), .4, 0.0, None, (1.0, .36, .08), 9.0)
    M['bronze'] = mat_metal('Squire_Bronze', (.42, .2, .1), .38, 1.0, .25)
    return M


def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    coll = bpy.data.collections.new('C01_MOB_JACK_SQUIRE_001'); bpy.context.scene.collection.children.link(coll)
    M = materials(); J = {}

    def joint(name, loc, parent=None):
        e = bpy.data.objects.new('J_' + name, None); coll.objects.link(e); e.empty_display_size = .06
        e.location = loc
        if parent is not None: e.parent = J[parent]; e.location = Vector(loc) - W[parent]
        W[name] = Vector(loc); J[name] = e; return e

    def attach(o, j):
        o.location = Vector(o.location) - W[j]; o.parent = J[j]; return o
    joint('root', (0, 0, 0)); joint('hips', (0, 0, .82), 'root'); joint('torso', (0, 0, .88), 'hips'); joint('head', (0, 0, 1.36), 'torso')
    for s, side in ((-1, 'R'), (1, 'L')):
        joint('shoulder' + side, (.3 * s, 0, 1.26), 'torso'); joint('elbow' + side, (.33 * s, -.02, 1.02), 'shoulder' + side)
        joint('hand' + side, (.34 * s, -.08, .8), 'elbow' + side)
        joint('thigh' + side, (.12 * s, 0, .8), 'hips'); joint('knee' + side, (.12 * s, -.02, .43), 'thigh' + side)
    # legs: slim greaves with bronze knee guards
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .12 * s
        attach(block('Thigh' + side, coll, (.13, .14, .34), M['under'], (x, 0, .62)), 'thigh' + side)
        attach(sphere('Knee' + side, coll, .06, M['bronze'], (x, -.07, .43), seg=8, ring=6), 'knee' + side)
        attach(faceted('Greave' + side, coll, [(0, .05), (.065, .06), (.078, .14), (.075, .28), (.058, .4), (0, .42)], M['obsidian'], 6, .9, (x, 0, 0)), 'knee' + side)
        attach(block('Boot' + side, coll, (.11, .22, .07), M['plate'], (x, -.05, .035)), 'knee' + side)
    # hips: short faulds and a long crimson tabard with a gold hem
    attach(faceted('Faulds', coll, [(.2, .9), (.22, .82), (.27, .7), (.24, .68)], M['obsidian'], 8, .8), 'hips')
    attach(torus('Belt', coll, .21, .022, M['bronze'], loc=(0, 0, .88), seg=8, rseg=6, flat=1.0), 'hips').scale = (1, .8, 1)
    tab = blade_shape('Tabard', coll, [(-.1, .86), (.1, .86), (.1, .46), (0, .38), (-.1, .46)], .016, M['cape']); tab.location = (0, -.22, 0); attach(tab, 'hips')
    attach(tube('TabardHem', coll, [(-.1, -.232, .46), (0, -.232, .38), (.1, -.232, .46)], .008, M['gold']), 'hips')
    # torso: narrow cuirass, card mark, single-plate pauldrons
    attach(faceted('Cuirass', coll, [(0, .82), (.19, .84), (.23, .96), (.27, 1.12), (.25, 1.24), (.12, 1.32), (0, 1.33)], M['obsidian'], 8, .72), 'torso')
    attach(star('ChestSuit', coll, .055, .025, M['energy'], 4, .015, (0, -.21, 1.1), (math.pi / 2, 0, 0)), 'torso')
    attach(faceted('Gorget', coll, [(.12, 1.28), (.15, 1.31), (.13, 1.37), (.08, 1.39)], M['plate'], 8, .9), 'torso')
    for s, side in ((-1, 'R'), (1, 'L')):
        x = .31 * s; sh = 'shoulder' + side
        attach(sphere('Pauldron' + side, coll, .13, M['obsidian'], (x, 0, 1.29), seg=8, ring=6, squash=.7), sh)
        attach(torus('PauldronTrim' + side, coll, .13, .018, M['bronze'], loc=(x, 0, 1.23), seg=8, rseg=5), sh)
        attach(crystal('PauldronFin' + side, coll, (x + .03 * s, 0, 1.33), (.7 * s, .1, .8), .16, .03, M['obsidian'], 4, random.Random(5)), sh)
        attach(tube('UpperArm' + side, coll, [(x, 0, 1.22), (.33 * s, -.02, 1.02)], .05, M['under']), sh)
        attach(faceted('Vambrace' + side, coll, [(0, .0), (.055, .01), (.062, .1), (.05, .2), (0, .21)], M['obsidian'], 6, 1.0, (.34 * s, -.05, .8)), 'elbow' + side)
        attach(block('Gauntlet' + side, coll, (.08, .09, .09), M['plate'], (.34 * s, -.08, .78)), 'hand' + side)
    # head: half helm, visor slit, swept crest (crimson), bronze cheek plates
    attach(faceted('Helm', coll, [(0, 1.36), (.09, 1.37), (.115, 1.44), (.11, 1.54), (.07, 1.6), (0, 1.61)], M['obsidian'], 7, .95), 'head')
    fg = blade_shape('FacePlate', coll, [(-.09, 1.52), (.09, 1.52), (.07, 1.41), (0, 1.37), (-.07, 1.41)], .022, M['plate']); fg.location = (0, -.095, 0); attach(fg, 'head')
    attach(block('Visor', coll, (.13, .012, .012), M['visor'], (0, -.112, 1.485), bevel=.002), 'head')
    for s in (-1, 1): attach(block('Cheek%d' % s, coll, (.02, .08, .09), M['bronze'], (.1 * s, -.04, 1.44)), 'head')
    attach(tube('Crest', coll, [(0, -.07, 1.58), (0, -.02, 1.67), (0, .07, 1.71), (0, .17, 1.66), (0, .24, 1.55)], .03, M['cape']), 'head')
    attach(tube('CrestRidge', coll, [(0, -.07, 1.6), (0, -.02, 1.69), (0, .07, 1.73), (0, .17, 1.68)], .008, M['gold']), 'head')
    # shield (left hand): a tall playing card, crimson face, gold border, glowing diamond suit and corner pips
    sx, sy, sz = .4, -.2, .92
    card = block('Shield', coll, (.34, .04, .5), M['card'], (sx, sy, sz), bevel=.03); attach(card, 'handL')
    bx, bz, by = .15, .23, sy - .022
    attach(tube('ShieldBorder', coll, [(sx - bx, by, sz - bz), (sx + bx, by, sz - bz), (sx + bx, by, sz + bz), (sx - bx, by, sz + bz), (sx - bx, by, sz - bz)], .01, M['gold']), 'handL')
    attach(star('ShieldSuit', coll, .1, .045, M['energy'], 4, .02, (sx, sy - .03, sz), (math.pi / 2, 0, 0)), 'handL')
    for dx, dz in ((-.11, .19), (.11, -.19)):
        attach(star('ShieldPip%d' % (dz > 0), coll, .03, .014, M['ivory'], 4, .01, (sx + dx, sy - .03, sz + dz), (math.pi / 2, 0, 0)), 'handL')
    # pike (right hand): bronze shaft, obsidian leaf head with an ember edge
    hx, hy, hz = -.34, -.12, .78
    p = [tube('PikeShaft', coll, [(hx, hy, hz - .55), (hx, hy, hz + 1.0)], .018, M['bronze'])]
    for k, z in enumerate((-.5, .05, .95)): p.append(torus('PikeBand%d' % k, coll, .024, .008, M['gold'], loc=(hx, hy, hz + z), seg=8, rseg=4))
    head = blade_shape('PikeHead', coll, [(0, 1.0), (.055, 1.1), (.03, 1.3), (0, 1.42), (-.03, 1.3), (-.055, 1.1)], .02, M['obsidian'])
    head.location = (hx, hy, hz - .02); p.append(head)
    p.append(tube('PikeEdge', coll, [(hx + .05, hy - .012, hz + 1.08), (hx + .028, hy - .012, hz + 1.28), (hx, hy - .012, hz + 1.39)], .006, M['ember']))
    for o in p: attach(o, 'handR')
    bpy.context.view_layer.update()
    return coll, J


POSE_KEYS = ['hips', 'torso', 'head', 'shoulderR', 'elbowR', 'handR', 'shoulderL', 'elbowL', 'handL', 'thighR', 'kneeR', 'thighL', 'kneeL']


def pose(J, mode, f):
    p = f / 4.0; s, c = math.sin(TAU * p), math.cos(TAU * p)
    R = {k: [0.0, 0.0, 0.0] for k in POSE_KEYS}; hz = 0.0; tilt = 0.0
    R['shoulderL'][0] = -.45; R['elbowL'][0] = -.5   # shield carried forward
    R['shoulderR'][0] = -.25                            # pike angled forward
    if mode == 'Idle':
        hz = .012 * (1 - c) * .5; R['torso'][0] = .02 * s; R['head'][0] = -.03 * s
    elif mode == 'Move':
        R['thighR'][0] = -.5 * c; R['thighL'][0] = .5 * c
        R['kneeR'][0] = .1 + .6 * max(0.0, s); R['kneeL'][0] = .1 + .6 * max(0.0, -s)
        hz = -.025 + .03 * abs(s); R['torso'][0] = .16; R['torso'][2] = .05 * c; R['shoulderR'][0] = -.35 + .1 * c
    elif mode == 'Hit':
        k = [1.0, .7, .35, .1][f]
        R['torso'][0] = -.32 * k; R['head'][0] = -.25 * k; R['shoulderL'][0] = -.45 - .35 * k; R['shoulderR'][0] = -.25 + .3 * k; hz = -.02 * k
    elif mode == 'Death':
        hz = [-.04, -.32, -.5, -.68][f]
        R['torso'][0] = [-.25, .35, .8, 1.1][f]; R['head'][0] = [-.3, .3, .45, .35][f]
        R['thighR'][0] = [.1, -1.2, -1.35, -1.5][f]; R['kneeR'][0] = [0, 1.45, 1.8, 2.0][f]
        R['thighL'][0] = [-.05, .25, .1, -.3][f]; R['kneeL'][0] = [0, 1.55, 1.9, 2.1][f]
        R['shoulderR'][0] = [.3, -.2, .3, .6][f]; R['handR'][1] = [0, .4, .9, 1.3][f]
        R['shoulderL'][0] = [-.2, -.6, -.3, .2][f]; R['shoulderL'][1] = [-.2, -.5, -.7, -.6][f]; tilt = [0, 0, .08, .18][f]
    for k in POSE_KEYS: J[k].rotation_euler = R[k]
    J['hips'].location = (0, 0, W['hips'].z + hz)
    J['root'].rotation_euler[0] = tilt


def main():
    coll, J = build(); cam = rig_scene(coll); OUT.mkdir(parents=True, exist_ok=True); sc = bpy.context.scene
    cam.data.ortho_scale = 3.0   # a smaller unit than Jack: same pixels-per-metre as the regular mobs' cells
    for d, yaw in DIRS.items():
        for m in MODES:
            for f in range(4):
                pose(J, m, f); J['root'].rotation_euler[2] = yaw
                sc.render.filepath = str(OUT / f'{d}_{m}_{f}.png'); bpy.ops.render.render(write_still=True)
    pose(J, 'Idle', 0); J['root'].rotation_euler = (0, 0, -.35)
    cam.data.ortho_scale = 1.25; cam.data.shift_x = 0; cam.data.shift_y = 0; e = math.radians(18)
    cam.location = (0, -30 * math.cos(e), 30 * math.sin(e) + 1.25); cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = 384; sc.render.filepath = str(OUT / 'portrait.png'); bpy.ops.render.render(write_still=True)
    if '--save' in argv:
        pose(J, 'Idle', 0); J['root'].rotation_euler = (0, 0, 0)
        path = BLENDER_ROOT / 'Characters' / 'C01_MOB_JACK_SQUIRE_001.blend'; path.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    print('SQUIRE RENDER DONE', OUT)


main()
