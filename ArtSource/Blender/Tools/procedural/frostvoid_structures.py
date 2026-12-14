"""Chapter 4 Frostvoid Wastes environment library (2026-12-15): a cosmic civilisation stopped in one night by the cold.

    blender -b --factory-startup --python frostvoid_structures.py
    python ArtSource/Tools/BlenderPipeline/run_export.py --blend ArtSource/Blender/Environment/Chapter04/C04_ENV_FROST_001.blend

Architecture: steep snow roofs, buttressed blue-grey stone, black frosted iron, pale silver trim, the last amber lamps.
Ice is never a blue rock: clear shells over real objects, thin sheets over drowned streets, splinters that burst walls.
  Shared         SPIKES BOULDER DEADTREE LAMPPOST PYLON DRIFT CRACKS CLUTTER RUBBLE
  4-1 settlement HOUSE_001 HOUSE_002 SLED CAMP GENERATOR            finish C04_ENV_BASE_101 the beacon lodge
  4-2 excavation AUGER CRANE CORE CART PIT                          finish C04_ENV_BASE_102 the hoist house
  4-3 ice city   ICETOWER ICESTATUE ARCHRUIN ICEDOME STREET         finish C04_ENV_BASE_103 gate under the ice
  4-4 observatory TELESCOPE ARMILLARY LENS RELAY DISH               finish C04_ENV_BASE_104 the frozen observatory
  4-5 citadel    AXE EXECUTIONER BLOCK RAMPART BRAZIER SPIRE        finish C04_ENV_BASE_105 the citadel keep
"""
import math
import random
import runpy
from pathlib import Path

globals().update({k: v for k, v in runpy.run_path(str(Path(__file__).resolve().parent / 'chapter_kit.py')).items() if not k.startswith('__')})


def mat_ice(name, color, emit, strength=.12, trans=.55, rough=.08):
    """Clear ice with milky veins: see-through enough to show what it caught."""
    nb = NB(name); v = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=3.2); nb.link(nb.co, v.inputs['Vector'])
    vein = nb.math('MAXIMUM', nb.mrange(v.outputs['Distance'], 0, .05, .8, 0), nb.mrange(nb.noise(4, 6).outputs['Fac'], .55, .75, 0, .5))
    col = nb.mixc(vein, color, (.5, .64, .76))
    return nb.bsdf(col, rough, 0.0, nb.bump(nb.noise(7, 6).outputs['Fac'], .2), emit, strength, transmission=trans, ior=1.25, coat=.7)


def materials():
    snow = (.47, .52, .61)
    return dict(
        stone=mat_moss_stone('C04_FV_Stone', (.07, .085, .11), (.25, .29, .35), snow, .55), stone_dark=mat_moss_stone('C04_FV_StoneDark', (.03, .036, .055), (.12, .14, .19), snow, .3),
        bare=mat_stone('C04_FV_Bare', (.05, .06, .08), (.2, .23, .28), None, 0, scale=3.0, crevice=.02, rough=.7),
        roof=mat_moss_stone('C04_FV_Roof', (.035, .045, .075), (.1, .13, .2), snow, .95), snow=mat_moss_stone('C04_FV_Snow', (.33, .38, .47), (.48, .53, .62), (.55, .6, .69), .6),
        iron=mat_metal('C04_FV_Iron', (.06, .065, .075), .5, .95, .5, ((.45, .52, .6), .55)), steel=mat_metal('C04_FV_Steel', (.3, .34, .4), .4, .9, .45, ((.6, .68, .76), .5)),
        silver=mat_metal('C04_FV_Silver', (.62, .68, .78), .3, .95, .35, ((.3, .4, .52), .4)), brass=mat_metal('C04_FV_Brass', (.45, .34, .17), .45, .9, .5, ((.5, .56, .6), .5)),
        timber=mat_moss_stone('C04_FV_Timber', (.05, .035, .025), (.16, .12, .09), snow, .5), ice=mat_ice('C04_FV_Ice', (.22, .45, .62), (.15, .5, .85)), ice_deep=mat_ice('C04_FV_IceDeep', (.05, .2, .36), (.06, .3, .7), .12, .4),
        sheet=mat_ice('C04_FV_IceSheet', (.1, .25, .38), (.06, .3, .6), .05, .35, .12), crystal=mat_crystal('C04_FV_Crystal', (.12, .35, .62), (.1, .42, .95), .6),
        glow=NB('C04_FV_Glow').bsdf((.1, .4, .7), .3, 0.0, None, (.08, .45, 1.0), 1.2), amber=NB('C04_FV_Amber').bsdf((.8, .45, .15), .3, 0.0, None, (1.0, .45, .1), 1.3), red=NB('C04_FV_Red').bsdf((.6, .05, .08), .3, 0.0, None, (1.0, .05, .1), 1.0),
        dark=NB('C04_FV_Dark').bsdf((.008, .012, .02), .4, 0.0, None), glass=NB('C04_FV_Glass').bsdf((.35, .55, .7), .04, 0.0, None, (.1, .4, .8), .15, coat=1.0, transmission=.6, ior=1.3),
        cloth=mat_cloth('C04_FV_NavyCloth', (.03, .05, .14)), red_cloth=mat_cloth('C04_FV_ExecCloth', (.22, .02, .045)), canvas=mat_cloth('C04_FV_Canvas', (.3, .3, .27)), rope=mat_cloth('C04_FV_Rope', (.2, .18, .14)), charred=mat_stone('C04_FV_DeadWood', (.04, .035, .035), (.13, .115, .115), None, 0, scale=6, crevice=.02, rough=.85),
    )


def drift(c, M, rx, ry, seed, loc=(0, 0), h=.16):
    sheet(f'Dr{seed}', c, M['snow'], rx, ry, seed, .012, loc=loc)


def icicles(prefix, c, M, rng, x0, x1, y, z, n, size=.4):
    for k in range(n): crystal(f'{prefix}{k}', c, (rng.uniform(x0, x1), y, z), (0, 0, -1), size * rng.uniform(.4, 1.2), .035 + size * .05, M['ice'], 5, rng)


def gable(prefix, c, M, w, d, z, h, mat='roof', loc=(0, 0), over=.25):
    """Steep roof with the ridge along X... two slabs leaning on the ridge, snow heavy."""
    L = math.hypot(d / 2 + over, h); a = math.atan2(h, d / 2 + over)
    for s in (-1, 1): block(f'{prefix}{s}', c, (w + over * 1.6, L, .13), M[mat], (loc[0], loc[1] + s * (d / 2 + over) / 2, z + h / 2), (-s * a, 0, 0), rough=.03, seed=s + 3, sub=3)
    tube(prefix + 'Rd', c, [V(loc[0] - w / 2 - over, loc[1], z + h + .05), V(loc[0] + w / 2 + over, loc[1], z + h + .05)], .07, M['iron'])


def splinter(prefix, c, M, rng, x, y, n, h, spread=.4, mat='ice', lean=.6):
    for k in range(n):
        a = rng.uniform(0, TAU); d = rng.uniform(0, spread); crystal(f'{prefix}{k}', c, (x + math.cos(a) * d, y + math.sin(a) * d * .7, -.05), (math.cos(a) * lean * rng.random(), math.sin(a) * lean * .6 * rng.random(), 1), h * rng.uniform(.45, 1), h * rng.uniform(.09, .15), M[mat], 6, rng)


