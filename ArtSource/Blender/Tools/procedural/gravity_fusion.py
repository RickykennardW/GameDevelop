"""The 13 Gravity Spire Fusions, four forms each (Base, E1, E2, E3) - procedural Blender source.

    blender -b --factory-startup --python gravity_fusion.py -- --out <dir> --tower InfiniteSingularity[,..] [--tier 1,2,3,4]
        [--views layers,hero] [--samples 64] [--size 360]

Every machine has its own foundation, head and silhouette; only small parts (claws, rings, crystals) come from gravity_spire.py.
Layers (tools/gravity-fusion-runtime.js moves them apart): base (still), crown (orbits), head (turns to aim, forward = +Y = up in
the picture), ring0-2 (spin). The black hole itself is drawn by the game at the origin; HOLE gives its radius for each form.
"""
import math, runpy, sys
from pathlib import Path
import bpy
from mathutils import Euler, Vector

GS = runpy.run_path(str(Path(__file__).with_name('gravity_spire.py')), run_name='gravity_spire_lib')
setup, principled, add, solid, ring, pillow, poly, place, spike, claw, cage, hole_3d, violet_crystal = (GS[k] for k in (
    'setup', 'principled', 'add', 'solid', 'ring', 'pillow', 'poly', 'place', 'spike', 'claw', 'cage', 'hole_3d', 'violet_crystal'))
TAU, Z = math.tau, GS['CORE_Z']
ORTHO = 3.9
R = math.radians
HOLE = {  # radius per form; tools/build-gravity-fusions.py reads this table
    'InfiniteSingularity': (.42, .46, .5, .56), 'GravitonArtillery': (.2, .22, .24, .26), 'EventHorizonArray': (.32, .34, .37, .4),
    'GravitonDestroyer': (.17, .19, .2, .23), 'OrbitalBarrage': (.2, .21, .22, .24), 'AbyssalPlague': (.17, .19, .21, .24),
    'EntropyVortex': (.3, .33, .36, .4), 'ToxicSupernova': (.2, .23, .25, .28), 'DecayHorizon': (.25, .27, .29, .33),
    'GravitationalEclipse': (.27, .29, .32, .36), 'SingularityLance': (.15, .16, .18, .2), 'AstralLens': (.16, .17, .18, .2), 'PrismaticVortex': (.22, .24, .26, .3)}


def mats():
    M = GS['mats']()
    M['toxin'] = violet_crystal('ToxinCrystal', (.02, .16, .06), (.16, 1.0, .34), 1.0)
    M['ooze'] = principled('Ooze', (.1, .6, .2), .15, 0, (.14, 1.0, .3), 1.7, coat=.8)
    M['sun'] = principled('Sunlight', (1, .8, .4), .3, 0, (1, .74, .3), 3.2)
    M['star'] = principled('Starlight', (1, 1, 1), .3, 0, (.88, .85, 1), 4.0)
    M['lens'] = violet_crystal('Lens', (.1, .2, .5), (.5, .74, 1.0), .9)
    return M


# ---------------------------------------------------------------- shared small parts
def box(M, c, mat, x, y, z, sx, sy, sz, a=0.0, bevel=.02): return add('primitive_cube_add', M, mat, (x, y, z), (0, 0, a), (sx, sy, sz), bevel=bevel, coll=c, size=2)
def tube(M, c, mat, x, y0, y1, z, r, r2=None, v=32):
    o = add('primitive_cone_add', M, mat, (x, (y0 + y1) / 2, z), (-math.pi / 2, 0, 0), bevel=.012, coll=c, vertices=v, radius1=r, radius2=r if r2 is None else r2, depth=abs(y1 - y0)); return o
def hoop(M, c, mat, x, y, z, r, w): return add('primitive_torus_add', M, mat, (x, y, z), (math.pi / 2, 0, 0), coll=c, major_radius=r, minor_radius=w, major_segments=48, minor_segments=10)
def halo(M, c, mat, r, w, z, x=0.0, y=0.0): return add('primitive_torus_add', M, mat, (x, y, z), coll=c, major_radius=r, minor_radius=w, major_segments=72, minor_segments=10)
def ball(M, c, mat, x, y, z, r): return add('primitive_uv_sphere_add', M, mat, (x, y, z), coll=c, segments=28, ring_count=14, radius=r)
def ang(k, n, off=0.0): a = TAU * k / n + off; return a, math.cos(a), math.sin(a)
def plate(M, c, mat, pts, z0, z1, a=0.0, taper=.9, soft=True): o = solid(M, c, mat, pts, None, z0, z1, taper, .02, 'Plate'); return place(pillow(o) if soft else o, a)


