"""Procedural source for Ashen Divide (Stage 1-3 The Broken Frequency, Emberfall Expanse): a volcanic canyon holding an
ancient celestial transmission station, abandoned for centuries.

    blender -b --factory-startup --python ashen_divide_structures.py

Builds ArtSource/Blender/Environment/Chapter01/C01_ENV_CANYON_001.blend holding these marked assets, rendered by the
BlenderPipeline exporter (60 degree orthographic camera, Emberfall lights, transparent film). A new family: ash-dusted
basalt and glassy obsidian, weathered dark iron and old bronze of the station builders, astral stone with gold
celestial engravings, restrained purple signal light and small amber magma light. Every placed structure is its own
model (no repeats, nothing re-coloured from Stage 1-2).

    Zone A, Canyon Entrance
    C01_ENV_CANYON_GATE_001        damaged entrance gate (route start, 12.8 m frame, road leaves it heading +X):
                                   two bronze-framed gate towers set into basalt canyon walls, the lintel fallen
    C01_ENV_CANYON_CLIFF_001       enormous basalt cliff formation: columnar basalt, layered strata, ash on top
    C01_ENV_CANYON_OBSIDIAN_001    jagged obsidian spires with amber hearts
    C01_ENV_CANYON_PYLON_001       fallen metallic pylon, its ribs bent, a snapped cable
    C01_ENV_CANYON_FISSURE_001     glowing magma fissure (ground level, decorative)
    Zone B, Abandoned Transmission Complex
    C01_ENV_CANYON_TOWER_001       ancient transmission spire: stone core wrapped in bronze ribs, broken emitter crown
    C01_ENV_CANYON_TOWER_002       second transmission spire, snapped at mid height, its upper half fallen
    C01_ENV_CANYON_ANTENNA_001     broken antenna mast: leaning, prongs bent, cables hanging
    C01_ENV_CANYON_DISH_001        circular communication dish on a yoke (the one that turns in the mission)
    C01_ENV_CANYON_GENERATOR_001   damaged relay generator: finned housing split open on dim coils
    C01_ENV_CANYON_MACHINERY_001   half-buried machinery: a great geared ring and housing sunk in ash
    C01_ENV_CANYON_CORE_001        ancient power core: a caged dark sphere on a stone socket
    C01_ENV_CANYON_RECEIVER_001    signal receiver: tripod, receiver ring and gold prongs
    C01_ENV_CANYON_CRYSTALS_001    dark celestial crystals
    C01_ENV_CANYON_VENT_001        geothermal vent: crusted cone, amber throat
    C01_ENV_CANYON_BOULDERS_001    fractured volcanic boulders split by a magma seam
    C01_ENV_CANYON_SHELF_001       collapsed canyon shelf: tilted strata slabs and scree
    C01_ENV_CANYON_CLIFF_002       layered canyon wall segment with a collapsed shelf
    ground-level pieces (decorative, never block building)
    C01_ENV_CANYON_WALKWAY_001     broken metallic walkway on low stone supports
    C01_ENV_CANYON_CONDUIT_001     energy conduit segments in a stone channel
    C01_ENV_CANYON_PLATFORM_001    ruined control platform floor with engraved rings
    C01_ENV_CANYON_ROCKS_001       small basalt rocks
    C01_ENV_CANYON_ASH_001         ash deposits and drifts over half-buried stone
    C01_ENV_CANYON_DEBRIS_001      metallic fragments, broken antenna components and damaged cable segments
    C01_ENV_CANYON_PLATES_001      cracked stone plates and ancient engraved plates
    C01_ENV_CANYON_MARKERS_001     small glowing signal markers and small energy vents
    Zone C, Primary Relay Station
    C01_ENV_CANYON_STATION_001     the Primary Relay Station (modelled at 12.8 m, fitted into the 6.4 m frame): a massive
                                   broken antenna ring facing the sky, a floating signal core, a partially destroyed
                                   control platform, energy conduits, flanking metal masts and gold engravings
    C01_ENV_CANYON_CONSOLE_001     the ancient communication console (scanner interface; the runtime lights it)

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
mat_stone, mat_metal, mat_crystal, mat_magma = _ns['mat_stone'], _ns['mat_metal'], _ns['mat_crystal'], _ns['mat_magma']
marked, rock, taper_tube = P['marked'], P['rock'], P['taper_tube']
sphere, obj = _ns['sphere'], _ns['obj']
TAU = math.tau
BLENDER_ROOT = Path(__file__).resolve().parents[2]


# ============================================================================ materials
def mat_dusted(name, a, b, dust=(.1, .095, .09), cover=.5, scale=3.0, rough=.88, glow=None, glow_strength=0.0):
    """Basalt with fine ash settled on every up-facing surface; optional faint amber seams (Ashen Divide)."""
    nb = NB(name)
    base = nb.ramp(nb.noise(scale, 10, .6).outputs['Fac'], [(.3, a), (.55, tuple(x * .55 + y * .45 for x, y in zip(a, b))), (.78, b)])
    v = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=scale * 2.2); nb.link(nb.co, v.inputs['Vector'])
    crack = nb.mrange(v.outputs['Distance'], 0, .022, 1, 0)
    base = nb.mixc(nb.math('MULTIPLY', crack, .7), base, tuple(x * .2 for x in a))
    g = nb.n('ShaderNodeNewGeometry'); sep = nb.n('ShaderNodeSeparateXYZ'); nb.link(g.outputs['Normal'], sep.inputs[0])
    up = nb.mrange(sep.outputs['Z'], .2, .8)
    m = nb.math('MULTIPLY', up, nb.mrange(nb.noise(9.0, 10, .7).outputs['Fac'], .5 - cover * .22, .62 - cover * .22))
    col = nb.mixc(nb.math('MULTIPLY', m, .85), base, dust)
    col = nb.mixc(nb.math('MULTIPLY', nb.cavity(.44, .52), .3), col, tuple(x * .4 for x in a), 'MULTIPLY')
    h = nb.math('SUBTRACT', nb.noise(scale * 5, 8, .6).outputs['Fac'], nb.math('MULTIPLY', crack, .9))
    emit, es = None, 0.0
    if glow:
        mask = nb.mrange(nb.noise(.8, 2).outputs['Fac'], .6, .66)
        fine = nb.mrange(v.outputs['Distance'], 0, .007, 1, 0)
        es = nb.math('MULTIPLY', nb.math('MULTIPLY', fine, mask), glow_strength); emit = glow
    return nb.bsdf(col, rough, 0.0, nb.bump(h, .55), emit, es)


def mat_astral(name, a, b, scale=2.6):
    """Dressed astral stone of the station builders: fine-grained, faintly banded, chipped edges darkened."""
    nb = NB(name)
    mp = nb.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 5.0); nb.link(nb.co, mp.inputs['Vector'])
    band = nb.n('ShaderNodeTexNoise', Scale=scale, Detail=6, Roughness=.5); nb.link(mp.outputs['Vector'], band.inputs['Vector'])
    col = nb.ramp(band.outputs['Fac'], [(.35, a), (.65, b)])
    col = nb.mixc(nb.math('MULTIPLY', nb.cavity(.45, .53), .35), col, tuple(x * .35 for x in a), 'MULTIPLY')
    pit = nb.noise(scale * 9, 4, .6).outputs['Fac']
    col = nb.mixc(nb.math('MULTIPLY', nb.mrange(pit, .62, .7), .4), col, tuple(x * .5 for x in a))
    return nb.bsdf(col, .7, 0.0, nb.bump(nb.math('ADD', pit, band.outputs['Fac']), .25, .01))


def canyon_materials():
    M = P['volcanic_materials'](P['materials']())
    M['basalt'] = mat_dusted('C01_AD_Basalt', (.016, .014, .015), (.072, .064, .062), cover=.32, glow=(1.0, .34, .05), glow_strength=1.2)
    M['basalt_ash'] = mat_dusted('C01_AD_BasaltAsh', (.02, .018, .018), (.085, .078, .075), cover=.55, scale=2.4)
    M['strata'] = mat_dusted('C01_AD_Strata', (.03, .024, .022), (.115, .092, .08), cover=.4, scale=1.6)
    M['obsidian_vein'] = mat_stone('C01_AD_ObsidianVein', (.005, .004, .007), (.03, .025, .04), (1.0, .38, .06), 1.6, scale=3.0, crevice=.012, rough=.18)
    M['ash'] = mat_stone('C01_AD_Ash', (.055, .052, .05), (.12, .114, .108), None, 0, scale=7.0, crevice=.006, rough=.96)
    M['sulfur'] = mat_stone('C01_AD_VentCrust', (.12, .1, .06), (.3, .26, .15), None, 0, scale=5.0, crevice=.01, rough=.9)
    M['iron'] = mat_metal('C01_AD_IronDark', (.085, .08, .085), .5, 1.0, .5, ((.12, .055, .03), .55))      # rust bloom
    M['iron_burnt'] = mat_metal('C01_AD_IronBurnt', (.05, .045, .045), .62, 1.0, .6, ((.1, .05, .03), .4))
    M['bronze'] = mat_metal('C01_AD_Bronze', (.3, .2, .1), .45, 1.0, .5, ((.05, .06, .045), .6))
    M['astral'] = mat_astral('C01_AD_AstralStone', (.055, .05, .048), (.2, .185, .172))
    M['astral_dark'] = mat_astral('C01_AD_AstralStoneDark', (.03, .028, .036), (.11, .1, .115), 3.4)
    M['core'] = mat_crystal('C01_AD_SignalCore', (.3, .12, .55), (.62, .3, 1.0), 1.5)
    M['core_dim'] = mat_crystal('C01_AD_SignalCoreDim', (.1, .05, .18), (.5, .25, .9), .35)
    M['conduit'] = NB('C01_AD_Conduit').bsdf((.1, .05, .18), .35, 0.0, None, (.55, .26, 1.0), .6)
    M['conduit_dim'] = NB('C01_AD_ConduitDim').bsdf((.035, .03, .05), .45, .3, None, (.5, .25, 1.0), .1)
    M['darkcrystal'] = mat_crystal('C01_AD_DarkCrystal', (.07, .04, .12), (.45, .2, .9), .75)
    M['amberlight'] = NB('C01_AD_AmberLight').bsdf((1.0, .55, .18), .3, 0.0, None, (1.0, .52, .14), 3.0)
    M['magma'] = mat_magma('C01_AD_Magma', (1.0, .4, .06), strength=2.6)
    M['screen'] = NB('C01_AD_DarkScreen').bsdf((.008, .01, .02), .06, 0.0, None, (.3, .2, .6), .08, coat=1.0)
    M['cable'] = NB('C01_AD_Cable').bsdf((.02, .019, .02), .55, 0.0, None)
    return M


# ============================================================================ geometry helpers
def prism(name, coll, mat, x, y, r, h, sides=6, seed=0, tilt=(0, 0), top_chip=.12):
    """Columnar basalt prism: a hexagonal column with a chipped, slanted top."""
    rng = random.Random(seed)
    bm = bmesh.new(); lo, hi = [], []
    tz = [h * (1 - rng.uniform(0, top_chip)) for _ in range(sides)]
    for k in range(sides):
        a = TAU * k / sides + rng.uniform(-.06, .06); rr = r * rng.uniform(.9, 1.05)
        lo.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, -.05)))
        hi.append(bm.verts.new((math.cos(a) * rr * .97, math.sin(a) * rr * .97, tz[k])))
    for k in range(sides):
        j = (k + 1) % sides; bm.faces.new((lo[k], lo[j], hi[j], hi[k]))
    bm.faces.new(hi); bm.faces.new(list(reversed(lo)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj(name, coll, bm, mat, mods=[('BEVEL', dict(width=.018, segments=2, limit_method='ANGLE'))])
    o.location = (x, y, 0); o.rotation_euler = (tilt[0], tilt[1], rng.uniform(0, TAU))
    return o


def slab(name, coll, mat, loc, size, rot=(0, 0, 0), seed=0, rough=.05):
    return block(name, coll, size, mat, loc, rot, rough=rough, seed=seed, sub=2)


def ribbed_spire(prefix, c, M, h, r0, r1, ribs=3, seed=0, crown=True, break_at=None):
    """Transmission spire of the ancient builders: a tapering astral-stone core, bronze ribs spiralling up it,
    stacked iron collars and (if crown) a split crown of curved prongs around a dim emitter crystal."""
    rng = random.Random(seed); top = break_at or h
    lathe(prefix + '_Plinth', c, [(0, 0), (r0 * 2.1, 0), (r0 * 2.1, .2), (r0 * 1.75, .28), (r0 * 1.6, .45), (0, .45)], M['astral_dark'], seg=8, smooth=False)
    star(prefix + '_PlinthStar', c, r0 * 1.5, r0 * .5, M['gold'], 8, .015, (0, 0, .455))
    prof = [(0, .4), (r0, .4)] + [(r0 + (r1 - r0) * t, .4 + (top - .4) * t) for t in (.35, .7, 1.0)] + [(0, top)]
    lathe(prefix + '_Core', c, prof, M['astral'], seg=10, smooth=False)
    for k in range(ribs):
        pts = []
        for i in range(9):
            t = i / 8; z = .45 + (top - .5) * t; r = (r0 + (r1 - r0) * t) * 1.18; a = TAU * k / ribs + t * 1.4
            pts.append(Vector((math.cos(a) * r, math.sin(a) * r, z)))
        tube(f'{prefix}_Rib_{k}', c, pts, .045 * (r0 / .3), M['bronze'])
    for i, t in enumerate((.18, .45, .72)):
        if .4 + (h - .4) * t > top - .1: continue
        z = .4 + (h - .4) * t; r = (r0 + (r1 - r0) * t) * 1.22
        torus(f'{prefix}_Collar_{i}', c, r, .045, M['iron'], loc=(0, 0, z), seg=10, rseg=6)
        for k in range(6):
            a = TAU * k / 6 + i
            star(f'{prefix}_Glyph_{i}_{k}', c, .05, .018, M['gold'], 4, .008, (math.cos(a) * r * .9, math.sin(a) * r * .9, z + .12), (math.pi / 2, 0, a + math.pi / 2))
    if crown and not break_at:
        torus(prefix + '_CrownRing', c, r1 * 1.6, .05, M['bronze'], loc=(0, 0, h + .05), seg=24, rseg=6)
        for k in range(5):
            a = TAU * k / 5 + .3; bent = k == 2
            pts = [Vector((math.cos(a) * r1 * 1.5, math.sin(a) * r1 * 1.5, h)), Vector((math.cos(a) * r1 * 2.4, math.sin(a) * r1 * 2.4, h + .5)),
                   Vector((math.cos(a) * r1 * (1.6 if not bent else 3.4), math.sin(a) * r1 * (1.6 if not bent else 3.4), h + (1.1 if not bent else .55)))]
            tube(f'{prefix}_Prong_{k}', c, pts, .035, M['bronze'] if k % 2 else M['iron'])
        crystal(prefix + '_Emitter', c, Vector((0, 0, h - .1)), (0, 0, 1), .75, .1, M['core_dim'], 6, rng)
    elif break_at:   # jagged snap: shards of stone and a torn rib end
        for k in range(4):
            block(f'{prefix}_Snap_{k}', c, (r1 * 1.1, r1 * .8, .16), M['astral'], (rng.uniform(-.06, .06), rng.uniform(-.06, .06), top + .02), (rng.uniform(-.5, .5), rng.uniform(-.5, .5), rng.uniform(0, 3)), rough=.04, seed=seed + k)


def cable(name, c, M, a, b, sag=.3, r=.025):
    a, b = Vector(a), Vector(b); m = (a + b) / 2 - Vector((0, 0, sag))
    tube(name, c, [a, a.lerp(m, .5) - Vector((0, 0, sag * .3)), m, m.lerp(b, .5) - Vector((0, 0, sag * .3)), b], r, M['cable'])


def ash_drift(name, c, M, loc, size, seed):
    o = rock(name, c, M['ash'], loc, (size[0], size[1], size[2] * .6), seed, .22, 3, .5); return o


def engraved_disc(prefix, c, M, r, z, loc=(0, 0), mat='astral', rings=3, glyphs=12, broken=None):
    x0, y0 = loc
    if broken:
        o = lathe(prefix, c, [(0, 0), (r, 0), (r, .12), (0, .12)], M[mat], seg=24, arc=TAU - broken, a0=.6, smooth=False)
    else:
        o = lathe(prefix, c, [(0, 0), (r, 0), (r, .12), (0, .12)], M[mat], seg=24, smooth=False)
    o.location = (x0, y0, z)
    for k in range(rings):
        rr = r * (.85 - k * .22)
        torus(f'{prefix}_Ring_{k}', c, rr, .014, M['gold'], a0=.6, arc=(TAU - broken) if broken else TAU, loc=(x0, y0, z + .125), seg=48, rseg=4, flat=.4)
    for k in range(glyphs):
        a = TAU * k / glyphs + .2
        if broken and (a - .6) % TAU > TAU - broken: continue
        star(f'{prefix}_Glyph_{k}', c, .05, .016, M['gold'], 4, .008, (x0 + math.cos(a) * r * .74, y0 + math.sin(a) * r * .74, z + .13))


# ============================================================================ Zone A: Canyon Entrance
def zone_a(M):
    # ---- the damaged entrance gate (route start; 12.8 m frame like every spawn, mouth faces +X, front edge ~ x +1.2)
    c = marked('C01_ENV_CANYON_GATE_001', 'structure1024', 'Stage 1-3: damaged canyon entrance gate; the road leaves it heading east', shadow=False)
    rng = random.Random(1301)
    # canyon walls the gate is built into (west and to both sides), columnar basalt fronts
    for k, (x, y, sx, sy, sz) in enumerate(((-3.0, 0, 2.2, 3.4, 2.1), (-.9, 2.9, 1.7, 1.3, 1.9), (-1.2, -2.9, 1.6, 1.2, 1.3), (-4.1, 2.6, 1.5, 1.3, 2.4), (-4.0, -2.4, 1.4, 1.2, 1.6))):
        rock(f'Wall_{k}', c, M['basalt'] if k % 2 == 0 else M['strata'], (x, y, 0), (sx, sy, sz), 1301 + k * 5, .36, 4, .05)
    for k in range(14):   # columns along the inner faces of the cut
        side = 1 if k < 7 else -1; i = k % 7
        prism(f'Column_{k}', c, M['basalt'], -1.7 + i * .32, side * (2.0 + rng.uniform(0, .35)), .22, rng.uniform(1.1, 2.0) * (1 if side > 0 else .7), seed=1310 + k)
    o = lathe('Throat', c, [(0, 0), (1.0, 0), (1.0, .75), (.9, .82), (0, .86)], M['cavedark'], seg=24); o.location = (-1.0, 0, 0); o.scale = (1.15, 1.0, 1)
    # gate towers: astral stone piers in bronze frames, ancient engravings, a dim amber signal light each
    for s in (-1, 1):
        y = s * 1.55
        block(f'Pier_{s}', c, (1.05, .9, 2.9), M['astral'], (.55, y, 1.45), rough=.03, seed=7 + s)
        block(f'PierCap_{s}', c, (1.25, 1.05, .32), M['astral_dark'], (.55, y, 2.95 if s > 0 else 2.0), (0, .08 * s, 0), rough=.05, seed=9 + s)
        for k in range(3):
            block(f'Frame_{s}_{k}', c, (.95, .08, .1), M['bronze'], (.55, y - s * .38, .5 + k * .7), rough=0)
        tube(f'Strut_{s}', c, [Vector((.15, y - s * .4, .1)), Vector((.15, y - s * .4, 2.0 if s > 0 else 1.3))], .05, M['iron'])
        tube(f'StrutB_{s}', c, [Vector((.95, y - s * .4, .1)), Vector((.95, y - s * .4, 2.0 if s > 0 else 1.3))], .05, M['iron'])
        star(f'Seal_{s}', c, .2, .07, M['gold'], 4, .02, (.98, y, 1.4), (0, math.pi / 2, 0))
        sphere(f'Signal_{s}', c, .07, M['amberlight'], (.98, y - s * .25, 1.9 if s > 0 else 1.2), 10, 6)
    # the fallen lintel: two broken beam halves on the ground beside the road, a torn bronze frame
    block('LintelA', c, (2.0, .6, .5), M['astral'], (1.6, 2.6, .25), (0, 0, .35), rough=.05, seed=31)
    block('LintelB', c, (1.3, .55, .45), M['astral_dark'], (1.9, -2.55, .22), (.1, 0, -.5), rough=.06, seed=32)
    star('LintelSeal', c, .28, .09, M['gold'], 4, .02, (1.55, 2.3, .52), (.25, 0, .35))
    tube('TornFrame', c, [Vector((.6, 1.4, 2.0)), Vector((1.1, 1.9, 1.3)), Vector((1.4, 2.3, .55))], .045, M['bronze'])
    # broken metallic pylons at the mouth and small magma fissures under the walls
    for k, (x, y, h, tilt) in enumerate(((2.4, 1.6, 1.5, .25), (2.6, -1.75, 1.0, -.45))):
        o = lathe(f'Pylon_{k}', c, [(0, 0), (.14, 0), (.09, h), (0, h)], M['iron'], seg=6, smooth=False); o.location = (x, y, 0); o.rotation_euler = (tilt, 0, 0)
        torus(f'PylonBand_{k}', c, .12, .025, M['bronze'], loc=(x, y + math.sin(tilt) * .4, .6), rot=(tilt, 0, 0), seg=6, rseg=4)
    for k, (x, y, sx) in enumerate(((-.6, 2.0, .9), (-1.4, -1.95, .7), (2.1, -.9, .35))):
        o = lathe(f'Fissure_{k}', c, [(0, 0), (1.0, 0), (1.0, .02), (0, .03)], M['magma'], seg=10); o.location = (x, y, .01); o.scale = (sx, .09, 1); o.rotation_euler = (0, 0, rng.uniform(-.6, .6))
        o.visible_diffuse = False
    cluster('Obsidian', c, (-2.7, 1.9, 1.9), M['obsidian'], rng, 5, 1.0, .4)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 16, 2.4, 4.0, (.06, .18), avoid=((3.0, 0, 1.4),))

    # ---- enormous basalt cliff formation
    c = marked('C01_ENV_CANYON_CLIFF_001', 'structure512', 'Stage 1-3: enormous basalt cliff formation, columnar basalt over layered strata, ash on the ledges')
    rng = random.Random(1311)
    for k, (x, y, sx, sy, sz) in enumerate(((-.5, .5, 1.6, 1.1, 1.1), (.9, .7, 1.0, .9, .8), (-1.6, -.2, .9, .8, .6))):
        rock(f'Mass_{k}', c, M['strata'], (x, y, 0), (sx, sy, sz), 1311 + k * 3, .34, 4, .08)
    cols = [(-.9, .3), (-.5, .45), (-.1, .35), (.3, .5), (-.7, -.15), (-.3, -.05), (.1, .05), (.5, .15), (-1.2, .65), (.8, .35), (-.15, .8), (.35, .9)]
    for k, (x, y) in enumerate(cols):
        h = 1.2 + 1.0 * math.exp(-((x + .2) ** 2 + (y - .4) ** 2) / .5) + rng.uniform(-.15, .2)
        prism(f'Col_{k}', c, M['basalt'], x, y, .2, h + 1.0, seed=1320 + k)
    for k in range(6):
        ash_drift(f'Ash_{k}', c, M, (rng.uniform(-1.3, 1.1), rng.uniform(-1.1, -.6), 0), (rng.uniform(.3, .55), rng.uniform(.18, .3), .1), 1330 + k)
    scatter_rubble('Scree', c, M['basalt_ash'], rng, 14, 1.4, 2.1, (.06, .16))

    # ---- obsidian spires
    c = marked('C01_ENV_CANYON_OBSIDIAN_001', 'structure512', 'Stage 1-3: jagged obsidian spires with amber hearts')
    rng = random.Random(1341)
    rock('Base', c, M['basalt'], (0, 0, 0), (1.1, .85, .35), 1341, .3, 3, .2)
    for k, (x, y, L, lean) in enumerate(((0, 0, 2.4, (0, .1)), (.5, .25, 1.6, (.35, .2)), (-.45, .2, 1.8, (-.35, .15)), (.25, -.35, 1.1, (.2, -.3)), (-.3, -.4, .9, (-.25, -.35)), (.8, -.1, .8, (.6, 0)))):
        crystal(f'Spire_{k}', c, Vector((x, y, .15)), (lean[0], lean[1], 1), L, .2 if k == 0 else .14, M['obsidian'] if k % 2 == 0 else M['obsidian_vein'], 5, rng)
    for k in range(3):
        sphere(f'Heart_{k}', c, .07, M['amberlight'], (rng.uniform(-.3, .3), rng.uniform(-.5, -.3), .25), 10, 6)
    scatter_rubble('Glass', c, M['obsidian'], rng, 10, 1.1, 1.8, (.04, .1))

    # ---- fallen metallic pylon
    c = marked('C01_ENV_CANYON_PYLON_001', 'structure512', 'Stage 1-3: fallen metallic pylon with bent ribs and a snapped cable')
    rng = random.Random(1351)
    rock('Socket', c, M['basalt_ash'], (-1.7, .35, 0), (.5, .45, .3), 1351, .25)
    o = lathe('Stub', c, [(0, 0), (.24, 0), (.2, .5), (0, .5)], M['iron'], seg=6, smooth=False); o.location = (-1.7, .35, .1)
    body = [Vector((-1.45, .25, .3)), Vector((-.3, -.05, .3)), Vector((.9, -.35, .22)), Vector((1.8, -.6, .18))]
    taper_tube('Mast', c, body, [.2, .17, .13, .09], M['iron'], 6, 3)
    for k in range(4):
        t = .15 + k * .22; p = body[0].lerp(body[-1], t)
        torus(f'Band_{k}', c, .21 - k * .025, .035, M['bronze'], loc=(p.x, p.y, p.z), rot=(0, math.pi / 2, -.24), seg=8, rseg=5)
    for k in range(3):   # bent ribs
        p = body[0].lerp(body[-1], .3 + k * .2)
        tube(f'Rib_{k}', c, [p + Vector((0, 0, .15)), p + Vector((.15, .35, .6 - k * .12)), p + Vector((.3, .5, .4 - k * .1))], .03, M['bronze'])
    cable('Cable', c, M, (-1.7, .5, .55), (.2, 1.3, .02), .25)
    tube('CableEnd', c, [Vector((.2, 1.3, .02)), Vector((.6, 1.5, .02)), Vector((.75, 1.3, .03))], .025, M['cable'])
    crystal('Prong', c, Vector((1.9, -.62, .2)), (1, -.2, .5), .5, .06, M['iron'], 4, rng)
    scatter_rubble('Debris', c, M['iron_burnt'], rng, 8, .5, 1.8, (.04, .09))
    scatter_rubble('Stones', c, M['basalt_ash'], rng, 6, 1.2, 2.0, (.05, .12))

    # ---- glowing magma fissure (ground level)
    c = marked('C01_ENV_CANYON_FISSURE_001', 'structure512', 'Stage 1-3: glowing magma fissure in the ash floor (ground level)')
    rng = random.Random(1361)
    pts = [(-2.0, -.2), (-1.2, .1), (-.5, -.05), (.2, .2), (.9, 0), (1.7, .25)]
    for k, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
        L = math.hypot(x1 - x0, y1 - y0); w = .16 + .1 * math.sin(k * 1.7)
        o = block(f'Seam_{k}', c, (L * 1.05, w, .04), M['magma'], ((x0 + x1) / 2, (y0 + y1) / 2, .0), (0, 0, math.atan2(y1 - y0, x1 - x0)), bevel=.02)
        o.visible_diffuse = False
        for s in (-1, 1):
            for j in range(2):
                t = (j + .5) / 2; x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                rock(f'Crust_{k}_{s}_{j}', c, M['basalt'], (x - s * (y1 - y0) / L * w * .9, y + s * (x1 - x0) / L * w * .9, 0), (rng.uniform(.14, .24), rng.uniform(.1, .16), rng.uniform(.06, .1)), 1361 + k * 7 + j + s, .3)
    for k in range(5):
        ash_drift(f'Ash_{k}', c, M, (rng.uniform(-1.8, 1.6), rng.choice((-.7, .8)) + rng.uniform(-.2, .2), 0), (rng.uniform(.25, .45), .2, .05), 1370 + k)


# ============================================================================ Zone B: Abandoned Transmission Complex
def zone_b(M):
    c = marked('C01_ENV_CANYON_TOWER_001', 'structure512', 'Stage 1-3: ancient transmission spire, bronze ribs on an astral-stone core, bent emitter crown')
    ribbed_spire('Spire', c, M, 3.7, .32, .16, 3, 1401)
    rng = random.Random(1402)
    cable('CableA', c, M, (.3, -.2, 2.0), (1.6, -1.1, .02), .3)
    cable('CableB', c, M, (-.3, .1, 1.4), (-1.5, -.9, .02), .25)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 10, 1.0, 1.9, (.05, .13))

    c = marked('C01_ENV_CANYON_TOWER_002', 'structure512', 'Stage 1-3: transmission spire snapped at mid height, its upper half fallen across the ash')
    ribbed_spire('Spire', c, M, 3.4, .34, .18, 4, 1411, crown=False, break_at=1.7)
    rng = random.Random(1412)
    top = [Vector((.5, -.3, .3)), Vector((1.4, -.75, .25)), Vector((2.2, -1.15, .2))]
    taper_tube('Fallen', c, top, [.27, .23, .19], M['astral'], 10, 5)
    torus('FallenCrown', c, .3, .05, M['bronze'], loc=(2.35, -1.2, .3), rot=(0, math.pi / 2, -.45), seg=20, rseg=6)
    for k in range(3):
        tube(f'FallenRib_{k}', c, [top[0] + Vector((0, .2 - k * .2, .25)), top[1] + Vector((.1, .25 - k * .2, .28)), top[2] + Vector((.1, .2 - k * .2, .22))], .04, M['bronze'])
    crystal('Emitter', c, Vector((2.45, -1.25, .35)), (1, -.4, .2), .5, .08, M['core_dim'], 6, rng)
    scatter_rubble('Rubble', c, M['astral'], rng, 12, .7, 2.0, (.05, .14))

    c = marked('C01_ENV_CANYON_ANTENNA_001', 'structure512', 'Stage 1-3: broken antenna mast, leaning, prongs bent, cables hanging')
    rng = random.Random(1421)
    rock('Footing', c, M['basalt'], (0, 0, 0), (.6, .5, .3), 1421, .25)
    mast = [Vector((0, 0, .2)), Vector((.15, .1, 1.3)), Vector((.4, .2, 2.4)), Vector((.75, .25, 3.1))]
    taper_tube('Mast', c, mast, [.16, .12, .09, .06], M['iron'], 6, 2)
    for k, t in enumerate((.3, .55, .8)):
        p = mast[min(3, int(t * 3))].lerp(mast[min(3, int(t * 3) + 1)], (t * 3) % 1) if t < 1 else mast[-1]
        for s in (-1, 1):
            tube(f'Arm_{k}_{s}', c, [p, p + Vector((s * .5, -.1, .15 - k * .05)), p + Vector((s * (.7 + (k == 1 and s > 0) * .4), -.15, -.2 if (k == 1 and s > 0) else .3))], .025, M['bronze'])
    torus('Halo', c, .35, .03, M['bronze'], a0=.4, arc=TAU * .7, loc=(.78, .25, 3.15), rot=(.5, .4, 0), seg=24, rseg=5)
    cable('Hang', c, M, (.4, .2, 2.4), (-.5, -1.0, .02), .4)
    cable('Hang2', c, M, (.7, .25, 2.9), (1.4, -1.2, .02), .5)
    sphere('Lamp', c, .06, M['amberlight'], (.15, .0, 1.3), 10, 6)
    scatter_rubble('Parts', c, M['iron_burnt'], rng, 8, .6, 1.6, (.03, .08))

    # ---- circular communication dish on a yoke (turns in Event 2: the runtime adds the light)
    c = marked('C01_ENV_CANYON_DISH_001', 'structure512', 'Stage 1-3: ancient circular communication dish on a stone yoke, cracked rim')
    rng = random.Random(1431)
    lathe('Pedestal', c, [(0, 0), (.85, 0), (.85, .25), (.55, .35), (.45, 1.0), (0, 1.0)], M['astral_dark'], seg=8, smooth=False)
    for s in (-1, 1):
        block(f'Yoke_{s}', c, (.16, .2, .9), M['bronze'], (s * .62, 0, 1.35), (0, s * .12, 0), rough=0)
    torus('Turntable', c, .55, .06, M['iron'], loc=(0, 0, 1.0), seg=32, rseg=6)
    dish = lathe('Dish', c, [(0, 0), (.4, .03), (.9, .14), (1.35, .34), (1.4, .38), (1.32, .4), (.88, .2), (.38, .1), (0, .07)], M['iron'], seg=48, arc=TAU * .88, a0=1.2)
    dish.location = (0, -.05, 1.75); dish.rotation_euler = (.95, 0, .2)   # the concave face (gold rings, feed) turned toward the camera
    for k in range(3):
        o = torus(f'DishRing_{k}', c, .45 + k * .38, .016, M['gold'], loc=(0, 0, 0), seg=48, rseg=4, arc=TAU * .88, a0=1.2); o.parent = dish; o.location = (0, 0, .06 + k * .09 + k * k * .02)
    for k in range(6):
        a = TAU * k / 6
        o = tube(f'Strut_{k}', c, [Vector((math.cos(a) * 1.1, math.sin(a) * 1.1, .3)), Vector((math.cos(a) * .2, math.sin(a) * .2, .95))], .02, M['bronze']); o.parent = dish
    o = crystal('Feed', c, Vector((0, 0, .9)), (0, 0, 1), .32, .07, M['core_dim'], 6, rng); o.parent = dish
    o = lathe('FeedHorn', c, [(0, 0), (.12, 0), (.08, .25), (0, .25)], M['bronze'], seg=12); o.parent = dish; o.location = (0, 0, .7)
    block('RimShard', c, (.5, .2, .05), M['iron'], (1.0, -1.25, .05), (.2, .1, .6), rough=.02, seed=4)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 8, 1.0, 1.9, (.05, .12))

    # ---- damaged relay generator
    c = marked('C01_ENV_CANYON_GENERATOR_001', 'structure512', 'Stage 1-3: damaged relay generator, finned housing split open on dim coils')
    rng = random.Random(1441)
    block('Base', c, (2.2, 1.5, .3), M['astral_dark'], (0, 0, .15), rough=.03, seed=1)
    lathe('Housing', c, [(0, 0), (.75, 0), (.8, .2), (.8, 1.1), (.65, 1.3), (0, 1.32)], M['iron'], seg=32, arc=TAU * .72, a0=-.4).location = (0, 0, .3)
    for k in range(5):   # the exposed coil stack inside the split
        torus(f'Coil_{k}', c, .5, .07, M['bronze'], loc=(0, 0, .45 + k * .2), seg=24, rseg=6)
    lathe('Armature', c, [(0, 0), (.22, 0), (.22, 1.2), (0, 1.2)], M['core_dim'], seg=12).location = (0, 0, .35)
    for k in range(12):   # cooling fins
        a = TAU * k / 12
        if (a - (-.4)) % TAU > TAU * .72: continue
        block(f'Fin_{k}', c, (.36, .05, 1.0), M['iron_burnt'], (math.cos(a) * .95, math.sin(a) * .95, .82), (0, 0, a), bevel=.01)
    for s in (-1, 1):
        lathe(f'Capacitor_{s}', c, [(0, 0), (.2, 0), (.2, .7), (.12, .8), (0, .8)], M['astral'], seg=12).location = (s * 1.05, .45, .3)
        torus(f'CapRing_{s}', c, .21, .025, M['gold'], loc=(s * 1.05, .45, .7), seg=16, rseg=4)
    tube('ConduitOut', c, [Vector((.6, -.5, .5)), Vector((1.1, -.9, .32)), Vector((1.7, -1.1, .05))], .07, M['conduit_dim'])
    block('Panel', c, (.6, .06, .5), M['iron'], (-.4, -.95, .2), (1.2, 0, .3), bevel=.01)
    scatter_rubble('Parts', c, M['iron_burnt'], rng, 9, 1.3, 2.0, (.03, .09))

    # ---- half-buried machinery: a great geared ring and its housing sunk in ash
    c = marked('C01_ENV_CANYON_MACHINERY_001', 'structure512', 'Stage 1-3: half-buried ancient machinery, a geared ring and its housing sunk in ash')
    rng = random.Random(1451)
    ring = torus('GearRing', c, 1.3, .16, M['bronze'], loc=(-.2, .2, .15), rot=(math.pi / 2 - .35, 0, .3), seg=48, rseg=8)
    for k in range(20):
        a = TAU * k / 20
        o = block(f'Tooth_{k}', c, (.14, .32, .12), M['bronze'], (math.cos(a) * 1.46, 0, math.sin(a) * 1.46), (0, -a, 0), bevel=.01); o.parent = ring
    block('Housing', c, (1.2, .9, .8), M['iron'], (.9, -.3, .1), (.15, -.1, .4), rough=0)
    block('HousingLid', c, (1.25, .95, .08), M['iron_burnt'], (1.0, -.45, .55), (.4, -.1, .4), bevel=.01)
    for k in range(4):
        tube(f'Pipe_{k}', c, [Vector((.6, -.5 + k * .12, .4)), Vector((.1, -.9 + k * .1, .25)), Vector((-.6, -1.1 + k * .1, .02))], .05, M['iron'] if k % 2 else M['bronze'])
    for k in range(7):
        ash_drift(f'Ash_{k}', c, M, (rng.uniform(-1.6, 1.6), rng.uniform(-1.1, .9), 0), (rng.uniform(.45, .8), rng.uniform(.3, .5), rng.uniform(.12, .22)), 1451 + k)
    scatter_rubble('Parts', c, M['iron_burnt'], rng, 6, 1.5, 2.1, (.04, .1))

    # ---- ancient power core
    c = marked('C01_ENV_CANYON_CORE_001', 'structure512', 'Stage 1-3: ancient power core, a caged dark sphere on a stone socket')
    rng = random.Random(1461)
    lathe('Socket', c, [(0, 0), (1.0, 0), (1.0, .2), (.75, .3), (.6, .6), (.7, .7), (0, .7)], M['astral_dark'], seg=8, smooth=False)
    engraved_disc('SocketTop', c, M, .66, .7, rings=2, glyphs=8)
    sphere('Core', c, .42, M['core_dim'], (0, 0, 1.35), 32, 16)
    sphere('Heart', c, .14, M['core'], (0, 0, 1.35), 16, 8)
    for k in range(3):
        torus(f'Cage_{k}', c, .58, .035, M['bronze'], loc=(0, 0, 1.35), rot=(math.pi / 2, 0, TAU * k / 6), seg=40, rseg=6, arc=TAU * (.8 if k == 1 else 1), a0=.5)
    torus('Equator', c, .6, .04, M['gold'], loc=(0, 0, 1.35), seg=40, rseg=6)
    for k in range(4):
        a = TAU * k / 4 + .4
        tube(f'Clamp_{k}', c, [Vector((math.cos(a) * .62, math.sin(a) * .62, .72)), Vector((math.cos(a) * .55, math.sin(a) * .55, 1.0))], .05, M['iron'])
    for k in range(3):
        a = TAU * k / 3 + .9
        tube(f'Feed_{k}', c, [Vector((math.cos(a) * .9, math.sin(a) * .9, .1)), Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, .05)), Vector((math.cos(a) * 1.9, math.sin(a) * 1.9, .03))], .055, M['conduit_dim'])
    scatter_rubble('Rubble', c, M['astral'], rng, 8, 1.2, 2.0, (.05, .12))

    # ---- signal receiver
    c = marked('C01_ENV_CANYON_RECEIVER_001', 'structure512', 'Stage 1-3: signal receiver, tripod with a receiver ring and gold prongs')
    rng = random.Random(1471)
    block('Pad', c, (1.2, 1.2, .15), M['astral'], (0, 0, .07), (0, 0, .4), rough=.03, seed=3)
    for k in range(3):
        a = TAU * k / 3 + .3
        tube(f'Leg_{k}', c, [Vector((math.cos(a) * .7, math.sin(a) * .7, .15)), Vector((math.cos(a) * .25, math.sin(a) * .25, 1.2)), Vector((0, 0, 1.6))], .04, M['iron'])
    tube('Rod', c, [Vector((0, 0, 1.2)), Vector((0, 0, 2.7))], .035, M['bronze'])
    torus('Ring', c, .45, .04, M['bronze'], loc=(0, 0, 2.2), rot=(1.05, 0, .2), seg=32, rseg=6)
    torus('RingInner', c, .3, .02, M['gold'], loc=(0, 0, 2.2), rot=(1.05, 0, .2), seg=32, rseg=4)
    for k in range(4):
        a = TAU * k / 4
        tube(f'Prong_{k}', c, [Vector((0, 0, 2.55)), Vector((math.cos(a) * .18, math.sin(a) * .18, 2.75)), Vector((math.cos(a) * .12, math.sin(a) * .12, 2.95))], .018, M['gold'])
    sphere('Tip', c, .05, M['amberlight'], (0, 0, 2.75), 10, 6)
    cable('Lead', c, M, (0, 0, 1.3), (1.2, -.8, .02), .2)
    scatter_rubble('Stones', c, M['basalt_ash'], rng, 7, .9, 1.6, (.04, .1))

    # ---- dark celestial crystals
    c = marked('C01_ENV_CANYON_CRYSTALS_001', 'structure512', 'Stage 1-3: dark celestial crystal formation growing from basalt')
    rng = random.Random(1481)
    rock('Bed', c, M['basalt'], (0, 0, 0), (1.0, .8, .32), 1481, .3)
    cluster('Main', c, (0, .1, .2), M['darkcrystal'], rng, 7, 1.5, .45)
    cluster('Side', c, (.75, -.3, .1), M['darkcrystal'], rng, 4, .7, .5)
    cluster('Obs', c, (-.7, -.2, .1), M['obsidian'], rng, 3, .6, .5)
    scatter_rubble('Shards', c, M['darkcrystal'], rng, 6, .9, 1.5, (.03, .07))

    # ---- geothermal vent
    c = marked('C01_ENV_CANYON_VENT_001', 'structure512', 'Stage 1-3: geothermal vent, crusted cone with an amber throat')
    rng = random.Random(1491)
    lathe('Cone', c, [(0, 0), (1.1, 0), (.8, .3), (.45, .7), (.32, .78), (.26, .6), (0, .55)], M['basalt'], seg=20)
    lathe('Crust', c, [(.3, .74), (.5, .74), (.5, .78), (.3, .8)], M['sulfur'], seg=20)
    sphere('Throat', c, .25, M['magma'], (0, 0, .58), 16, 8, .3).visible_diffuse = False
    for k in range(4):
        a = TAU * k / 4 + .6
        o = lathe(f'Mini_{k}', c, [(0, 0), (.3, 0), (.15, .22), (.1, .2), (0, .18)], M['basalt'], seg=10); o.location = (math.cos(a) * 1.15, math.sin(a) * 1.0, 0)
    for k in range(6):
        ash_drift(f'Sulfur_{k}', c, dict(M, ash=M['sulfur']), (rng.uniform(-1.3, 1.3), rng.uniform(-1.1, 1.0), 0), (rng.uniform(.2, .4), .18, .04), 1491 + k)
    scatter_rubble('Stones', c, M['basalt_ash'], rng, 8, 1.2, 1.9, (.04, .1))

    # ---- fractured volcanic boulders split by a magma seam
    c = marked('C01_ENV_CANYON_BOULDERS_001', 'structure512', 'Stage 1-3: fractured volcanic boulders split by a cooling magma seam')
    rng = random.Random(1501)
    rock('HalfA', c, M['basalt'], (-.42, .1, 0), (.8, .9, .75), 1501, .38, 4, .1, .3)
    rock('HalfB', c, M['basalt'], (.5, .05, 0), (.65, .8, .6), 1502, .38, 4, .1, -.2)
    block('Seam', c, (.18, 1.4, .5), M['magma'], (.05, .05, .2), (0, 0, .1), bevel=.04).visible_diffuse = False
    rock('Third', c, M['basalt_ash'], (.9, -.85, 0), (.4, .35, .3), 1503, .3)
    rock('Fourth', c, M['strata'], (-1.1, -.7, 0), (.35, .3, .25), 1504, .3)
    scatter_rubble('Chips', c, M['basalt'], rng, 10, 1.0, 1.7, (.04, .1))

    # ---- collapsed canyon shelf
    c = marked('C01_ENV_CANYON_SHELF_001', 'structure512', 'Stage 1-3: collapsed canyon shelf, tilted strata slabs over scree')
    rng = random.Random(1511)
    rock('Scree', c, M['basalt_ash'], (0, .2, 0), (1.6, 1.0, .35), 1511, .25, 4, .3)
    for k, (x, y, z, sx, sy, rx, ry, rz) in enumerate(((-.5, .4, .55, 1.6, 1.0, .35, .2, .3), (.7, .1, .45, 1.2, .8, -.25, .35, -.2), (.1, -.5, .25, 1.0, .7, .2, -.3, .6), (-1.2, -.3, .2, .8, .6, .1, .4, 1.1))):
        slab(f'Slab_{k}', c, M['strata'], (x, y, z), (sx, sy, .28), (rx, ry, rz), seed=1515 + k, rough=.06)
    for k in range(5):
        ash_drift(f'Ash_{k}', c, M, (rng.uniform(-1.4, 1.4), rng.uniform(-1.2, -.6), 0), (rng.uniform(.3, .5), .2, .07), 1520 + k)
    scatter_rubble('Blocks', c, M['strata'], rng, 12, 1.3, 2.2, (.06, .16))

    # ---- layered canyon wall segment
    c = marked('C01_ENV_CANYON_CLIFF_002', 'structure512', 'Stage 1-3: layered canyon wall segment, banded strata stepping back, a collapsed shelf at its foot')
    rng = random.Random(1531)
    for i in range(5):   # stepped strata, each layer set back and darker
        w = 2.6 - i * .32; z = i * .42
        for k in range(4):
            x = -w / 2 + (k + .5) * w / 4
            slab(f'Layer_{i}_{k}', c, M['strata'] if i % 2 == 0 else M['basalt'], (x + rng.uniform(-.08, .08), .3 + i * .17, z + .21), (w / 4 * 1.08, 1.1 - i * .12, .44), (rng.uniform(-.03, .03), rng.uniform(-.03, .03), rng.uniform(-.05, .05)), seed=1531 + i * 4 + k, rough=.05)
    for k in range(6):
        prism(f'Col_{k}', c, M['basalt'], -1.0 + k * .4, -.35, .16, rng.uniform(.6, 1.1), seed=1550 + k)
    for k in range(5):
        ash_drift(f'Ash_{k}', c, M, (rng.uniform(-1.0, 1.0), .3 + rng.uniform(0, .5), 2.1), (rng.uniform(.25, .4), .2, .06), 1560 + k)
    scatter_rubble('Scree', c, M['basalt_ash'], rng, 12, 1.3, 2.0, (.05, .14))


# ============================================================================ ground-level pieces (decorative, Decor* kinds)
def ground_pieces(M):
    c = marked('C01_ENV_CANYON_WALKWAY_001', 'structure512', 'Stage 1-3: broken metallic walkway on low stone supports (ground level)')
    rng = random.Random(1601)
    for k in range(5):
        x = -2.0 + k * .95; drop = k == 3
        block(f'Plate_{k}', c, (.88, .85, .07), M['iron'], (x, 0, .32 if not drop else .1), (0, (.3 if drop else 0), rng.uniform(-.03, .03)), bevel=.01)
        for s in (-1, 1):
            block(f'Rail_{k}_{s}', c, (.9, .04, .04), M['bronze'], (x, s * .42, .38 if not drop else .12), (0, (.3 if drop else 0), 0), bevel=.005)
        if k != 3:
            block(f'Support_{k}', c, (.3, .6, .3), M['astral_dark'], (x - .44, 0, .15), rough=.03, seed=k)
    for k in range(5):
        star(f'Tread_{k}', c, .1, .03, M['gold'], 4, .006, (-2.0 + k * .95, 0, .36 if k != 3 else .14))
    scatter_rubble('Bits', c, M['iron_burnt'], rng, 6, 1.0, 2.2, (.03, .07))

    c = marked('C01_ENV_CANYON_CONDUIT_001', 'structure512', 'Stage 1-3: ancient energy conduit segments in a stone channel (ground level)')
    rng = random.Random(1611)
    for k in range(4):
        x = -1.9 + k * 1.15
        block(f'Channel_{k}', c, (1.1, .5, .14), M['astral_dark'], (x, rng.uniform(-.04, .04), .07), (0, 0, rng.uniform(-.05, .05)), rough=.03, seed=k)
        tube(f'Pipe_{k}', c, [Vector((x - .5, 0, .2)), Vector((x + .5, 0, .2 + (.12 if k == 2 else 0)))], .09, M['conduit_dim'] if k != 1 else M['conduit'])
        torus(f'Coupler_{k}', c, .11, .035, M['bronze'], loc=(x - .52, 0, .2), rot=(0, math.pi / 2, 0), seg=16, rseg=5)
    tube('Branch', c, [Vector((.4, .1, .2)), Vector((.8, .7, .1)), Vector((.9, 1.3, .05))], .06, M['conduit_dim'])
    scatter_rubble('Stones', c, M['basalt_ash'], rng, 8, .8, 2.0, (.04, .09))

    c = marked('C01_ENV_CANYON_PLATFORM_001', 'structure512', 'Stage 1-3: ruined control platform floor with engraved rings (ground level)')
    rng = random.Random(1621)
    engraved_disc('Floor', c, M, 1.7, 0, mat='astral', rings=3, glyphs=16, broken=.75)
    for k in range(7):   # the broken edge: tilted, sunk fragments filling the gap irregularly
        a = .6 - .7 + rng.uniform(0, .7); d = rng.uniform(.5, 1.6)
        slab(f'Broken_{k}', c, M['astral'], (math.cos(a) * d, math.sin(a) * d, .03), (rng.uniform(.25, .55), rng.uniform(.2, .45), .1), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, 3)), seed=k + 4, rough=.04)
    scatter_rubble('EdgeRubble', c, M['basalt_ash'], rng, 8, 1.4, 2.0, (.05, .12))
    for k in range(3):   # the fallen railing
        a = 3.6 + k * .4
        tube(f'Rail_{k}', c, [Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, .14)), Vector((math.cos(a + .35) * 1.65, math.sin(a + .35) * 1.65, .2))], .03, M['bronze'])
    sphere('Inset', c, .12, M['core_dim'], (0, 0, .15), 16, 8, .4)

    c = marked('C01_ENV_CANYON_ROCKS_001', 'structure512', 'Stage 1-3: small basalt rocks (ground level)')
    rng = random.Random(1631)
    for k in range(9):
        a = rng.uniform(0, TAU); d = rng.uniform(.2, 1.7)
        rock(f'Rock_{k}', c, M['basalt'] if k % 3 else M['basalt_ash'], (math.cos(a) * d, math.sin(a) * d * .85, 0), (rng.uniform(.15, .32), rng.uniform(.12, .26), rng.uniform(.1, .2)), 1631 + k, .42)

    c = marked('C01_ENV_CANYON_ASH_001', 'structure512', 'Stage 1-3: ash deposits and drifts over half-buried stone and scattered crystals (ground level)')
    rng = random.Random(1641)
    for k in range(8):
        ash_drift(f'Drift_{k}', c, M, (rng.uniform(-1.6, 1.6), rng.uniform(-1.2, 1.2), 0), (rng.uniform(.4, .8), rng.uniform(.25, .45), rng.uniform(.06, .12)), 1641 + k)
    slab('Buried', c, M['astral_dark'], (.3, .1, .02), (.9, .5, .12), (.1, .05, .5), seed=9)
    star('BuriedGlyph', c, .15, .05, M['gold'], 4, .01, (.3, .1, .09), (.1, .05, .5))
    for k in range(5):
        crystal(f'Scatter_{k}', c, Vector((rng.uniform(-1.4, 1.4), rng.uniform(-1.0, 1.0), 0)), (rng.uniform(-.5, .5), rng.uniform(-.5, .5), 1), rng.uniform(.15, .3), .04, M['darkcrystal'], 5, rng)

    c = marked('C01_ENV_CANYON_DEBRIS_001', 'structure512', 'Stage 1-3: metallic fragments, broken antenna components and damaged cable segments (ground level)')
    rng = random.Random(1651)
    for k in range(9):
        a = rng.uniform(0, TAU); d = rng.uniform(.2, 1.6)
        block(f'Frag_{k}', c, (rng.uniform(.15, .45), rng.uniform(.08, .2), .03), M['iron'] if k % 2 else M['iron_burnt'], (math.cos(a) * d, math.sin(a) * d * .85, .03), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, TAU)), bevel=.005)
    for k in range(3):
        x, y = rng.uniform(-1.2, 1.2), rng.uniform(-.9, .9)
        tube(f'Prong_{k}', c, [Vector((x, y, .04)), Vector((x + .3, y + .1, .05)), Vector((x + .5, y + .3, .12))], .025, M['bronze'])
    torus('RingPiece', c, .35, .035, M['bronze'], a0=.3, arc=2.2, loc=(.6, -.5, .04), rot=(.1, 0, 0), seg=20, rseg=5)
    for k in range(3):
        x, y = rng.uniform(-1.5, 1.0), rng.uniform(-1.0, 1.0)
        tube(f'Cable_{k}', c, [Vector((x, y, .02)), Vector((x + .4, y + .3, .03)), Vector((x + .7, y - .1, .02)), Vector((x + 1.0, y + .15, .03))], .022, M['cable'])

    c = marked('C01_ENV_CANYON_PLATES_001', 'structure512', 'Stage 1-3: cracked stone plates and ancient engraved plates (ground level)')
    rng = random.Random(1661)
    for k in range(7):
        x, y = -1.5 + (k % 4) * 1.0 + rng.uniform(-.1, .1), -.5 + (k // 4) * 1.0 + rng.uniform(-.1, .1)
        slab(f'Plate_{k}', c, M['astral'] if k % 2 else M['astral_dark'], (x, y, .04), (.85, .85, .08), (rng.uniform(-.04, .04), rng.uniform(-.04, .04), rng.uniform(-.1, .1)), seed=k, rough=.025)
        if k in (1, 4, 6):
            torus(f'Engrave_{k}', c, .28, .012, M['gold'], loc=(x, y, .085), seg=32, rseg=4, flat=.4)
            star(f'Glyph_{k}', c, .16, .05, M['gold'], 4, .008, (x, y, .086))
    scatter_rubble('Chips', c, M['astral'], rng, 8, .4, 2.0, (.04, .09))

    c = marked('C01_ENV_CANYON_MARKERS_001', 'structure512', 'Stage 1-3: small glowing signal markers and small energy vents (ground level)')
    rng = random.Random(1671)
    for k, (x, y) in enumerate(((-1.4, .6), (-.4, -.7), (.7, .5), (1.5, -.5))):
        lathe(f'Post_{k}', c, [(0, 0), (.12, 0), (.09, .45), (.11, .5), (0, .52)], M['astral_dark'], seg=6, smooth=False).location = (x, y, 0)
        sphere(f'Light_{k}', c, .045, M['amberlight'] if k % 2 == 0 else M['core'], (x, y - .08, .4), 10, 6)
    for k, (x, y) in enumerate(((-.2, .3), (1.0, -1.1))):
        lathe(f'Vent_{k}', c, [(0, 0), (.25, 0), (.18, .1), (.1, .08), (0, .06)], M['iron'], seg=12).location = (x, y, 0)
        sphere(f'VentGlow_{k}', c, .07, M['core'], (x, y, .06), 10, 6, .4)
    scatter_rubble('Stones', c, M['basalt_ash'], rng, 6, .5, 1.8, (.03, .07))


# ============================================================================ Zone C: the Primary Relay Station (focal) and the console
def zone_c(M):
    c = marked('C01_ENV_CANYON_STATION_001', 'structure512', 'Stage 1-3: the Primary Relay Station, broken antenna ring, floating signal core, damaged control platform')
    rng = random.Random(1701)
    # foundation: a great octagonal platform of astral stone, its east side collapsed into the canyon floor
    lathe('Foundation', c, [(0, 0), (4.6, 0), (4.6, .35), (4.3, .45), (0, .45)], M['astral_dark'], seg=8, arc=TAU * .86, a0=.6, smooth=False)
    for k in range(5):
        a = -.15 + k * .16
        slab(f'Collapse_{k}', c, M['astral_dark'], (math.cos(a) * 4.2, math.sin(a) * 4.2, .2 - k * .03), (1.1, .9, .4), (.35 - k * .05, .25, a + 1.0), seed=1705 + k, rough=.06)
    engraved_disc('Dais', c, M, 3.0, .45, mat='astral', rings=4, glyphs=24, broken=1.1)
    for k in range(3):   # steps up the dais toward the camera (south)
        block(f'Step_{k}', c, (1.8 - k * .3, .45, .14), M['astral'], (0, -3.3 + k * .38, .07 + k * .14), rough=.02, seed=k)
    # the massive antenna ring: tilted back so it faces the sky and the camera; a segment is broken away
    R = 3.3; tilt = (math.radians(62), 0, 0); ring_z = 4.05
    ring = torus('AntennaRing', c, R, .3, M['iron'], a0=2.0, arc=TAU * .83, loc=(0, .6, ring_z), rot=tilt, seg=96, rseg=12)
    inner = torus('InnerRing', c, R - .52, .09, M['bronze'], a0=2.15, arc=TAU * .8, loc=(0, .6, ring_z), rot=tilt, seg=96, rseg=8)
    gild = torus('GoldBand', c, R + .32, .05, M['gold'], a0=2.0, arc=TAU * .83, loc=(0, .6, ring_z), rot=tilt, seg=96, rseg=6)
    for k in range(36):   # celestial engraving plates around the ring face
        a = 2.0 + TAU * .83 * (k + .5) / 36
        o = block(f'Plate_{k}', c, (.36, .1, .22), M['astral'], (math.cos(a) * (R - .05), math.sin(a) * (R - .05), .22), (0, 0, a + math.pi / 2), bevel=.01); o.parent = ring
        if k % 3 == 0:
            g = star(f'RingGlyph_{k}', c, .1, .03, M['gold'], 4, .008, (math.cos(a) * (R - .05), math.sin(a) * (R - .05), .34), (0, 0, a)); g.parent = ring
    for k in range(4):   # the broken-away segment lying on the dais
        a = 2.0 - .12 - k * .2
        slab(f'RingShard_{k}', c, M['iron'], (math.cos(a) * 2.2 + .6, -1.2 - k * .4, .62), (.9, .35, .3), (.3, .2, a), seed=1720 + k, rough=.04)
    # support pylons holding the ring (metal masts with bronze bands), one buckled
    for s in (-1, 1):
        x = s * 3.0
        taper_tube(f'Mast_{s}', c, [Vector((x, 1.2, .4)), Vector((x * 1.02, 1.0, 2.0)), Vector((x * .98, .85, 3.4 if s > 0 else 2.7))], [.36, .3, .24], M['iron'], 8, 3 + s)
        for i in range(3):
            torus(f'MastBand_{s}_{i}', c, .36 - i * .04, .05, M['bronze'], loc=(x, 1.15 - i * .12, .9 + i * .8), seg=12, rseg=5)
        lathe(f'MastFoot_{s}', c, [(0, 0), (.7, 0), (.6, .3), (.4, .5), (0, .5)], M['astral_dark'], seg=8, smooth=False).location = (x, 1.25, .45)
    tube('Buckle', c, [Vector((-2.9, .9, 2.7)), Vector((-2.4, .2, 3.0)), Vector((-1.9, -.2, 3.4))], .12, M['iron_burnt'])
    # the central communication device: a floating signal core held by three bronze arms inside the ring
    core_z = ring_z
    sphere('SignalCore', c, .55, M['core'], (0, .6, core_z), 32, 16)
    sphere('CoreShell', c, .72, M['core_dim'], (0, .6, core_z), 24, 12)
    for k in range(3):
        a = TAU * k / 3 + math.pi / 2
        pts = [Vector((math.cos(a) * (R - .6), .6 + math.sin(a) * (R - .6) * .47, core_z + math.sin(a) * (R - .6) * .88)),
               Vector((math.cos(a) * 1.4, .6 + math.sin(a) * .5, core_z + math.sin(a) * 1.0)), Vector((math.cos(a) * .82, .6 + math.sin(a) * .3, core_z + math.sin(a) * .62))]
        tube(f'CoreArm_{k}', c, pts, .08, M['bronze'])
    for k in range(2):
        torus(f'CoreHalo_{k}', c, .95 + k * .25, .03, M['gold'], loc=(0, .6, core_z), rot=(tilt[0] + (.4 if k else -.3), .3 * (k - .5), 0), seg=48, rseg=4)
    # ancient metallic structures: side machinery houses and the energy conduits that feed the ring
    for s in (-1, 1):
        block(f'House_{s}', c, (1.3, 1.6, 1.1), M['astral'], (s * 3.7, -1.2, 1.0), (0, 0, s * .2), rough=.03, seed=1740 + s)
        block(f'HouseRoof_{s}', c, (1.5, 1.8, .18), M['iron'], (s * 3.7, -1.2, 1.62 - (.25 if s < 0 else 0)), (0, s * (.25 if s < 0 else 0), s * .2), bevel=.02)
        star(f'HouseSeal_{s}', c, .25, .08, M['gold'], 4, .015, (s * 3.7, -2.02, 1.1), (math.pi / 2, 0, s * .2))
    for k in range(6):
        a = -math.pi / 2 + (k - 2.5) * .42
        tube(f'Conduit_{k}', c, [Vector((math.cos(a) * 1.1, math.sin(a) * 1.1 + .4, .5)), Vector((math.cos(a) * 2.6, math.sin(a) * 2.6, .5)), Vector((math.cos(a) * 4.0, math.sin(a) * 4.0, .48))], .1, M['conduit'] if k in (1, 4) else M['conduit_dim'])
    cluster('CrystalE', c, (4.2, 1.4, .45), M['darkcrystal'], rng, 5, 1.0, .4)
    cluster('CrystalW', c, (-4.3, 1.0, .45), M['darkcrystal'], rng, 4, .8, .45)
    scatter_rubble('Rubble', c, M['astral'], rng, 22, 4.4, 5.6, (.08, .22))

    # ---- the communication console (scanner interface). The runtime lights its screen and hologram.
    c = marked('C01_ENV_CANYON_CONSOLE_001', 'structure512', 'Stage 1-3: ancient communication console, the station scanner interface (lit by the runtime)')
    rng = random.Random(1751)
    lathe('Plinth', c, [(0, 0), (1.1, 0), (1.1, .16), (.95, .22), (0, .22)], M['astral_dark'], seg=8, smooth=False)
    block('Pedestal', c, (.9, .7, 1.0), M['astral'], (0, .1, .72), rough=.02, seed=2)
    block('Desk', c, (1.5, .85, .1), M['iron'], (0, -.12, 1.28), (.55, 0, 0), bevel=.015)
    block('Screen', c, (1.2, .6, .02), M['screen'], (0, -.14, 1.345), (.55, 0, 0), bevel=.005)
    torus('Bezel', c, .5, .02, M['gold'], loc=(0, -.14, 1.36), rot=(.55, 0, 0), seg=4, rseg=4, flat=.5)
    for k in range(6):
        sphere(f'Key_{k}', c, .03, M['amberlight'] if k in (1, 4) else M['iron'], (-.55 + k * .22, -.52, 1.05), 8, 6, .5)
    torus('EmitterRing', c, .32, .035, M['bronze'], loc=(0, .4, 1.95), rot=(.3, 0, 0), seg=32, rseg=6)
    crystal('Emitter', c, Vector((0, .4, 1.35)), (0, 0, 1), .55, .07, M['core_dim'], 6, rng)
    for s in (-1, 1):
        tube(f'Antenna_{s}', c, [Vector((s * .4, .35, 1.2)), Vector((s * .55, .45, 1.8)), Vector((s * .4, .5, 2.25))], .025, M['bronze'])
    cable('Feed', c, M, (.5, .4, .4), (1.6, 1.0, .02), .2)
    scatter_rubble('Chips', c, M['astral'], rng, 6, 1.1, 1.8, (.04, .09))


# Frame fit (see whispering_ruins_structures.py): shrink a finished asset about its ground origin so the model and its
# cast shadow stay inside the render frame; display size in the map is set per landmark.
FIT = {'C01_ENV_CANYON_STATION_001': .5, 'C01_ENV_CANYON_TOWER_001': .78, 'C01_ENV_CANYON_TOWER_002': .8, 'C01_ENV_CANYON_ANTENNA_001': .8,
       'C01_ENV_CANYON_CLIFF_001': .8, 'C01_ENV_CANYON_DISH_001': .9, 'C01_ENV_CANYON_RECEIVER_001': .9}


def fit_frames():
    for c in bpy.data.collections:
        aid = c.get('sb_asset_id')
        # emissive parts must not light the exporter's shadow-catcher ground out to the frame corners
        for o in c.objects:
            if any(m and m.name.startswith(('C01_AD_Conduit', 'C01_AD_SignalCore', 'C01_AD_Magma', 'C01_AD_AmberLight')) for m in getattr(o.data, 'materials', []) if m):
                o.visible_diffuse = False
        k = FIT.get(aid)
        if not k: continue
        for o in c.objects:
            if o.parent is None:
                o.location = o.location * k; o.scale = o.scale * k


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    M = canyon_materials()
    zone_a(M); zone_b(M); ground_pieces(M); zone_c(M)
    fit_frames()
    out = BLENDER_ROOT / 'Environment' / 'Chapter01' / 'C01_ENV_CANYON_001.blend'
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out)


main()