# ============================================================================ shared
def shared(M):
    c = asset('C04_ENV_FROST_SPIKES_001', 'Frostvoid: burst of ice splinters through snow'); rng = random.Random(4001); drift(c, M, 1.6, 1.1, 1); splinter('A', c, M, rng, 0, .1, 9, 2.1, .6); splinter('B', c, M, rng, -.8, -.3, 5, 1.0, .35); splinter('C', c, M, rng, .9, -.2, 4, 1.2, .3, 'crystal'); fx(c, 'ice', (.2, -.2, .9), 1.5); fx(c, 'glint', (0, -.2, 1.4), 1)
    c = asset('C04_ENV_FROST_BOULDER_001', 'Frostvoid: fractured glacier boulders under snow'); rng = random.Random(4011); drift(c, M, 1.8, 1.2, 2); rock('A', c, M['stone'], (-.3, .15, 0), (.9, .75, .95), 11, .4, 4, .05); rock('B', c, M['stone'], (.85, -.1, 0), (.55, .5, .5), 14, .4, 4, .05); rock('C', c, M['stone_dark'], (-1.1, -.45, 0), (.35, .3, .3), 17, .4); splinter('S', c, M, rng, .3, -.45, 4, .7, .25)
    c = asset('C04_ENV_FROST_DEADTREE_001', 'Frostvoid: a tree that froze with its leaves down, hung with ice'); rng = random.Random(4021); drift(c, M, 1.3, .95, 3); out = []; limb('T', c, M, rng, (0, 0, -.05), (.06, 0, 1), 2.6, .2, 2, out, 7, .3)
    for i, (p, r) in enumerate(out):
        if i % 2 == 0: crystal(f'I{i}', c, p[-1], (0, 0, -1), rng.uniform(.18, .42), .035, M['ice'], 5, rng)
        sphere(f'S{i}', c, .07, M['snow'], p[len(p) // 2] + V(0, 0, .04), 8, 6, .6)
    fx(c, 'icicle', (.4, -.1, 1.9), 1); fx(c, 'snow', (0, 0, 2.2), .8)
    c = asset('C04_ENV_FROST_LAMPPOST_001', 'Frostvoid: street lamps, one still burning'); rng = random.Random(4031); drift(c, M, 1.3, .8, 4)
    for k, (x, h, lit) in enumerate(((-.55, 2.1, True), (.6, 1.5, False))):
        lathe(f'F{k}', c, [(0, 0), (.2, 0), (.14, .2), (.06, .3), (0, .3)], M['iron'], seg=10).location = (x, 0, 0); tube(f'P{k}', c, [V(x, 0, .2), V(x + (.0 if lit else .25), 0, h)], .045, M['iron']); q = (x + (0 if lit else .25), 0, h + .16); lathe(f'C{k}', c, [(0, 0), (.15, 0), (.2, .3), (.05, .45), (0, .45)], M['amber' if lit else 'ice'], seg=6, smooth=False).location = (q[0], 0, h); lathe(f'H{k}', c, [(0, 0), (.26, 0), (.04, .2), (0, .2)], M['roof'], seg=6, smooth=False).location = (q[0], 0, h + .4); icicles(f'I{k}', c, M, rng, q[0] - .18, q[0] + .18, -.12, h + .4, 4, .25)
        if lit: fx(c, 'flicker', q, 1.0)
    c = asset('C04_ENV_FROST_PYLON_001', 'Frostvoid: dead power pylon with a frozen coil'); rng = random.Random(4041); drift(c, M, 1.4, 1.0, 5)
    for s in (-1, 1):
        for t in (-1, 1): tube(f'L{s}{t}', c, [V(s * .6, t * .4, 0), V(s * .3, t * .2, 1.5), V(s * .14, t * .1, 2.7)], .055, M['iron'])
    for z in (.7, 1.4, 2.1): w = .62 - z * .19; block(f'B{z}', c, (w * 2, w * 1.4, .07), M['iron'], (0, 0, z), bevel=.02)
    for k in range(5): torus(f'C{k}', c, .24 - k * .015, .05, M['brass'], loc=(0, 0, 2.65 + k * .13), seg=24, rseg=7)
    sphere('O', c, .17, M['glow'], (0, 0, 3.4), 14, 10); fx(c, 'flicker', (0, 0, 3.4), .9); fx(c, 'spark', (.1, -.1, 2.9), .9); tube('W', c, [V(0, 0, 2.6), V(.9, -.4, 1.1), V(1.4, -.7, .05)], .03, M['iron']); icicles('I', c, M, rng, -.35, .35, -.3, 1.4, 6, .4)
    c = asset('C04_ENV_FROST_DRIFT_001', 'Frostvoid: wind-cut snowdrift (flat)', shadow=False); drift(c, M, 2.2, 1.2, 6, h=.1); rng = random.Random(4051)
    for k in range(5): rock(f'R{k}', c, M['stone'], (rng.uniform(-1.5, 1.5), rng.uniform(-.7, .7), 0), (.16, .13, .12), k, .4)
    fx(c, 'snow', (-.4, 0, .25), 1.1)
    c = asset('C04_ENV_FROST_CRACKS_001', 'Frostvoid: clear ice sheet with a fracture star (flat)', shadow=False); rng = random.Random(4061); sheet('Rm', c, M['snow'], 2.15, 1.45, 7, .01); sheet('I', c, M['sheet'], 2.0, 1.32, 7, .03)
    for k in range(9):
        a = TAU * k / 9 + rng.uniform(-.2, .2); p = [V(0, 0, .045)]
        for i in range(1, 5): a += rng.uniform(-.25, .25); p.append(V(math.cos(a) * i * .4, math.sin(a) * i * .28, .045))
        tube(f'K{k}', c, p, .014, M['snow'], 2)
    fx(c, 'frost', (0, 0, .05), 1.2); fx(c, 'glint', (.5, -.2, .05), .8)
    c = asset('C04_ENV_FROST_CLUTTER_001', 'Frostvoid: dropped crates, a lantern and a single boot (flat clutter)'); rng = random.Random(4071)
    for k, (x, y, s) in enumerate(((-.7, .25, .5), (-.2, .4, .4), (.75, -.1, .45))): block(f'C{k}', c, (s, s * .8, s * .75), M['timber'], (x, y, s * .36), (0, (.5 if k == 2 else 0), k * .7), rough=.015, seed=k); block(f'S{k}', c, (s * 1.04, .05, s * .78), M['iron'], (x, y, s * .36), (0, (.5 if k == 2 else 0), k * .7), bevel=.005)
    lathe('Ln', c, [(0, 0), (.1, 0), (.1, .2), (.04, .27), (0, .27)], M['amber'], seg=8, smooth=False).location = (.15, -.35, .02); fx(c, 'flicker', (.15, -.35, .15), .5); block('Bt', c, (.13, .26, .09), M['timber'], (-.35, -.45, .05), (0, 0, .6), rough=.02); block('Bt2', c, (.12, .12, .2), M['timber'], (-.42, -.36, .12), (0, 0, .6), rough=.02)
    c = asset('C04_ENV_FROST_RUBBLE_001', 'Frostvoid: snow-caught masonry (flat)'); rng = random.Random(4081); drift(c, M, 1.9, 1.1, 8, h=.07); litter('L', c, [M['stone'], M['stone_dark'], M['ice']], rng, 22, .2, 1.7, (.1, .27), .65)


# ============================================================================ 4-1 frozen settlement
def settlement(M):
    c = asset('C04_ENV_FROST_HOUSE_001', 'Stage 4-1: steep-roofed home, lamp still lit behind iced windows'); rng = random.Random(4101); drift(c, M, 2.3, 1.7, 11)
    block('Ft', c, (3.0, 2.2, .3), M['stone_dark'], (0, 0, .15), rough=.03, seed=1); block('B', c, (2.7, 1.9, 1.2), M['bare'], (0, 0, .85), rough=.04, seed=2, sub=3); gable('R', c, M, 2.7, 1.9, 1.4, 1.35)
    for s in (-1, 1): plate(f'Gb{s}', c, [(-.95, 0), (.95, 0), (0, 1.3)], .1, M['timber'], (s * 1.3, 0, 1.42), (PI / 2, 0, PI / 2), .01)
    for x in (-.8, .85): block(f'W{x}', c, (.44, .06, .5), M['amber' if x > 0 else 'dark'], (x, -.98, .95), rough=0); block(f'WF{x}', c, (.56, .05, .08), M['silver'], (x, -1.0, .66), bevel=.01)
    fx(c, 'flicker', (.85, -1.0, .95), .9); block('D', c, (.55, .07, .95), M['timber'], (0, -.98, .78), rough=.01); block('Ch', c, (.4, .4, 1.4), M['stone'], (.85, .35, 2.3), rough=.035, seed=7); icicles('I', c, M, rng, -1.4, 1.4, -1.2, 1.4, 13, .42); fx(c, 'icicle', (-.6, -1.2, 1.2), 1); fx(c, 'snow', (0, 0, 2.6), 1.1)
    for k in range(3): block(f'Wd{k}', c, (.7, .16, .16), M['timber'], (-1.65, -.6, .1 + k * .17), rough=.02, seed=k)
    c = asset('C04_ENV_FROST_HOUSE_002', 'Stage 4-1: home burst open from inside by one night of ice'); rng = random.Random(4111); drift(c, M, 2.5, 1.8, 12)
    block('Ft', c, (3.0, 2.3, .28), M['stone_dark'], (0, 0, .14), rough=.03, seed=1); courses('N', c, [M['bare'], M['stone']], -1.4, 1.4, .95, 5, seed=5, ruin=.25); courses('S', c, [M['bare'], M['stone']], -1.4, -.3, -.95, 3, seed=8, ruin=.4)
    for j in range(4): block(f'W{j}', c, (.4, 1.8 - j * .25, .32), M['stone'], (-1.35, .05 + j * .1, .45 + j * .32), rough=.03, seed=j)
    splinter('A', c, M, rng, .45, 0, 9, 2.3, .55, lean=.8); splinter('B', c, M, rng, 1.2, -.5, 6, 1.3, .35, lean=.9); block('R1', c, (1.7, 1.3, .13), M['roof'], (-.75, .3, 1.75), (.5, -.3, .1), rough=.04, seed=3, sub=3); block('R2', c, (1.3, 1.0, .13), M['roof'], (1.75, -.85, .3), (-.35, .4, .5), rough=.04, seed=4, sub=3)
    for k in range(3): tube(f'Bm{k}', c, [V(-.6 + k * .5, .9, 1.7), V(-.3 + k * .55, -.1, 1.2 - k * .2), V(-.1 + k * .6, -1.1, .12)], .06, M['timber'])
    block('Bed', c, (.8, .5, .2), M['timber'], (-.75, -.35, .4), rough=.02); block('Bl', c, (.55, .5, .06), M['cloth'], (-.65, -.35, .53), rough=.02); fx(c, 'ice', (.5, -.2, 1.1), 1.9); fx(c, 'glint', (.6, -.2, 1.6), 1); fx(c, 'frost', (.4, -.6, .3), 1.2)
    c = asset('C04_ENV_FROST_SLED_001', 'Stage 4-1: packed sled that never left, harness frozen in the snow'); rng = random.Random(4121); drift(c, M, 2.0, 1.0, 13)
    for s in (-1, 1): tube(f'R{s}', c, [V(-1.4, s * .42, .1), V(.9, s * .42, .1), V(1.4, s * .42, .25), V(1.55, s * .42, .6)], .05, M['iron'])
    for k in range(6): block(f'S{k}', c, (.16, 1.0, .05), M['timber'], (-1.25 + k * .42, 0, .34), rough=.01, seed=k)
    for k, (x, y, s) in enumerate(((-.9, .05, .62), (-.25, -.12, .52), (.35, .1, .46))): block(f'L{k}', c, (s, s * 1.1, s * .9), M[('canvas', 'timber', 'cloth')[k]], (x, y, .36 + s * .45), (0, 0, k * .2), rough=.05, seed=k, sub=2); tube(f'T{k}', c, [V(x, -.5, .4), V(x, y, .4 + s * .95), V(x, .5, .4)], .022, M['rope'])
    tube('H', c, [V(1.5, .3, .5), V(2.0, .1, .1), V(2.5, -.2, .05)], .025, M['rope']); tube('H2', c, [V(1.5, -.3, .5), V(2.0, -.35, .08), V(2.4, -.6, .05)], .025, M['rope']); fx(c, 'snow', (0, 0, .8), 1)
    c = asset('C04_ENV_FROST_CAMP_001', 'Stage 4-1: a supper table and a dead fire, everyone gone between two bites'); rng = random.Random(4131); drift(c, M, 2.0, 1.4, 14)
    block('T', c, (1.5, .7, .08), M['timber'], (-.5, .35, .62), rough=.015, seed=1)
    for x in (-1.1, .1): block(f'L{x}', c, (.1, .6, .6), M['timber'], (x, .35, .3), rough=.01)
    for k in range(4): lathe(f'P{k}', c, [(0, 0), (.1, 0), (.15, .05), (0, .03)], M['silver'], seg=14).location = (-1.0 + k * .33, .2 + k % 2 * .28, .67)
    for k in range(3): block(f'S{k}', c, (.35, .35, .36), M['timber'], (-1.05 + k * .6, -.32, .18 if k != 1 else .16), (0, 1.5 if k == 1 else 0, k), rough=.02, seed=k)
    for k in range(7): a = TAU * k / 7; rock(f'R{k}', c, M['stone_dark'], (1.1 + math.cos(a) * .42, -.2 + math.sin(a) * .36, 0), (.14, .12, .12), k, .4)
    for k in range(4): tube(f'W{k}', c, [V(1.1 + math.cos(k * 1.6) * .3, -.2 + math.sin(k * 1.6) * .25, .05), V(1.1, -.2, .42)], .045, M['charred'])
    tube('Sp', c, [V(.75, -.2, 0), V(1.1, -.2, .95), V(1.45, -.2, 0)], .03, M['iron']); lathe('Pt', c, [(0, 0), (.14, .02), (.19, .18), (.15, .28), (0, .24)], M['iron'], seg=16).location = (1.1, -.2, .5); splinter('I', c, M, rng, 1.1, -.2, 3, .5, .1); fx(c, 'frost', (1.1, -.2, .4), .9)
    c = asset('C04_ENV_FROST_GENERATOR_001', 'Stage 4-1: district heater, cracked by ice, one gauge alive'); rng = random.Random(4141); drift(c, M, 1.9, 1.3, 15)
    block('B', c, (2.6, 1.4, .25), M['stone_dark'], (0, 0, .12), rough=.02, seed=1); o = lathe('T', c, [(0, -1.1), (.5, -1.1), (.6, -.95), (.6, .95), (.5, 1.1), (0, 1.1)], M['steel'], seg=24); o.location = (-.1, .1, .9); o.rotation_euler = (0, PI / 2, 0)
    for x in (-.85, -.1, .65): torus(f'R{x}', c, .63, .05, M['iron'], loc=(x, .1, .9), rot=(0, PI / 2, 0), seg=28)
    for k, x in enumerate((-.6, .4)): lathe(f'S{k}', c, [(0, 0), (.17, 0), (.14, 1.0), (.22, 1.1), (0, 1.1)], M['iron'], seg=12).location = (x, .15, 1.35)
    for k in range(3): lathe(f'G{k}', c, [(0, 0), (.13, 0), (.13, .05), (0, .05)], M['amber' if k == 1 else 'dark'], seg=14).location = (0, 0, 0); o = c.objects[-1]; o.location = (-.55 + k * .45, -.5, .95); o.rotation_euler = (PI / 2, 0, 0)
    fx(c, 'flicker', (-.1, -.55, .95), .7); splinter('I', c, M, rng, 1.05, -.1, 6, 1.5, .3, lean=.7); fx(c, 'steam', (-.6, .1, 2.4), .8); fx(c, 'spark', (.8, -.3, .9), .8); icicles('J', c, M, rng, -1.0, .8, -.45, .6, 8, .3)
    c = asset('C04_ENV_BASE_101', 'Stage 4-1 finish: the beacon lodge, the only fire left in the settlement'); rng = random.Random(4151); drift(c, M, 2.8, 2.0, 16)
    block('Ft', c, (4.2, 2.6, .35), M['stone_dark'], (0, 0, .17), rough=.03, seed=1, sub=3); block('H', c, (2.5, 1.9, 1.3), M['bare'], (-.6, 0, 1.0), rough=.04, seed=2, sub=3); gable('R', c, M, 2.5, 1.9, 1.6, 1.3, loc=(-.6, 0))
    lathe('Tw', c, [(0, .3), (.95, .3), (.8, .6), (.68, 2.5), (.95, 2.65), (.95, 2.85), (0, 2.85)], M['stone'], seg=8, smooth=False).location = (1.35, 0, 0)
    for k in range(6): a = TAU * k / 6; tube(f'P{k}', c, [V(1.35 + math.cos(a) * .7, math.sin(a) * .7, 2.85), V(1.35 + math.cos(a) * .6, math.sin(a) * .6, 3.6)], .05, M['iron'])
    sphere('F', c, .3, M['amber'], (1.35, 0, 3.2), 18, 12, 1.2); lathe('Cp', c, [(0, 0), (.95, 0), (.5, .45), (.06, 1.1), (0, 1.1)], M['roof'], seg=8, smooth=False).location = (1.35, 0, 3.6); fx(c, 'beacon', (1.35, -.1, 3.2), .9); fx(c, 'ember', (1.35, -.1, 3.2), 2.2)
    block('D', c, (.7, .08, 1.05), M['timber'], (-.6, -.98, .88), rough=.01); block('Dl', c, (.84, .06, .1), M['silver'], (-.6, -1.0, 1.46), bevel=.01)
    for x in (-1.4, .2): block(f'W{x}', c, (.42, .06, .5), M['amber'], (x, -.98, 1.05), rough=0); fx(c, 'flicker', (x, -1.02, 1.05), .7)
    icicles('I', c, M, rng, -1.9, .7, -1.2, 1.6, 12, .4); steps('St', c, M['stone'], 1.0, 1, 2, -1.3, .12, .24); splinter('S', c, M, rng, -2.2, -.5, 4, .9, .3)


# ============================================================================ 4-2 glacial excavation
def excavation(M):
    c = asset('C04_ENV_FROST_AUGER_001', 'Stage 4-2: glacier auger rig, its bit caught in blue ice'); rng = random.Random(4201); drift(c, M, 2.2, 1.6, 21); sheet('Bl', c, M['ice_deep'], 1.2, .85, 22, .04)
    for k in range(3): a = TAU * k / 3 + PI / 6; tube(f'L{k}', c, [V(math.cos(a) * 1.75, math.sin(a) * 1.35, 0), V(math.cos(a) * .35, math.sin(a) * .3, 3.3)], .1, M['iron']); tube(f'B{k}', c, [V(math.cos(a) * 1.3, math.sin(a) * 1.0, .85), V(math.cos(a + TAU / 3) * 1.3, math.sin(a + TAU / 3) * 1.0, .85)], .05, M['iron']); lathe(f'Fp{k}', c, [(0, 0), (.3, 0), (.2, .14), (0, .14)], M['steel'], seg=10).location = (math.cos(a) * 1.75, math.sin(a) * 1.35, 0)
    tube('Sh', c, [V(0, 0, -.1), V(0, 0, 2.9)], .11, M['steel']); tube('Sc', c, [V(math.cos(t * .62) * .36, math.sin(t * .62) * .36, .1 + t * .048) for t in range(34)], .07, M['brass'], 5)
    block('M', c, (.95, .8, .7), M['steel'], (0, 0, 3.1), bevel=.06); block('Mb', c, (1.0, .85, .1), M['amber'], (0, 0, 2.85), bevel=.02); fx(c, 'flicker', (0, -.45, 2.85), 1.0); splinter('I', c, M, rng, .1, -.35, 7, .9, .6, 'crystal', .9); fx(c, 'ice', (0, -.3, .4), 2.0); fx(c, 'steam', (.2, 0, 3.5), .8)
    c = asset('C04_ENV_FROST_CRANE_001', 'Stage 4-2: broken gantry crane, block of cut ice on the hook'); rng = random.Random(4211); drift(c, M, 2.4, 1.2, 23)
    for s in (-1, 1):
        for t in (-1, 1): tube(f'L{s}{t}', c, [V(s * 1.8, t * .55, 0), V(s * 1.65, t * .12, 2.5)], .08, M['iron'])
        tube(f'Lx{s}', c, [V(s * 1.75, -.35, .9), V(s * 1.75, .35, .9)], .05, M['iron'])
    block('Bm', c, (2.4, .26, .24), M['iron'], (-.6, 0, 2.58), (0, .0, 0), bevel=.03); block('Bm2', c, (1.5, .26, .24), M['iron'], (1.25, -.05, 2.15), (0, .62, .1), bevel=.03)
    for k in range(6): tube(f'Tr{k}', c, [V(-1.7 + k * .38, -.15, 2.5 + (k % 2) * .18), V(-1.32 + k * .38, -.15, 2.5 + ((k + 1) % 2) * .18)], .025, M['brass'])
    tube('Cb', c, [V(-.4, 0, 2.5), V(-.4, 0, 1.45)], .025, M['iron']); block('Ic', c, (.9, .7, .75), M['ice'], (-.4, 0, 1.0), (0, 0, .3), rough=.05, seed=4, sub=2); tube('Sl', c, [V(-.85, 0, .95), V(-.4, 0, 1.45), V(.05, 0, .95)], .03, M['iron']); icicles('I', c, M, rng, -1.6, .4, -.1, 2.45, 10, .4); fx(c, 'icicle', (-1.1, 0, 2.2), 1); fx(c, 'ice', (-.4, -.2, 1.0), 1.2)
    c = asset('C04_ENV_FROST_CORE_001', 'Stage 4-2: ancient energy core, frozen mid-pulse in its cradle'); rng = random.Random(4221); drift(c, M, 2.0, 1.5, 24)
    lathe('B', c, [(0, 0), (1.5, 0), (1.5, .2), (1.2, .3), (1.1, .5), (0, .5)], M['stone_dark'], seg=10, smooth=False); torus('R1', c, .95, .09, M['silver'], loc=(0, 0, 1.45), rot=(PI / 2.4, 0, .3), seg=48); torus('R2', c, 1.12, .06, M['brass'], loc=(0, 0, 1.45), rot=(.4, .5, 0), seg=48); sphere('C', c, .5, M['glow'], (0, 0, 1.45), 24, 16)
    for k in range(13): a = rng.uniform(0, TAU); e = rng.uniform(-.4, 1.2); d = V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)); crystal(f'S{k}', c, V(0, 0, 1.45) + d * .4, d, rng.uniform(.4, .85), .12, M['ice'], 6, rng)
    for k in range(4): a = TAU * k / 4 + .7; tube(f'A{k}', c, [V(math.cos(a) * 1.2, math.sin(a) * 1.0, .3), V(math.cos(a) * 1.25, math.sin(a) * 1.05, 1.1), V(math.cos(a) * .85, math.sin(a) * .7, 1.5)], .075, M['iron'])
    fx(c, 'ice', (0, -.2, 1.45), 2.6); fx(c, 'energy', (0, -.2, 1.45), 1.1); fx(c, 'frost', (0, -.9, .5), 1.5); fx(c, 'crackle', (0, -.2, 1.45), 1)
    c = asset('C04_ENV_FROST_CART_001', 'Stage 4-2: ore carts derailed on buried track'); rng = random.Random(4231); drift(c, M, 2.3, 1.0, 25)
    for s in (-1, 1): tube(f'R{s}', c, [V(-2.4, s * .32, .1), V(0, s * .32 + .05, .1), V(2.3, s * .32 - .15, .1)], .04, M['iron'])
    for k in range(9): block(f'T{k}', c, (.14, .95, .07), M['timber'], (-2.2 + k * .55, 0, .05), (0, 0, rng.uniform(-.1, .1)), rough=.01, seed=k)
    for k, (x, y, r) in enumerate(((-.95, 0, (0, 0, 0)), (.85, -.3, (.5, .15, .5)))):
        o = block(f'C{k}', c, (1.1, .8, .55), M['steel'], (x, y, .52), r, bevel=.05); block(f'Rm{k}', c, (1.2, .9, .07), M['iron'], (x, y - (.13 if k else 0), .8 - (.04 if k else 0)), r, bevel=.02)
        for q in (-1, 1): torus(f'W{k}{q}', c, .15, .05, M['iron'], loc=(x + q * .35, y - .43, .18 + k * .05), rot=(PI / 2, 0, 0), seg=16)
        splinter(f'I{k}', c, M, rng, x, y - .05, 0, 1)
    for k in range(6): crystal(f'O{k}', c, (-1.3 + k * .14, rng.uniform(-.2, .2), .75), (rng.uniform(-.4, .4), rng.uniform(-.4, .2), 1), .4, .11, M['crystal'], 6, rng)
    for k in range(5): crystal(f'P{k}', c, (1.1 + rng.uniform(-.4, .5), -1.0 + rng.uniform(-.2, .2), .02), (rng.uniform(-1, 1), -.3, .5), .35, .1, M['crystal'], 6, rng)
    fx(c, 'ice', (-.95, -.1, .95), 1.2); fx(c, 'glint', (1.2, -1.0, .2), .9)
    c = asset('C04_ENV_FROST_PIT_001', 'Stage 4-2: terraced dig with scaffold boards over deep ice (flat)', shadow=False); rng = random.Random(4241); sheet('Rm', c, M['snow'], 2.6, 1.75, 26, .008); sheet('A', c, M['bare'], 2.35, 1.55, 26, .02); sheet('B', c, M['stone_dark'], 1.95, 1.25, 27, .03); sheet('C', c, M['ice_deep'], 1.5, .92, 28, .04)
    for k in range(3): block(f'P{k}', c, (2.6 - k * .3, .24, .05), M['timber'], (-.2 + k * .2, -.5 + k * .5, .09), (0, 0, .12 - k * .15), rough=.01, seed=k)
    for k in range(6): a = TAU * k / 6; tube(f'S{k}', c, [V(math.cos(a) * 2.2, math.sin(a) * 1.4, 0), V(math.cos(a) * 2.2, math.sin(a) * 1.4, .45)], .035, M['iron'])
    fx(c, 'ice', (.2, 0, .05), 2.2); fx(c, 'frost', (0, 0, .1), 1.6)
    c = asset('C04_ENV_BASE_102', 'Stage 4-2 finish: the hoist house over the main shaft'); rng = random.Random(4251); drift(c, M, 2.8, 2.0, 29)
    block('Ft', c, (4.4, 2.8, .3), M['stone_dark'], (0, 0, .15), rough=.03, seed=1, sub=3); block('H', c, (1.7, 1.7, 1.6), M['steel'], (1.15, .15, 1.1), bevel=.05); gable('R', c, M, 1.7, 1.7, 1.85, .95, loc=(1.15, .15)); lathe('Sh', c, [(0, 0), (.95, 0), (.95, .06), (0, .06)], M['dark'], seg=28).location = (-.75, -.1, .31); torus('Sr', c, 1.0, .13, M['iron'], loc=(-.75, -.1, .4), seg=36)
    for s in (-1, 1):
        for t in (-1, 1): tube(f'L{s}{t}', c, [V(-.75 + s * 1.05, -.1 + t * .85, .3), V(-.75 + s * .35, -.1 + t * .3, 3.4)], .09, M['iron'])
    for z in (1.2, 2.1, 2.9): w = 1.12 - z * .24; block(f'B{z}', c, (w * 2, .07, .09), M['iron'], (-.75, -.1 - w * .8, z), bevel=.01)
    torus('Wh', c, .62, .08, M['brass'], loc=(-.75, -.25, 3.5), rot=(PI / 2, 0, 0), seg=36)
    for k in range(6): a = PI * k / 6; tube(f'Sp{k}', c, [V(-.75 + math.cos(a) * .6, -.25, 3.5 + math.sin(a) * .6), V(-.75 - math.cos(a) * .6, -.25, 3.5 - math.sin(a) * .6)], .025, M['iron'])
    fx(c, 'spin', (-.75, -.3, 3.5), .55); tube('Cb', c, [V(-.15, -.25, 3.5), V(1.0, -.2, 2.2)], .03, M['iron']); tube('Cc', c, [V(-.75, -.1, 3.0), V(-.75, -.1, .5)], .04, M['iron']); sphere('Sg', c, .13, M['glow'], (-.75, -.1, .8), 12, 8); fx(c, 'beacon', (-.75, -.15, .6), 1.4); block('D', c, (.7, .07, 1.0), M['dark'], (1.15, -.73, .8), rough=0); sphere('Al', c, .1, M['amber'], (1.15, -.8, 1.5), 12, 8); fx(c, 'alarm', (1.15, -.8, 1.5), .9); block('W', c, (.4, .06, .35), M['amber'], (1.7, -.72, 1.3), rough=0); icicles('I', c, M, rng, .3, 2.0, -.95, 1.8, 8, .35)