def deck(M, c, r, mats3=('ivory', 'enamel', 'obsidian'), seg=8, z=0.0):
    """Stepped round foundation: underlay, gold rim, armoured outer ring with an engraved inlay, gold collar and a dark well."""
    solid(M, c, 'obsidian', poly(r * 1.02, 72), None, z, z + .16, 1.0, .015, 'Underlay'); halo(M, c, 'gold', r, .034, z + .16)
    ring(M, c, mats3[0], seg, r * .72, r * .97, z + .1, z + .25, z + .31, gap=.045, phase=TAU / 16, n=8, soft=True)
    ring(M, c, mats3[1], seg, r * .78, r * .87, z + .28, z + .32, z + .325, gap=.12, phase=TAU / 16, n=8, bevel=.004)
    halo(M, c, 'gold', r * .7, .034, z + .33)
    ring(M, c, mats3[2], seg * 2, r * .42, r * .68, z + .2, z + .38, z + .43, gap=.02, n=4, soft=True)
    halo(M, c, 'gold', r * .42, .028, z + .44); solid(M, c, 'enamel', poly(r * .41, 48), None, z + .2, z + .4, 1.0, .006, 'Well')


def turntable(M, c, r, z=.46):
    solid(M, c, 'gold', poly(r * 1.06, 48), None, z, z + .05, .96, .01, 'TurnRim'); solid(M, c, 'ivory', poly(r, 48), None, z + .03, z + .13, .93, .03, 'Turn')


def cell(M, c, r, z, mat='gold', n=6):
    """Open-topped chamber that holds a small black hole."""
    solid(M, c, 'obsidian', poly(r, 40), None, z - .12, z, .96, .01, 'Cell'); halo(M, c, mat, r, .04, z); halo(M, c, 'glow', r * .86, .012, z + .02)
    for k in range(n):
        a, s, t = ang(k, n, .3); add('primitive_cube_add', M, 'ivory', (s * r, t * r, z + .01), (0, 0, a), (.05, .035, .06), bevel=.01, coll=c, size=2)


def vial(M, c, x, y, z, r, h, mat='ooze'):
    add('primitive_cylinder_add', M, mat, (x, y, z + h / 2), coll=c, bevel=.02, vertices=24, radius=r, depth=h); halo(M, c, 'gold', r * 1.08, r * .2, z + h, x, y); halo(M, c, 'obsidian', r * 1.12, r * .22, z + .03, x, y)
    ball(M, c, mat, x, y, z + h, r * .72)


def prism_(M, c, x, y, z, r, a, mat='lens'):
    add('primitive_cone_add', M, 'gold', (x, y, z - .03), (0, 0, a), (1, 1, .5), bevel=.01, smooth=False, coll=c, vertices=3, radius1=r * 1.3, radius2=r * 1.1, depth=.1)
    add('primitive_cone_add', M, mat, (x, y, z + .08), (0, 0, a), smooth=False, coll=c, vertices=3, radius1=r, radius2=r * .2, depth=.2)


def lens(M, c, x, y, z, r, upright=False, mat='lens'):
    rot = (math.pi / 2, 0, 0) if upright else (0, 0, 0)
    add('primitive_torus_add', M, 'gold', (x, y, z), rot, coll=c, major_radius=r, minor_radius=r * .16, major_segments=40, minor_segments=10)
    add('primitive_uv_sphere_add', M, mat, (x, y, z), rot, (1, 1, .3), coll=c, segments=28, ring_count=14, radius=r * .95)


def gun(M, c, a, r, length, w, t=1, mat='gold'):
    """Short orbital cannon pointing outward from radius r."""
    first = set(c.objects)
    box(M, c, 'ivory', 0, r, Z, w * 1.5, w * 1.2, w * .9, bevel=.03); box(M, c, 'obsidian', 0, r - w * .9, Z, w * 1.0, w * .5, w * .7)
    tube(M, c, 'obsidian', 0, r + w, r + length, Z, w * .62); tube(M, c, mat, 0, r + length - w * .7, r + length, Z, w * .85, w * .7); hoop(M, c, mat, 0, r + w * 1.3, Z, w * .74, w * .16)
    add('primitive_cone_add', M, 'crystal', (0, r, Z + w), (0, 0, 0), (.8, 1.4, 1), smooth=False, coll=c, vertices=4, radius1=w * .7, radius2=0, depth=w * .7)
    if t >= 3:
        for s in (-1, 1): tube(M, c, 'gold', s * w * 1.35, r, r + length * .72, Z, w * .28)
    for o in [o for o in c.objects if o not in first]: place(o, a - math.pi / 2)