# ============================================================================ 4-3 city beneath the ice
def icecity(M):
    c = asset('C04_ENV_FROST_ICETOWER_001', 'Stage 4-3: bell tower caught whole inside a shell of clear ice'); rng = random.Random(4301); sheet('Rm', c, M['snow'], 2.2, 1.6, 31, .01); sheet('I', c, M['sheet'], 2.0, 1.42, 31, .03)
    lathe('T', c, [(0, 0), (.8, 0), (.8, .25), (.62, .35), (.55, 1.9), (.72, 2.0), (.72, 2.15), (0, 2.15)], M['stone'], seg=8, smooth=False)
    for k in range(4): a = TAU * k / 4 + PI / 4; col(f'C{k}', c, M['bare'], math.cos(a) * .5, math.sin(a) * .5, .7, .08, 2.15)
    lathe('R', c, [(0, 0), (.8, 0), (.45, .5), (.05, 1.15), (0, 1.15)], M['roof'], seg=8, smooth=False).location = (0, 0, 2.85); lathe('Bl', c, [(.22, 0), (.17, .2), (.08, .33), (0, .35)], M['brass'], seg=16).location = (0, 0, 2.4); block('W', c, (.22, .05, .45), M['glow'], (0, -.58, 1.35), rough=0); fx(c, 'ice', (0, -.6, 1.35), 1.5)
    o = rock('Sh', c, M['ice'], (0, .05, 0), (1.15, .95, 2.0), 33, .25, 4, .05); splinter('S', c, M, rng, 1.0, -.4, 6, 1.5, .4); splinter('U', c, M, rng, -1.0, -.3, 5, 1.2, .35); fx(c, 'glint', (.4, -.5, 1.6), 1.1); fx(c, 'frost', (0, -.8, .2), 1.4)
    c = asset('C04_ENV_FROST_ICESTATUE_001', 'Stage 4-3: monumental sage statue breaking through the ice from the chest up'); rng = random.Random(4311); sheet('Rm', c, M['snow'], 2.1, 1.5, 34, .01); sheet('I', c, M['sheet'], 1.9, 1.32, 34, .03); o = len(c.objects); statue('G', c, M, 0, 0, 4.2, M['stone'], 5, staff=True, gold='silver')
    for ob in list(c.objects)[o:]: ob.location.z -= 1.55
    for k in range(9): a = TAU * k / 9 + rng.uniform(-.2, .2); block(f'P{k}', c, (.7, .5, .12), M['ice'], (math.cos(a) * 1.05, math.sin(a) * .8, .12), (math.sin(a) * .5, -math.cos(a) * .5, a), rough=.03, seed=k)
    fx(c, 'ice', (.6, -.65, 2.7), 1.1); icicles('J', c, M, rng, -.5, .5, -.6, 1.5, 6, .4); fx(c, 'icicle', (-.4, -.6, 1.4), 1); fx(c, 'frost', (0, -.9, .2), 1.4)
    c = asset('C04_ENV_FROST_ARCHRUIN_001', 'Stage 4-3: triumphal arch with ice curtains in its openings'); rng = random.Random(4321); drift(c, M, 2.6, 1.2, 35)
    for s in (-1, 1): block(f'P{s}', c, (.8, .95, 2.5), M['stone'], (s * 1.45, 0, 1.25), rough=.05, seed=s + 3, sub=3); block(f'Pb{s}', c, (1.0, 1.15, .3), M['stone_dark'], (s * 1.45, 0, .15), rough=.03, seed=s + 5); block(f'Pn{s}', c, (.4, .06, 1.1), M['silver'], (s * 1.45, -.5, 1.35), bevel=.02)
    arch('A', c, M['stone'], 2.0, 2.45, (0, 0, 0), 0, .8, .4, 11, (7,), 9, piers=False); block('At', c, (3.0, 1.0, .42), M['stone'], (-.35, 0, 2.9), (0, .03, 0), rough=.05, seed=6, sub=3); icicles('I', c, M, rng, -.85, .85, 0, 2.35, 16, 1.2); icicles('J', c, M, rng, -1.7, 1.0, -.5, 2.72, 10, .4); splinter('S', c, M, rng, .9, -.5, 5, .9, .3); fx(c, 'icicle', (.2, -.1, 1.6), 1.1); fx(c, 'ice', (0, -.1, 1.7), 1.7); litter('L', c, [M['stone']], rng, 8, 1.6, 2.4, (.1, .25), .5)
    c = asset('C04_ENV_FROST_ICEDOME_001', 'Stage 4-3: temple dome just under the ice, windows still faintly lit'); rng = random.Random(4331); sheet('Rm', c, M['snow'], 2.75, 1.9, 36, .008); sheet('D', c, M['ice_deep'], 2.55, 1.72, 36, .02)
    dome('Dm', c, M['roof'], 1.5, (0, .1, -.1), 1.0, 30); ribs('Rb', c, M['silver'], 1.5, 1.0, (0, .1, -.1), 10, .05)
    for k in range(10): a = TAU * k / 10; lathe(f'W{k}', c, [(0, 0), (.13, 0), (.13, .06), (0, .06)], M['glow'], seg=12); o = c.objects[-1]; o.location = (math.cos(a) * 1.38, .1 + math.sin(a) * 1.38, .3); o.rotation_euler = (0, 1.1, a)
    tube('Fn', c, [V(0, .1, .9), V(0, .1, 1.7)], .06, M['silver']); star('Fs', c, .3, .1, M['silver'], 8, .04, (0, .08, 1.8), (PI / 2, 0, 0)); o = sphere('Sh', c, 1.75, M['ice'], (0, .1, -.35), 30, 18, .75)
    for k in range(6): a = rng.uniform(0, TAU); tube(f'K{k}', c, [V(math.cos(a) * r, math.sin(a) * r * .68, .05) for r in (1.75, 2.1, 2.45)], .016, M['snow'], 3)
    fx(c, 'ice', (0, -.6, .4), 3.0); fx(c, 'glint', (.6, -.6, .8), 1); fx(c, 'frost', (0, -1, .1), 1.7)
    c = asset('C04_ENV_FROST_STREET_001', 'Stage 4-3: a paved street and its lamps under a clear ice window (flat)', shadow=False); rng = random.Random(4341); sheet('Rm', c, M['snow'], 2.6, 1.5, 37, .008); sheet('D', c, M['ice_deep'], 2.4, 1.33, 37, .02)
    for i in range(7):
        for j in range(3): block(f'P{i}{j}', c, (.5, .38, .03), M['bare'], (-1.65 + i * .55 + j % 2 * .12, -.42 + j * .42, .035), (0, 0, rng.uniform(-.05, .05)), rough=.01, seed=i * 3 + j)
    for x in (-1.2, .9): sphere(f'G{x}', c, .09, M['amber'], (x, .62, .06), 12, 8, .4); fx(c, 'ember', (x, .62, .06), .7)
    for k in range(7): a = rng.uniform(0, TAU); tube(f'K{k}', c, [V(.2 + math.cos(a) * t * 1.7, math.sin(a) * t, .07) for t in (.0, .4, .75, 1.1)], .013, M['snow'], 3)
    fx(c, 'glint', (-.4, 0, .06), .9)
    c = asset('C04_ENV_BASE_103', 'Stage 4-3 finish: the great gate standing under broken ice'); rng = random.Random(4351); sheet('Rm', c, M['snow'], 2.95, 2.05, 38, .008); sheet('I', c, M['sheet'], 2.75, 1.85, 38, .03)
    for s in (-1, 1): block(f'T{s}', c, (1.15, 1.3, 3.0), M['stone'], (s * 1.65, .1, 1.5), rough=.06, seed=s + 2, sub=3); block(f'Tc{s}', c, (1.4, 1.5, .25), M['stone_dark'], (s * 1.65, .1, 3.05), rough=.03, seed=s + 4); lathe(f'Tr{s}', c, [(0, 0), (.85, 0), (.05, 1.15), (0, 1.15)], M['roof'], seg=4, smooth=False).location = (s * 1.65, .1, 3.15); c.objects[-1].rotation_euler = (0, 0, PI / 4); block(f'Sl{s}', c, (.16, .06, 1.1), M['glow'], (s * 1.65, -.58, 1.9), rough=0); fx(c, 'ice', (s * 1.65, -.65, 1.9), 1.4)
    arch('G', c, M['stone'], 2.3, 2.75, (0, .1, 0), 0, 1.0, .42, 13, (), 4, piers=False); block('At', c, (2.5, 1.0, .5), M['stone'], (0, .15, 3.05), rough=.04, seed=8, sub=3); star('Em', c, .42, .14, M['silver'], 8, .05, (0, -.4, 3.05), (PI / 2, 0, 0)); block('Dp', c, (1.8, .1, 2.0), M['dark'], (0, .5, 1.1), rough=0); rock('Ic', c, M['ice'], (0, .25, 0), (1.0, .35, 1.0), 39, .3, 4, .05); icicles('J', c, M, rng, -1.0, 1.0, -.1, 2.6, 14, .9); splinter('S', c, M, rng, 2.2, -.8, 6, 1.4, .4); splinter('U', c, M, rng, -2.2, -.8, 6, 1.2, .4)
    fx(c, 'beacon', (0, 0, 1.2), 1.3); fx(c, 'icicle', (.4, -.1, 2.0), 1); fx(c, 'frost', (0, -.9, .2), 2)