# ---------------------------------------------------------------- the 13 machines
def infinite(M, C, t):
    b = C['base']; deck(M, b, 1.12, ('obsidian', 'enamel', 'obsidian'), 8)
    for k in range(8): claw(M, b, TAU * k / 8 + TAU / 16, 1.22 + .03 * t, 5, 2)
    if t >= 2:
        for k in range(8): a, c, s = ang(k, 8); spike(M, b, (c * 1.04, s * 1.04, .2), (c, s, .25), .3 + .05 * t, .08)
    cage(M, C['ring0'], .86, .07, R(50), R(15), 8, 0, fins=0)
    cage(M, C['ring1'], 1.06, .055, R(-58), R(-40), 6, 6 if t >= 2 else 0, fins=6 if t >= 3 else 0)
    if t >= 3: cage(M, C['ring2'], 1.26, .05, R(34), R(75), 8, 8 if t >= 4 else 4)
    for k in range([4, 6, 6, 9][t - 1]):                                  # floating obsidian machinery
        a, c, s = ang(k, [4, 6, 6, 9][t - 1], .4); r = 1.3 + .06 * t
        plate(M, C['crown'], 'obsidian', [(r - .16, -.1), (r + .08, -.14), (r + .2, 0), (r + .08, .14), (r - .16, .1)], Z - .07, Z + .05, a)
        plate(M, C['crown'], 'gold', [(r - .1, -.05), (r + .04, -.07), (r + .12, 0), (r + .04, .07), (r - .1, .05)], Z + .03, Z + .08, a, soft=False)
        add('primitive_cone_add', M, 'crystal', (c * r, s * r, Z + .11), (0, 0, a), (1.5, .8, .6), smooth=False, coll=C['crown'], vertices=4, radius1=.07, radius2=0, depth=.1)


def artillery(M, C, t):
    b, h = C['base'], C['head']; deck(M, b, 1.0, seg=6)
    for k in range(3):                                                    # three broad recoil feet
        a, c, s = ang(k, 3, -math.pi / 2)
        plate(M, b, 'obsidian', [(.7, -.36), (1.18, -.26), (1.36, 0), (1.18, .26), (.7, .36)], 0, .22, a); plate(M, b, 'ivory', [(.72, -.27), (1.12, -.2), (1.26, 0), (1.12, .2), (.72, .27)], .2, .36, a); plate(M, b, 'gold', [(.8, -.07), (1.14, -.05), (1.14, .05), (.8, .07)], .35, .41, a, soft=False)
    turntable(M, h, .58); w = .3 + .02 * t
    for s in (-1, 1):                                                     # shoulder armour beside the chamber
        o = solid(M, h, 'ivory', [(s * .26, -.5), (s * .62, -.42), (s * .7, .12), (s * .5, .5), (s * .3, .42)], None, .5, .92, .86, .04, 'Shoulder'); pillow(o); box(M, h, 'gold', s * .52, 0, .92, .03, .3, .03); box(M, h, 'glow', s * .42, 0, .91, .015, .24, .015)
    cell(M, h, .37, Z); tube(M, h, 'obsidian', 0, .36, 1.3 + .06 * t, Z - .06, w, w * .84); tube(M, h, 'gold', 0, 1.2 + .06 * t, 1.42 + .06 * t, Z - .06, w * 1.08, w * 1.02); tube(M, h, 'void', 0, 1.425 + .06 * t, 1.432 + .06 * t, Z - .06, w * .7)
    for k in range(2 + t): hoop(M, h, 'gold' if k % 2 == 0 else 'ivory', 0, .5 + k * .62 / (1 + t), Z - .06, w * 1.05, .042)
    box(M, h, 'glow', 0, .84, Z - .06 + w, .03, .3, .012)
    if t >= 2:
        for s in (-1, 1): tube(M, h, 'ivory', s * (w + .13), .3, .98, Z - .08, .09); spike(M, h, (s * (w + .13), .98, Z - .08), (0, 1, 0), .2, .06)
    if t >= 3:
        for s in (-1, 1): o = solid(M, h, 'gold', [(s * .6, -.1), (s * .98, -.34), (s * 1.02, -.5), (s * .6, -.42)], None, .62, .74, .9, .02, 'Fin'); spike(M, h, (s * .86, -.4, .74), (s, -.6, .3), .28, .07)
    if t >= 4:
        for s in (-1, 1): tube(M, h, 'gold', s * .2, .5, 1.62, Z + w + .02, .045); ball(M, h, 'glow', s * .2, 1.62, Z + w + .02, .06)
        hoop(M, h, 'gold', 0, 1.1, Z - .06, w + .22, .05)
    cage(M, C['ring0'], .5 + .02 * t, .034, R(62), R(30), 4, 0, inlay=False)


def array(M, C, t):
    b = C['base']; deck(M, b, 1.06, ('silver', 'enamel', 'ivory'), 12)
    for k in range(12): a, c, s = ang(k, 12); plate(M, b, 'ivory' if k % 2 else 'gold', [(.86, -.1), (1.18, -.07), (1.24, 0), (1.18, .07), (.86, .1)], .05, .28, a)
    halo(M, b, 'gold', 1.04, .03, .34)
    n = 3 + (t >= 2) + (t >= 3) + (t >= 4)
    for k in range(n): gun(M, C['crown'], TAU * k / n, .92, .42 + .03 * t, .1 + .008 * t, t)
    halo(M, C['crown'], 'gold', .92, .028, Z - .04); halo(M, C['crown'], 'obsidian', .985, .02, Z - .05)
    if t >= 3: halo(M, C['crown'], 'gold', .78, .02, Z - .02)
    cage(M, C['ring0'], .62, .045, R(60), R(10), 4, 0)
    if t >= 4: cage(M, C['ring1'], .74, .035, R(-60), R(60), 4, 4)