# ============================================================================ 4-4 the frozen observatory
def observatory(M):
    c = asset('C04_ENV_FROST_TELESCOPE_001', 'Stage 4-4: great refractor telescope frozen on its last star'); rng = random.Random(4401); drift(c, M, 2.2, 1.6, 41)
    lathe('B', c, [(0, 0), (1.5, 0), (1.5, .22), (1.25, .3), (0, .3)], M['stone_dark'], seg=12, smooth=False); torus('Tr', c, 1.2, .07, M['brass'], loc=(0, 0, .34), seg=48); lathe('P', c, [(0, 0), (.5, 0), (.36, .4), (.3, 1.1), (.42, 1.25), (0, 1.25)], M['iron'], seg=12).location = (0, 0, .3)
    a = V(-1.35, -.3, 1.0); b = V(1.5, .3, 3.0); taper_tube('T', c, [a, a.lerp(b, .35), a.lerp(b, .36), b], [.2, .24, .33, .42], M['brass'], 18, 1)
    for t in (.02, .34, .62, .97): p = a.lerp(b, t); o = torus(f'R{t}', c, .24 + t * .2, .045, M['silver'], loc=p, seg=30); o.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler()
    o = lathe('L', c, [(0, 0), (.38, 0), (.3, .1), (0, .14)], M['glass'], seg=26); o.location = b; o.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler(); fx(c, 'ice', b, 1.3); fx(c, 'glint', b, 1.2)
    for s in (-1, 1): block(f'Yk{s}', c, (.2, .12, .95), M['iron'], (0, s * .42, 1.9), bevel=.03)
    icicles('I', c, M, rng, -.8, 1.2, 0, 1.75, 10, .5); splinter('S', c, M, rng, -1.0, -.7, 5, .8, .3); fx(c, 'icicle', (.9, 0, 2.2), 1)
    c = asset('C04_ENV_FROST_ARMILLARY_001', 'Stage 4-4: armillary sphere seized by frost, one ring snapped'); rng = random.Random(4411); drift(c, M, 2.0, 1.5, 42); lathe('B', c, [(0, 0), (1.3, 0), (1.3, .2), (1.0, .3), (.5, .7), (0, .7)], M['stone'], seg=10, smooth=False)
    for k, (r, rot, arc, m) in enumerate(((1.3, (PI / 2, 0, .4), TAU, 'brass'), (1.18, (PI / 2, 0, 1.9), TAU, 'silver'), (1.24, (.35, .2, 0), TAU * .72, 'brass'), (1.0, (1.1, .6, 0), TAU, 'silver'))): torus(f'R{k}', c, r, .06, M[m], a0=.6, arc=arc, loc=(0, 0, 1.95), rot=rot, seg=60, rseg=7)
    tube('Ax', c, [V(-.45, 0, .7), V(.45, 0, 3.25)], .05, M['iron']); sphere('S', c, .3, M['glow'], (0, 0, 1.95), 20, 14); fx(c, 'ice', (0, -.1, 1.95), 2.0); sphere('P1', c, .12, M['silver'], (.75, -.5, 2.4), 12, 8); sphere('P2', c, .09, M['brass'], (-.9, -.2, 1.5), 12, 8); torus('Fl', c, 1.1, .055, M['brass'], a0=0, arc=1.6, loc=(1.0, -.9, .1), seg=40); icicles('I', c, M, rng, -.9, .9, -.5, 1.0, 9, .4); fx(c, 'crackle', (0, -.1, 1.95), .9)
    c = asset('C04_ENV_FROST_LENS_001', 'Stage 4-4: focusing lens array on iron yokes'); rng = random.Random(4421); drift(c, M, 2.3, 1.1, 43); block('B', c, (3.8, 1.1, .22), M['stone_dark'], (0, 0, .11), rough=.025, seed=1)
    for k, (x, r) in enumerate(((-1.25, .75), (0, .6), (1.15, .45))): z = .35 + r; lathe(f'L{k}', c, [(0, -.07), (r * .7, -.05), (r * .95, 0), (r * .7, .05), (0, .07)], M['glass' if k != 1 else 'ice'], seg=32); o = c.objects[-1]; o.location = (x, 0, z); o.rotation_euler = (PI / 2 - .25, 0, .25); torus(f'R{k}', c, r, .07, M['brass'], loc=(x, 0, z), rot=(PI / 2 - .25, 0, .25), seg=40); tube(f'S{k}', c, [V(x, .05, .2), V(x, .05, .4)], .12, M['iron']); fx(c, 'ice', (x, -.1, z), r * 1.6)
    fx(c, 'flow', (-1.2, -.1, 1.0), 1.4); fx(c, 'glint', (-1.25, -.2, 1.3), 1); icicles('I', c, M, rng, -1.9, 1.7, -.5, .2, 5, .15)
    c = asset('C04_ENV_FROST_RELAY_001', 'Stage 4-4: damaged star relay desk under a cracked dial'); rng = random.Random(4431); drift(c, M, 1.8, 1.2, 44); block('D', c, (2.7, .9, .85), M['steel'], (0, 0, .43), bevel=.05); block('T', c, (2.6, .75, .07), M['iron'], (0, -.05, .9), (.3, 0, 0), bevel=.01)
    for k in range(7): block(f'K{k}', c, (.2, .04, .13), M['glow' if k in (1, 4) else 'amber' if k == 5 else 'dark'], (-1.0 + k * .33, -.47, .6), bevel=.01)
    lathe('Dl', c, [(0, 0), (.85, 0), (.85, .1), (0, .1)], M['stone'], seg=32); o = c.objects[-1]; o.location = (0, .4, 1.8); o.rotation_euler = (PI / 2 - .15, 0, 0); torus('Dr', c, .87, .07, M['brass'], loc=(0, .34, 1.8), rot=(PI / 2 - .15, 0, 0), seg=40)
    for k in range(12): a = TAU * k / 12; block(f'M{k}', c, (.05, .04, .16 if k % 3 == 0 else .09), M['silver'], (math.cos(a) * .7, .28, 1.8 + math.sin(a) * .7), (0, -a + PI / 2, 0), bevel=0)
    star('Hd', c, .55, .06, M['glow'], 4, .03, (0, .25, 1.8), (PI / 2 - .15, 0, 0)); fx(c, 'flicker', (-.67, -.5, .6), .7); fx(c, 'flicker', (.33, -.5, .6), .7); fx(c, 'ice', (0, .2, 1.8), 1.2); fx(c, 'spark', (.9, -.3, .9), .9); splinter('S', c, M, rng, 1.35, -.2, 5, 1.2, .25)
    c = asset('C04_ENV_FROST_DISH_001', 'Stage 4-4: toppled signal dish filled with snow'); rng = random.Random(4441); drift(c, M, 2.2, 1.5, 45)
    o = lathe('D', c, [(0, 0), (.6, .06), (1.15, .3), (1.5, .68), (1.46, .72), (1.1, .38), (.58, .14), (0, .08)], M['steel'], seg=36); o.location = (.2, .1, .45); o.rotation_euler = (.5, .35, 0); o = sphere('Sn', c, .95, M['snow'], (.32, -.02, .72), 20, 12, .25); o.rotation_euler = (.5, .35, 0)
    for k in range(3): a = TAU * k / 3; tube(f'A{k}', c, [V(.2 + math.cos(a) * 1.2, .1 + math.sin(a) * 1.0, 1.0), V(.75, -.75, 1.95)], .035, M['iron'])
    sphere('F', c, .14, M['red'], (.75, -.75, 1.95), 12, 8); fx(c, 'alarm', (.75, -.75, 1.95), .7); block('M', c, (.5, .5, .9), M['iron'], (-1.0, .4, .4), (.2, -.5, 0), bevel=.05); fx(c, 'snow', (.3, 0, 1.2), 1.1)
    c = asset('C04_ENV_BASE_104', 'Stage 4-4 finish: the frozen observatory, dome open to the dark'); rng = random.Random(4451); drift(c, M, 2.9, 2.1, 46)
    lathe('F', c, [(0, 0), (2.35, 0), (2.35, .25), (2.1, .35), (0, .35)], M['stone_dark'], seg=14, smooth=False); lathe('W', c, [(0, .3), (1.75, .3), (1.7, 1.5), (1.88, 1.6), (1.88, 1.78), (0, 1.78)], M['stone'], seg=14, smooth=False); dome('D', c, M['roof'], 1.72, (0, 0, 1.78), 1.45, 40, arc=TAU * .84, a0=-PI / 2 + TAU * .08, thick=.09); ribs('R', c, M['silver'], 1.73, 1.46, (0, 0, 1.78), 10, .05, -PI / 2 + TAU * .08, TAU * .84)
    a = V(0, .3, 1.9); b = V(.1, -1.25, 3.5); taper_tube('T', c, [a, a.lerp(b, .5), a.lerp(b, .51), b], [.26, .28, .38, .45], M['brass'], 18, 2); o = lathe('L', c, [(0, 0), (.4, 0), (.3, .1), (0, .14)], M['glass'], seg=26); o.location = b; o.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler(); fx(c, 'beacon', b, 1.0); fx(c, 'glint', b, 1.2)
    for k in range(7): a = -PI / 2 + (k - 3) * .42; block(f'Wn{k}', c, (.26, .06, .6), M['glow' if k in (1, 2, 5) else 'dark'], (math.cos(a) * 1.73, math.sin(a) * 1.73, 1.0), (0, 0, a + PI / 2), rough=0)
    for k in (1, 2, 5): a = -PI / 2 + (k - 3) * .42; fx(c, 'flicker', (math.cos(a) * 1.78, math.sin(a) * 1.78, 1.0), .7)
    icicles('I', c, M, rng, -1.5, 1.5, -1.5, 1.55, 12, .4); splinter('S', c, M, rng, 2.1, -.7, 6, 1.5, .35); fx(c, 'snow', (0, 0, 3.0), 1.5); steps('St', c, M['stone'], 1.0, 1, 2, -2.1, .13, .22)