def destroyer(M, C, t):
    b, h = C['base'], C['head']; deck(M, b, .95, ('obsidian', 'gold', 'obsidian'), 4)
    for k in range(4):                                                    # square fortress corners
        a, c, s = ang(k, 4, math.pi / 4)
        plate(M, b, 'obsidian', [(.62, -.4), (1.12, -.3), (1.3, -.12), (1.3, .12), (1.12, .3), (.62, .4)], 0, .28, a); plate(M, b, 'gold', [(.7, -.3), (1.08, -.22), (1.2, 0), (1.08, .22), (.7, .3)], .26, .33, a, soft=False); plate(M, b, 'ivory', [(.72, -.23), (1.04, -.17), (1.13, 0), (1.04, .17), (.72, .23)], .32, .43, a)
    turntable(M, h, .5); L = 1.02 + .07 * t
    o = solid(M, h, 'ivory', [(-.44, -.72), (.44, -.72), (.5, -.2), (.4, .38), (-.4, .38), (-.5, -.2)], None, .52, .9, .9, .04, 'Breech'); pillow(o)
    tube(M, h, 'obsidian', 0, -1.0, -.62, .74, .24, .3); hoop(M, h, 'gold', 0, -.68, .74, .3, .05); hoop(M, h, 'gold', 0, -.92, .74, .25, .04); cell(M, h, .3, Z + .02, n=4)
    for s in (-1, 1):                                                     # the two accelerator rails
        x = s * (.2 + .01 * t); box(M, h, 'obsidian', x, .3 + L / 2, .8, .085, L / 2, .13); box(M, h, 'gold', x + s * .07, .3 + L / 2, .86, .025, L / 2, .06); box(M, h, 'glow', x - s * .085, .34 + L / 2, .86, .012, L / 2 - .06, .05, bevel=0)
        spike(M, h, (x, .3 + L, .82), (0, 1, 0), .24, .07)
        for k in range(1 + t): box(M, h, 'ivory', x, .55 + k * (L - .4) / max(1, t), .93, .12, .055, .045)
    for k in range(t): hoop(M, h, 'gold', 0, .7 + k * .28, .82, .36, .032)
    if t >= 3:
        for s in (-1, 1): o = solid(M, h, 'obsidian', [(s * .46, -.4), (s * .84, -.62), (s * .94, -.2), (s * .52, .2)], None, .55, .78, .85, .03, 'Counter'); pillow(o); spike(M, h, (s * .72, -.3, .78), (s * .4, -1, .6), .3, .08)
    if t >= 4: hoop(M, h, 'gold', 0, 1.3, .82, .5, .05); [spike(M, h, (c * .5, 1.3, .82 + s * .5), (c, 0, s), .2, .05) for _, c, s in (ang(k, 6) for k in range(6)) if s > -.5]


def barrage(M, C, t):
    b, h = C['base'], C['crown']; deck(M, b, .9, seg=5)
    for k in range(5):                                                    # five-pointed star base
        a, c, s = ang(k, 5, math.pi / 2); plate(M, b, 'gold', [(.5, -.34), (1.36, 0), (.5, .34)], 0, .2, a, soft=False); plate(M, b, 'ivory', [(.56, -.24), (1.24, 0), (.56, .24)], .18, .36, a); add('primitive_cone_add', M, 'crystal', (c * .86, s * .86, .38), (0, 0, a), (1.8, .8, .6), smooth=False, coll=b, vertices=4, radius1=.085, radius2=0, depth=.12)
    n = 3 + t - 1 if t < 4 else 8
    for k in range(n):
        a, c, s = ang(k, n, .3)
        for d in ((-.055, .055) if t < 3 else (-.085, 0, .085)):          # clustered rapid barrels
            o = tube(M, h, 'obsidian', d, .58, 1.02 + .03 * t, Z, .042); place(o, a - math.pi / 2); o = tube(M, h, 'gold', d, .96 + .03 * t, 1.06 + .03 * t, Z, .055); place(o, a - math.pi / 2)
        o = box(M, h, 'ivory', 0, .55, Z, .13, .13, .1, bevel=.04); place(o, a - math.pi / 2); o = box(M, h, 'glow', 0, .55, Z + .1, .06, .02, .012); place(o, a - math.pi / 2)
    halo(M, h, 'gold', .5, .045, Z - .02); halo(M, h, 'obsidian', .42, .03, Z - .02)
    if t >= 3: cage(M, C['ring0'], .78, .03, R(48), R(50), 4, 0, inlay=False)
    if t >= 4: cage(M, C['ring1'], .94, .03, R(-48), R(-20), 4, 4, inlay=False)