# ============================================================================ 4-5 the executioner's citadel
def greataxe(prefix, c, M, x, y, z, h, rot=(0, 0, 0)):
    """Executioner's axe, blade down in the stone: haft, double collar, crescent head."""
    n = len(c.objects); tube(prefix + 'H', c, [V(0, 0, .55 * h), V(0, 0, 1.55 * h)], .06 * h, M['iron']); sphere(prefix + 'P', c, .09 * h, M['silver'], (0, 0, 1.6 * h), 12, 8)
    for q in (-1, 1):
        pts = [(0, .28), (.22, .3), (.62, .52), (.74, .1), (.66, -.3), (.3, -.1), (0, -.12)]; plate(f'{prefix}B{q}', c, [(q * a * h, b * h) for a, b in (pts if q > 0 else pts[::-1])], .07 * h, M['silver'], (0, 0, .45 * h), (PI / 2, 0, 0), .025 * h)
        plate(f'{prefix}E{q}', c, [(q * a * h, b * h) for a, b in ([(.62, .52), (.74, .1), (.66, -.3), (.6, .1)] if q > 0 else [(.62, .52), (.74, .1), (.66, -.3), (.6, .1)][::-1])], .085 * h, M['crystal'], (0, 0, .45 * h), (PI / 2, 0, 0), .01)
    torus(prefix + 'C', c, .1 * h, .035 * h, M['silver'], loc=(0, 0, .78 * h), seg=16)
    e = __import__('mathutils').Euler(rot).to_matrix().to_4x4(); e.translation = V(x, y, z)
    for o in list(c.objects)[n:]: bpy.context.view_layer.update(); o.matrix_world = e @ o.matrix_world