def crystal_petals(M, c, n, r, length, width, mat, z=.2, lift=.35, off=0.0):
    for k in range(n): a, x, y = ang(k, n, off); spike(M, c, (x * r, y * r, z), (x, y, lift), length, width, mat, collar=False)


def plague(M, C, t):
    b, h = C['base'], C['head']; deck(M, b, .82, ('obsidian', 'ooze', 'obsidian'), 6)
    crystal_petals(M, b, 6, .62, .86 + .05 * t, .2, 'crystal', .18, .22); crystal_petals(M, b, 6, .6, .6 + .04 * t, .15, 'toxin', .2, .3, TAU / 12)   # the crystal claw flower
    if t >= 3: crystal_petals(M, b, 12, .7, .5, .09, 'pale', .26, .6, TAU / 24)
    turntable(M, h, .5)
    for s in (-1, 1): o = solid(M, h, 'ivory', [(s * .2, -.46), (s * .5, -.3), (s * .52, .24), (s * .24, .5)], None, .52, .84, .85, .04, 'Cheek'); pillow(o); vial(M, h, s * .42, -.34, .6, .085 + .006 * t, .3)
    tube(M, h, 'obsidian', 0, .2, .82, .82, .3, .34); tube(M, h, 'gold', 0, .76, .88, .82, .4, .38); tube(M, h, 'ooze', 0, .885, .89, .82, .27); cell(M, h, .3, Z + .04, n=6)
    for k in range(3 + t):                                                # claws gripping the mortar's mouth
        a, c, s = ang(k, 3 + t, .4); spike(M, h, (c * .36, .86, .82 + s * .36), (c * .35, 1, s * .35), .26 + .03 * t, .075, 'toxin' if k % 2 else 'crystal')
    if t >= 2: vial(M, h, 0, -.5, .56, .13, .34)
    if t >= 4:
        for s in (-1, 1): spike(M, h, (s * .55, -.1, .74), (s, -.5, .5), .56, .12, 'toxin')


def vortex(M, C, t):
    b = C['base']; deck(M, b, 1.04, ('ivory', 'ooze', 'obsidian'), 6)
    for k in range(6):                                                    # six toxin tanks
        a, c, s = ang(k, 6, TAU / 12); plate(M, b, 'gold', [(.72, -.2), (1.14, -.17), (1.14, .17), (.72, .2)], .05, .24, a, soft=False); vial(M, b, c * .98, s * .98, .24, .13, .22 + .03 * t)
        plate(M, b, 'ivory', [(.8, -.12), (1.2, -.05), (1.2, .05), (.8, .12)], .1, .32, a + TAU / 12)
    n = [3, 4, 6, 8][t - 1]
    for k in range(n):                                                    # containment pods in orbit
        a, c, s = ang(k, n); r = .84; ball(M, C['crown'], 'ooze', c * r, s * r, Z, .085 + .006 * t); halo(M, C['crown'], 'gold', .115 + .006 * t, .022, Z, c * r, s * r)
        if t >= 3: spike(M, C['crown'], (c * (r + .13), s * (r + .13), Z), (c, s, 0), .18, .045, 'toxin')
    cage(M, C['ring0'], .64, .05, R(54), R(-20), 6, 0)
    if t >= 2: cage(M, C['ring1'], 1.0, .038, R(-50), R(40), 4, 0, inlay=False)
    if t >= 4: cage(M, C['ring2'], 1.18, .04, R(40), R(95), 6, 6)


def supernova(M, C, t):
    b, h = C['base'], C['head']; deck(M, b, 1.0, ('ivory', 'gold', 'obsidian'), 10)
    for k in range(5): a, c, s = ang(k, 5, math.pi / 2); plate(M, b, 'obsidian', [(.74, -.26), (1.22, -.2), (1.3, 0), (1.22, .2), (.74, .26)], 0, .24, a); plate(M, b, 'ivory', [(.78, -.17), (1.14, -.12), (1.2, 0), (1.14, .12), (.78, .17)], .22, .34, a); ball(M, b, 'ooze', c * 1.0, s * 1.0, .36, .07)
    turntable(M, h, .62); rr = .5 + .02 * t                               # a wide drum mortar, loaded from a ring of volatile cores
    solid(M, h, 'obsidian', poly(rr + .06, 48), None, .56, .82, .96, .02, 'Drum'); halo(M, h, 'gold', rr + .04, .05, .82); halo(M, h, 'ooze', rr - .06, .026, .84)
    n = 4 + 2 * (t >= 2) + 2 * (t >= 4)
    for k in range(n): a, c, s = ang(k, n, TAU / (2 * n) + math.pi / 2); ball(M, h, 'ooze' if k % 2 else 'crystal', c * (rr - .03), s * (rr - .03), .86, .105); halo(M, h, 'gold', .125, .022, .87, c * (rr - .03), s * (rr - .03))
    tube(M, h, 'ivory', 0, .5, .95 + .04 * t, .78, .26, .33); tube(M, h, 'gold', 0, .92 + .04 * t, 1.04 + .04 * t, .78, .39, .37); tube(M, h, 'ooze', 0, 1.045 + .04 * t, 1.05 + .04 * t, .78, .26)
    for s in (-1, 1):
        if t >= 2: o = solid(M, h, 'gold', [(s * .5, -.2), (s * .86, -.5), (s * .78, -.7), (s * .34, -.52)], None, .6, .74, .9, .02, 'Vent'); ball(M, h, 'glow', s * .7, -.54, .76, .06)
        if t >= 3: tube(M, h, 'obsidian', s * .46, .4, .82, .74, .1); hoop(M, h, 'gold', s * .46, .8, .74, .12, .03)
    if t >= 4: [spike(M, h, (c * .4, 1.14, .78 + s * .4), (c * .5, 1, s * .5), .34, .08, 'toxin') for _, c, s in (ang(k, 8) for k in range(8)) if s > -.6]