def citadel(M):
    c = asset('C04_ENV_FROST_AXE_001', 'Stage 4-5: giant execution axe standing in split ice'); rng = random.Random(4501); drift(c, M, 2.0, 1.4, 51); lathe('B', c, [(0, 0), (1.5, 0), (1.5, .2), (1.3, .3), (0, .3)], M['stone_dark'], seg=8, smooth=False); greataxe('A', c, M, 0, 0, .45, 1.95, (0, .1, 0)); splinter('S', c, M, rng, 0, -.15, 10, .9, .8, lean=1.2)
    for s in (-1, 1): tube(f'Ch{s}', c, [V(s * 1.25, -.3, .3), V(s * .8, -.2, .8), V(s * .2, -.1, 1.9)], .04, M['iron'])
    fx(c, 'ice', (0, -.2, .8), 2.2); fx(c, 'glint', (-.8, -.2, 1.5), 1.2); fx(c, 'glint', (.9, -.2, 1.3), 1.2); fx(c, 'frost', (0, -.7, .3), 1.4)
    c = asset('C04_ENV_FROST_EXECUTIONER_001', 'Stage 4-5: hooded royal executioner, armoured in ice'); rng = random.Random(4511); drift(c, M, 1.6, 1.2, 52); statue('E', c, M, 0, 0, 3.1, M['stone'], 11, gold='silver')
    for s in (-1, 1): sphere(f'Pd{s}', c, .3, M['silver'], (s * .46, 0, 2.25), 16, 10, .8); crystal(f'Ps{s}', c, (s * .5, 0, 2.3), (s * .8, 0, 1), .55, .1, M['ice'], 5, rng); sphere(f'Ey{s}', c, .035, M['glow'], (s * .075, -.28, 3.0), 8, 6)
    greataxe('A', c, M, 0, -.6, .45, .95); plate('Cl', c, [(-.42, 0), (.42, 0), (.6, -1.9), (-.6, -1.9)], .05, M['red_cloth'], (0, .38, 2.25), (PI / 2 - .08, 0, 0), 0); fx(c, 'ice', (0, -.4, 3.0), .6); splinter('S', c, M, rng, .9, -.4, 4, .8, .25); fx(c, 'frost', (0, -.6, .4), 1)
    c = asset('C04_ENV_FROST_BLOCK_001', 'Stage 4-5: judgement dais, chains and the empty block'); rng = random.Random(4521); drift(c, M, 2.2, 1.5, 53)
    for j, r in enumerate((1.9, 1.55)): lathe(f'S{j}', c, [(0, 0), (r, 0), (r, .2), (0, .2)], M['stone_dark' if j else 'stone'], seg=8, smooth=False).location = (0, 0, j * .2)
    torus('Rg', c, 1.2, .05, M['silver'], loc=(0, 0, .42), seg=8, rseg=5); block('Bk', c, (1.0, .6, .6), M['bare'], (0, 0, .7), rough=.04, seed=2, sub=2); block('Nt', c, (.4, .62, .2), M['dark'], (0, 0, .95), rough=0); greataxe('A', c, M, .85, .1, .45, .85, (0, .35, 0))
    for k in range(6): a = TAU * k / 6 + .5; x, y = math.cos(a) * 1.5, math.sin(a) * 1.3; lathe(f'P{k}', c, [(0, 0), (.14, 0), (.1, .9), (0, 1.05)], M['iron'], seg=6, smooth=False).location = (x, y, .2); b = a + TAU / 6; tube(f'C{k}', c, [V(x, y, 1.05), V(math.cos(a + .52) * 1.35, math.sin(a + .52) * 1.15, .65), V(math.cos(b) * 1.5, math.sin(b) * 1.3, 1.05)], .035, M['iron'])
    fx(c, 'frost', (0, -.5, .5), 1.6); fx(c, 'ice', (0, 0, .5), 2.2)
    c = asset('C04_ENV_FROST_RAMPART_001', 'Stage 4-5: citadel rampart with ice blades and the royal cloth'); rng = random.Random(4531); drift(c, M, 2.7, 1.0, 54); block('W', c, (4.6, .75, 1.7), M['stone_dark'], (0, 0, .85), rough=.06, seed=3, sub=3); block('T', c, (4.8, .95, .2), M['stone'], (0, 0, 1.72), rough=.03, seed=4)
    for k in range(6): plate(f'M{k}', c, [(-.24, 0), (.24, 0), (.2, .45), (0, .8), (-.2, .45)], .4, M['stone'], (-2.0 + k * .8, 0, 1.8), (PI / 2, 0, 0), .03)
    for s in (-1, 1): plate(f'B{s}', c, [(-.42, 0), (.42, 0), (.42, -1.0), (0, -1.35), (-.42, -1.0)], .03, M['red_cloth'], (s * 1.2, -.42, 1.62), (PI / 2, 0, 0), 0); star(f'Bs{s}', c, .24, .08, M['silver'], 4, .02, (s * 1.2, -.45, 1.05), (PI / 2, 0, 0))
    splinter('S', c, M, rng, 0, -.5, 6, 1.3, .35); splinter('U', c, M, rng, 2.1, -.45, 4, .9, .25); fx(c, 'ice', (0, -.6, .7), 1.3); fx(c, 'snow', (0, 0, 2.1), 1.6); icicles('I', c, M, rng, -2.2, 2.2, -.5, 1.65, 12, .35)
    c = asset('C04_ENV_FROST_BRAZIER_001', 'Stage 4-5: cold-fire braziers on iron claws'); rng = random.Random(4541); drift(c, M, 1.5, .9, 55)
    for k, (x, h) in enumerate(((-.65, 1.25), (.65, 1.0))):
        for j in range(3): a = TAU * j / 3 + .5; taper_tube(f'L{k}{j}', c, [V(x + math.cos(a) * .45, math.sin(a) * .35, 0), V(x + math.cos(a) * .12, math.sin(a) * .1, h * .55), V(x + math.cos(a) * .4, math.sin(a) * .35, h + .15)], [.05, .045, .02], M['iron'], 7, j)
        lathe(f'B{k}', c, [(0, 0), (.2, .02), (.42, .22), (.38, .25), (0, .12)], M['iron'], seg=14).location = (x, 0, h - .1)
        for j in range(6): a = TAU * j / 6; crystal(f'F{k}{j}', c, (x + math.cos(a) * .15, math.sin(a) * .13, h), (math.cos(a) * .25, math.sin(a) * .2, 1), .35 + .2 * (j % 3), .07, M['crystal'], 5, rng)
        fx(c, 'ice', (x, -.05, h + .3), 1.4); fx(c, 'wisp', (x, -.05, h + .4), .9)
    c = asset('C04_ENV_FROST_SPIRE_001', 'Stage 4-5: frozen celestial engine, rings locked around a spire of ice'); rng = random.Random(4551); drift(c, M, 1.9, 1.4, 56); lathe('B', c, [(0, 0), (1.4, 0), (1.4, .25), (1.1, .4), (0, .4)], M['stone_dark'], seg=6, smooth=False); crystal('M', c, (0, 0, .3), (.03, 0, 1), 3.4, .5, M['ice_deep'], 7, rng)
    for k in range(7): a = TAU * k / 7; crystal(f'S{k}', c, (math.cos(a) * .55, math.sin(a) * .45, .3), (math.cos(a) * .4, math.sin(a) * .3, 1), rng.uniform(.7, 1.5), .17, M['ice'], 6, rng)
    for k, (z, r, t) in enumerate(((1.35, 1.1, .25), (2.1, .85, -.3), (2.75, .6, .2))): torus(f'R{k}', c, r, .07, M['silver' if k % 2 else 'brass'], a0=.5 + k, arc=TAU * (.82 if k != 1 else 1), loc=(0, 0, z), rot=(t, t * .7, 0), seg=48)
    fx(c, 'ice', (0, -.3, 1.6), 2.4); fx(c, 'glint', (.1, -.2, 3.0), 1.3); fx(c, 'crackle', (0, -.3, 2.0), 1)
    c = asset('C04_ENV_BASE_105', "Stage 4-5 finish: the Executioner's citadel keep, twin axe towers over a frozen door"); rng = random.Random(4561); drift(c, M, 3.0, 2.1, 57)
    for j, (w, d) in enumerate(((5.2, 3.3), (4.6, 2.9))): block(f'F{j}', c, (w, d, .22), M['stone_dark'], (0, 0, .11 + j * .22), rough=.03, seed=j, sub=3)
    block('K', c, (2.3, 1.8, 2.3), M['stone_dark'], (0, .15, 1.55), rough=.07, seed=5, sub=3); block('Kc', c, (2.6, 2.1, .22), M['stone'], (0, .15, 2.75), rough=.03, seed=6)
    for k in range(5): plate(f'Km{k}', c, [(-.2, 0), (.2, 0), (.16, .5), (0, 1.0 if k == 2 else .75), (-.16, .5)], .35, M['stone'], (-1.0 + k * .5, -.65, 2.8), (PI / 2, 0, 0), .03)
    for s in (-1, 1):
        lathe(f'T{s}', c, [(0, 0), (.75, 0), (.62, .4), (.52, 2.5), (.75, 2.75), (.75, 2.95), (0, 2.95)], M['stone'], seg=6, smooth=False).location = (s * 1.75, -.15, .4); lathe(f'Tr{s}', c, [(0, 0), (.85, 0), (.35, .7), (.04, 1.6), (0, 1.6)], M['roof'], seg=6, smooth=False).location = (s * 1.75, -.15, 3.35); block(f'Ts{s}', c, (.13, .06, .8), M['glow'], (s * 1.75, -.72, 2.1), rough=0); fx(c, 'ice', (s * 1.75, -.75, 2.1), 1.1)
        plate(f'Ax{s}', c, [(s * a, b) for a, b in ([(0, .3), (.55, .6), (.7, .1), (.6, -.5), (0, -.2)] if s > 0 else [(0, .3), (.55, .6), (.7, .1), (.6, -.5), (0, -.2)][::-1])], .1, M['silver'], (s * 2.2, -.2, 2.2), (PI / 2, 0, 0), .03); splinter(f'S{s}', c, M, rng, s * 2.3, -1.0, 6, 1.4, .35); plate(f'Bn{s}', c, [(-.28, 0), (.28, 0), (.28, -1.3), (0, -1.65), (-.28, -1.3)], .03, M['red_cloth'], (s * .82, -.8, 2.6), (PI / 2, 0, 0), 0)
    leaf = [(-.5, 0), (.5, 0), (.5, 1.0), (0, 1.6), (-.5, 1.0)]; plate('Df', c, [(a * 1.35, b * 1.1) for a, b in leaf], .2, M['silver'], (0, -.78, .44), (PI / 2, 0, 0), .03); plate('D', c, leaf, .24, M['dark'], (0, -.82, .44), (PI / 2, 0, 0), 0); plate('Dg', c, [(-.06, 0), (.06, 0), (.06, 1.0), (0, 1.2), (-.06, 1.0)], .26, M['glow'], (0, -.84, .5), (PI / 2, 0, 0), 0)
    crystal('Cr', c, (0, .2, 2.8), (0, 0, 1), 1.5, .28, M['crystal'], 6, rng); fx(c, 'beacon', (0, 0, 3.6), 1.4); fx(c, 'ice', (0, -.95, 1.0), 1.5); fx(c, 'snow', (0, 0, 3.6), 1.6); fx(c, 'frost', (0, -1.3, .5), 1.9); icicles('I', c, M, rng, -1.1, 1.1, -.95, 2.7, 10, .4); steps('St', c, M['stone'], 1.2, 1, 2, -1.45, .2, .22)


def main():
    start(); M = materials()
    shared(M); settlement(M); excavation(M); icecity(M); observatory(M); citadel(M)
    finish(4, 'FROST', sway={'C04_ENV_FROST_DEADTREE_001': .25})


if __name__ == '__main__': main()