def decay(M, C, t):
    b = C['base']; deck(M, b, .92, ('obsidian', 'enamel', 'silver'), 7)
    for k in range(7):                                                    # a corrupted, uneven foundation
        a, c, s = ang(k, 7, .2 + .13 * (k % 2)); L = [1.2, 1.02, 1.3, 1.08, 1.22, .98, 1.14][k] + .03 * t
        plate(M, b, 'obsidian', [(.6, -.2), (L - .1, -.13), (L, .04), (L - .18, .16), (.6, .2)], 0, .26, a); spike(M, b, (c * (L - .3), s * (L - .3), .24), (c, s, .9), .24 + .04 * (k % 3) + .03 * t, .08, 'toxin' if k % 2 else 'crystal', collar=k % 3 == 0)
    n = 1 + t
    for k in range(n):                                                    # the toxic cores that hunt enemies rest here
        a, c, s = ang(k, n, .6); r = .86 + .06 * (k % 2); q = .13 if k % 2 else .155
        ball(M, C['crown'], 'void', c * r, s * r, Z + .03, q); halo(M, C['crown'], 'ooze', q * 1.14, .02, Z + .04, c * r, s * r); add('primitive_torus_add', M, 'gold', (c * r, s * r, Z + .04), (.7, .3, 0), coll=C['crown'], major_radius=q * 1.5, minor_radius=.02, major_segments=40, minor_segments=8)
    cage(M, C['ring0'], .56, .045, R(64), R(25), 3, 3)
    if t >= 2: cage(M, C['ring1'], .7, .036, R(-40), R(-60), 3, 0, inlay=False)
    if t >= 4: cage(M, C['ring2'], 1.14, .04, R(30), R(15), 5, 5)


def eclipse(M, C, t):
    b, h = C['base'], C['head']; deck(M, b, 1.0, ('ivory', 'sun', 'obsidian'), 8)
    for k in range(8): a, c, s = ang(k, 8); plate(M, b, 'gold' if k % 2 else 'ivory', [(.8, -.14), (1.12, -.1), (1.26 if k % 2 else 1.18, 0), (1.12, .1), (.8, .14)], .04, .28, a)
    rd = .74 + .035 * t                                                  # the sun dish: a broad corona behind the void
    solid(M, h, 'obsidian', poly(rd, 64), None, .58, .7, .97, .01, 'Dish'); halo(M, h, 'gold', rd, .05, .7); halo(M, h, 'gold', rd * .72, .026, .72); halo(M, h, 'sun', rd * .86, .016, .71)
    n = [8, 12, 12, 16][t - 1]
    for k in range(n):
        a, c, s = ang(k, n, math.pi / 2 + TAU / (2 * n)); place(solid(M, h, 'ivory', [(rd * .5, -.02), (rd * .92, -.07), (rd * .92, .07), (rd * .5, .02)], None, .69, .76, .9, .01, 'Ray'), a)
        if s < .55 or t >= 3: add('primitive_cone_add', M, 'gold', (c * (rd + .1), s * (rd + .1), .7), Vector((c, s, 0)).to_track_quat('Z', 'Y').to_euler(), (1, .5, 1), smooth=False, coll=h, vertices=4, radius1=.07, radius2=0, depth=.22 + .03 * t)
    for s in (-1, 1): box(M, h, 'gold', s * .17, rd + .12, .8, .035, .34, .05); box(M, h, 'ivory', s * .23, rd + .02, .78, .06, .2, .07)
    lens(M, h, 0, rd + .2, .86, .15 + .01 * t, True, 'sun'); lens(M, h, 0, rd + .42, .86, .12 + .01 * t, True)
    if t >= 2: lens(M, h, 0, rd + .6, .86, .09 + .01 * t, True, 'sun')
    if t >= 3:
        for s in (-1, 1): prism_(M, h, s * (rd + .02), .34, .86, .12, math.pi / 2, 'sun')
    cage(M, C['ring0'], .5 + .02 * t, .036, R(58), R(-25), 4, 0, inlay=False)
    if t >= 4: cage(M, C['ring1'], .66, .03, R(-55), R(35), 4, 4, inlay=False)


def lance(M, C, t):
    b, h = C['base'], C['head']; deck(M, b, .8, ('ivory', 'gold', 'ivory'), 6)
    for k in range(3):                                                    # slim tripod: the emitter is the tower
        a, c, s = ang(k, 3, -math.pi / 2); plate(M, b, 'gold', [(.6, -.12), (1.3, -.07), (1.42, 0), (1.3, .07), (.6, .12)], 0, .16, a, soft=False); plate(M, b, 'ivory', [(.62, -.08), (1.22, -.045), (1.32, 0), (1.22, .045), (.62, .08)], .15, .26, a); spike(M, b, (c * 1.2, s * 1.2, .24), (c, s, .5), .22, .055)
    L = 1.08 + .07 * t; turntable(M, h, .38)
    for s in (-1, 1): o = solid(M, h, 'ivory', [(s * .14, -.86), (s * .3, -.6), (s * .36, 0), (s * .22, .5), (s * .12, .5)], None, .54, .86, .85, .03, 'Spine'); pillow(o); box(M, h, 'gold', s * .145, .3 + L / 2, .86, .026, L / 2, .045)
    cell(M, h, .25, Z, n=4); tube(M, h, 'glow', 0, .26, .3 + L, .86, .035)
    for k in range(3 + t): f = k / (2 + t); lens(M, h, 0, .42 + f * (L - .14), .86, .2 - .06 * f, True, 'lens' if k % 2 else 'pale')
    lens(M, h, 0, .34 + L, .86, .2 + .015 * t, True, 'star'); hoop(M, h, 'gold', 0, .34 + L, .86, .26 + .015 * t, .03)
    add('primitive_cone_add', M, 'crystal', (0, -.95, .72), (math.pi / 2, 0, 0), smooth=False, coll=h, vertices=4, radius1=.14, radius2=0, depth=.4 + .05 * t)
    if t >= 2:
        for s in (-1, 1): spike(M, h, (s * .34, -.4, .72), (s, -1.1, .3), .4 + .05 * t, .08, 'pale')
    if t >= 3:
        for s in (-1, 1): o = solid(M, h, 'gold', [(s * .24, .46), (s * .52, .2), (s * .56, .5), (s * .2, 1.1)], None, .76, .84, .9, .01, 'Vane')
    if t >= 4: [lens(M, h, s * .46, .78, .86, .11, False) for s in (-1, 1)]
    cage(M, C['ring0'], .4 + .015 * t, .028, R(60), R(0), 4, 0, inlay=False)


def astral(M, C, t):
    b = C['base']; deck(M, b, .9, ('ivory', 'lens', 'ivory'), 8)
    for k in range(4): a, c, s = ang(k, 4); plate(M, b, 'ivory', [(.7, -.14), (1.06, -.05), (1.3, 0), (1.06, .05), (.7, .14)], .03, .27, a); spike(M, b, (c * .98, s * .98, .28), (c, s, 1.1), .24, .06, 'lens')
    halo(M, b, 'gold', 1.08, .016, .2); halo(M, b, 'gold', 1.14, .012, .2)
    n = [3, 4, 5, 6][t - 1]
    for k in range(n): a, c, s = ang(k, n, math.pi / 2); r = 1.0; lens(M, C['crown'], c * r, s * r, Z, .16 + .006 * t); spike(M, C['crown'], (c * (r + .2), s * (r + .2), Z), (c, s, 0), .15, .04, 'star')
    halo(M, C['crown'], 'gold', 1.0, .015, Z - .03)
    cage(M, C['ring0'], .5, .022, R(64), R(0), 2, 0, inlay=False); cage(M, C['ring1'], .7, .02, R(-64), R(50), 2, 4 if t >= 3 else 0, inlay=False)
    if t >= 2: cage(M, C['ring2'], .86, .02, R(58), R(100), 2, 0, inlay=False)
    if t >= 4: halo(M, C['crown'], 'gold', 1.3, .014, Z - .03); [spike(M, C['crown'], (c * 1.3, s * 1.3, Z), (c, s, 0), .16, .04, 'pale') for _, c, s in (ang(k, 12) for k in range(12))]


def prismatic(M, C, t):
    b = C['base']; deck(M, b, 1.0, ('silver', 'gold', 'obsidian'), 3)
    for k in range(3): a, c, s = ang(k, 3, math.pi / 2); plate(M, b, 'ivory', [(.5, -.62), (.98, -.4), (1.3, 0), (.98, .4), (.5, .62)], .03, .26, a); plate(M, b, 'gold', [(.94, -.1), (1.2, 0), (.94, .1)], .25, .31, a, soft=False); prism_(M, b, c * .78, s * .78, .36, .11, a, 'crystal')
    n = [2, 3, 4, 6][t - 1]
    for k in range(n):                                                    # beam prisms on a turning wheel
        a, c, s = ang(k, n); prism_(M, C['crown'], c * .86, s * .86, Z, .19 + .008 * t, a, ('lens', 'crystal', 'pale')[k % 3])
        o = box(M, C['crown'], 'gold', .62, 0, Z - .04, .16, .03, .03); place(o, a); lens(M, C['crown'], c * 1.14, s * 1.14, Z, .075, False, 'star')
    halo(M, C['crown'], 'ivory', .58, .05, Z - .05); halo(M, C['crown'], 'gold', .66, .02, Z - .02)
    cage(M, C['ring0'], .46, .036, R(55), R(0), 3, 0, inlay=False)
    if t >= 3: cage(M, C['ring1'], 1.06, .034, R(-44), R(30), 3, 3, inlay=False)
    if t >= 4: cage(M, C['ring2'], 1.22, .034, R(44), R(90), 3, 6, inlay=False)


MACHINES = dict(InfiniteSingularity=infinite, GravitonArtillery=artillery, EventHorizonArray=array, GravitonDestroyer=destroyer, OrbitalBarrage=barrage, AbyssalPlague=plague, EntropyVortex=vortex,
                ToxicSupernova=supernova, DecayHorizon=decay, GravitationalEclipse=eclipse, SingularityLance=lance, AstralLens=astral, PrismaticVortex=prismatic)
DISC = {'AbyssalPlague': (.1, 1, .3), 'EntropyVortex': (.1, 1, .3), 'ToxicSupernova': (.2, 1, .25), 'DecayHorizon': (.15, .9, .35), 'GravitationalEclipse': (1, .6, .2), 'AstralLens': (.55, .7, 1), 'SingularityLance': (.7, .6, 1)}
LAYERS = ('base', 'crown', 'head', 'ring0', 'ring1', 'ring2')


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]; arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(arg('--out', '')); out.mkdir(parents=True, exist_ok=True); size = int(arg('--size', '360')); samples = int(arg('--samples', '64'))
    names = list(MACHINES) if arg('--tower', 'all') == 'all' else arg('--tower', '').split(',')
    for name, t, view in [(n, int(t), v) for n in names for t in arg('--tier', '1,2,3,4').split(',') for v in arg('--views', 'layers').split(',')]:
        sc = setup(samples); M = mats(); C = {}
        for n in LAYERS: C[n] = bpy.data.collections.new(n); sc.collection.children.link(C[n])
        MACHINES[name](M, C, t); r = HOLE[name][t - 1]; cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
        if view == 'hero':                                     # three-quarter portrait; heads turn towards the viewer's right
            first = set(C['base'].objects)
            for n in ('ring0', 'ring1', 'ring2'):              # lay the cages flatter so the void stays in view
                for o in C[n].objects:
                    v = o.location - Vector((0, 0, Z)); v.z *= .45; o.location = v + Vector((0, 0, Z))
            turn = Euler((0, 0, R(-128)))
            for o in C['head'].objects: o.location.rotate(turn); o.rotation_euler = (turn.to_matrix() @ o.rotation_euler.to_matrix()).to_euler()
            hole_3d(M, C['base'], r)
            if name in DISC:
                for k in M['disc'].node_tree.nodes:
                    if k.type == 'VALTORGB': k.color_ramp.elements[1].color = (*DISC[name], 1); k.color_ramp.elements[2].color = (*[q * .25 for q in DISC[name]], 1)
            cam.data.lens = 66; cam.location = (2.9, -6.1, 3.9); cam.rotation_euler = (Vector((0, 0, .52)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.view_settings.exposure = -.15; sc.render.resolution_x = sc.render.resolution_y = 768
            sc.render.filepath = str(out / f'{name}_{t}_hero.png'); bpy.ops.render.render(write_still=True); print('GF_DONE', name, t, 'hero', flush=True); continue
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = ORTHO; cam.location = (0, 0, 10); sc.render.resolution_x = sc.render.resolution_y = size
        hold = bpy.data.collections.new('hold'); sc.collection.children.link(hold); h = add('primitive_uv_sphere_add', M, 'void', (0, 0, Z), coll=hold, segments=48, ring_count=24, radius=r); h.is_holdout = True; h.visible_shadow = False
        for n, c in C.items():
            if not c.objects: continue
            for other in C.values():
                for o in other.objects: o.hide_render = other is not c
            h.hide_render = n in ('base', 'crown', 'head'); ls = sc.view_layers[0].freestyle_settings.linesets['Parts']; ls.select_by_collection = True; ls.collection = c
            sc.render.filepath = str(out / f'{name}_{t}_{n}.png'); bpy.ops.render.render(write_still=True); print('GF_DONE', name, t, n, flush=True)


if __name__ == '__main__':
    main()
