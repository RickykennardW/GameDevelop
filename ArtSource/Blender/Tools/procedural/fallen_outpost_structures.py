"""Procedural source for Stage 1-3 THE FALLEN OUTPOST and Stage 1-4 LAST DEPARTURE (Emberfall Expanse): Ember Hollow,
the outpost settlement Warden and Astra return to after the great tremor, found burning, and its evacuation spaceport.

    blender -b --factory-startup --python fallen_outpost_structures.py

Builds ArtSource/Blender/Environment/Chapter01/C01_ENV_OUTPOST_001.blend holding these marked assets, rendered by the
BlenderPipeline exporter (60 degree orthographic camera, Emberfall lights, transparent film), and writes
tools/outpost-anchors.json: the runtime anchor points of every asset (fire, smoke, sparks, blinking lights, engines,
the boarding ramp, doors civilians run out of) as fractions of the rendered sprite (0..1, x right, y down).

A new family for the settlement itself: sooted ivory plaster over basalt plinths, burned indigo roofs and charred
timber, the iron and bronze of the outpost defences, ivory-and-indigo hulls with tarnished gold trim. Damage is
graded: some buildings are gone, some half standing, some burning with their roof still on. Every placed structure
is its own model (no repeats, nothing re-coloured from the Stage 1-2 ruins or the Stage 1-3 canyon).

    Stage 1-3, Ember Hollow (the settlement)
    C01_ENV_OUTPOST_GATE_001       breached perimeter gate (route start, the road leaves it heading +X)
    C01_ENV_OUTPOST_WALL_001       defensive wall run, blown open in the middle
    C01_ENV_OUTPOST_TOWER_001      watchtower snapped and leaning on its own rubble
    C01_ENV_OUTPOST_HOUSE_001      home reduced to a rubble heap around one standing corner
    C01_ENV_OUTPOST_HOUSE_002      home half standing, the roof burned through, beams still burning
    C01_ENV_OUTPOST_HOUSE_003      home burning with its roof still on, fire in every window
    C01_ENV_OUTPOST_HALL_001       community hall: front standing, the back collapsed
    C01_ENV_OUTPOST_ROVER_001      overturned ground rover
    C01_ENV_OUTPOST_HAULER_001     burned-out cargo hauler, its cab crushed
    C01_ENV_OUTPOST_GENERATOR_001  damaged power generator, coils exposed and sparking
    C01_ENV_OUTPOST_COMMS_001      the outpost's communication array, mast down, dish torn
    C01_ENV_OUTPOST_TANK_001       ruptured water / coolant tank on legs, smoking
    C01_ENV_OUTPOST_SHRINE_001     destroyed ancient shrine the settlement was built around
    C01_ENV_OUTPOST_TREE_001       burning tree, standing
    C01_ENV_OUTPOST_TREE_002       tree felled across rubble
    C01_ENV_OUTPOST_MARKET_001     collapsed market stalls, awnings torn
    ground-level pieces (decorative, never block building)
    C01_ENV_OUTPOST_CRATER_001     impact crater, molten floor
    C01_ENV_OUTPOST_CRATER_002     smaller crater with a ring of thrown rock
    C01_ENV_OUTPOST_DEBRIS_001     scattered building debris and roof tiles
    C01_ENV_OUTPOST_SUPPLIES_001   abandoned supplies: crates, cases, bedrolls
    C01_ENV_OUTPOST_WRECK_001      low burning wreckage
    C01_ENV_OUTPOST_WALKWAY_001    broken walkway over a glowing fissure
    C01_ENV_OUTPOST_CRACKS_001     cracked, heaved paving
    C01_ENV_OUTPOST_CABLES_001     downed power poles and cables
    C01_ENV_OUTPOST_PAD_001        scorched landing pad (under the ship)
    C01_ENV_OUTPOST_BEACON_001     evacuation beacons and emergency lights
    the evacuation vessel (shared by 1-3 and 1-4: it is the same ship)
    C01_ENV_OUTPOST_SHIP_001       damaged evacuation vessel; states idle (ramp up) and ramp (6 frames, the ramp lowering)

    Stage 1-4, Ember Hollow spaceport
    C01_ENV_OUTPOST_BUNKER_001     breached perimeter bunker (route start)
    C01_ENV_OUTPOST_HANGAR_001     damaged hangar, one door blown out
    C01_ENV_OUTPOST_CONTROL_001    launch control tower, windows shattered
    C01_ENV_OUTPOST_FUEL_001       fuel tank cluster, one tank split and leaking flame
    C01_ENV_OUTPOST_CRANE_001      toppled cargo crane
    C01_ENV_OUTPOST_CONTAINERS_001 stacked cargo containers, the top one crushed
    C01_ENV_OUTPOST_RADAR_001      tracking radar, dish cracked
    ground-level pieces
    C01_ENV_OUTPOST_FENCE_001      broken security barrier
    C01_ENV_OUTPOST_CRATER_003     crater with a burning fuel slick
    C01_ENV_OUTPOST_DEBRIS_002     cargo spill and hull plating
    C01_ENV_OUTPOST_GATHER_001     civilian waiting area: barriers, blankets, a lamp
    C01_ENV_OUTPOST_LIGHTS_001     runway lights in a line

Ground contact z = 0, footprint centred on the origin (pivot 0.5, 0.64). Nothing besides the .blend and the anchor
JSON is written.
"""
import json
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
_src = (HERE / 'ashen_divide_structures.py').read_text(encoding='utf-8')
A = {'__file__': str(HERE / 'ashen_divide_structures.py'), '__name__': 'ashen_divide_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'ashen_divide_structures.py'), 'exec'), A)   # helpers only
P = A['P']; _ns = A['_ns']
NB, block, lathe, torus, tube, star, crystal, cluster, scatter_rubble = (A[k] for k in ('NB', 'block', 'lathe', 'torus', 'tube', 'star', 'crystal', 'cluster', 'scatter_rubble'))
mat_stone, mat_metal, mat_magma, mat_crystal = A['mat_stone'], A['mat_metal'], A['mat_magma'], A['mat_crystal']
mat_ivory, mat_cloth = _ns['mat_ivory'], _ns['mat_cloth']
marked, rock, taper_tube, sphere, prism, slab, cable, mat_dusted = (A[k] for k in ('marked', 'rock', 'taper_tube', 'sphere', 'prism', 'slab', 'cable', 'mat_dusted'))
hip_roof, limb = P['hip_roof'], P['limb']
TAU, PI = math.tau, math.pi
BLENDER_ROOT = Path(__file__).resolve().parents[2]
PROJECT = BLENDER_ROOT.parents[1]
ORTHO = {'structure512': 6.4, 'structure1024': 12.8}
PROFILE = {}
ANCHORS = {}


def V(*a): return Vector(a)


def plate(name, coll, pts, depth, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=.03):
    """Flat outline pts (x, y) extruded by depth along Z and bevelled: wings, fins, hull plates."""
    import bmesh
    bm = bmesh.new(); vs = [bm.verts.new((x, y, -depth / 2)) for x, y in pts]; f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, depth))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _ns['obj'](name, coll, bm, mat, mods=(('BEVEL', {'width': bevel, 'segments': 2}),) if bevel else ())
    o.location = loc; o.rotation_euler = rot; return o


# ============================================================================ materials
def outpost_materials():
    M = A['canyon_materials']()
    M['plaster'] = mat_stone('C01_OP_Plaster', (.3, .27, .23), (.6, .55, .46), None, 0, scale=3.0, crevice=.018, rough=.72)
    M['plaster_soot'] = mat_dusted('C01_OP_PlasterSoot', (.06, .05, .045), (.38, .34, .29), dust=(.02, .018, .018), cover=.6, scale=2.2)
    M['roof'] = mat_stone('C01_OP_Roof', (.05, .03, .1), (.16, .1, .27), None, 0, scale=9.0, crevice=.04, rough=.55)
    M['roof_burnt'] = mat_stone('C01_OP_RoofBurnt', (.015, .01, .02), (.09, .055, .12), (1.0, .35, .06), 1.4, scale=6.0, crevice=.03, rough=.85)
    M['timber'] = mat_stone('C01_OP_Timber', (.06, .035, .02), (.16, .1, .06), None, 0, scale=6.0, crevice=.02, rough=.8)
    M['charred'] = mat_stone('C01_OP_Charred', (.02, .015, .012), (.09, .07, .06), (1.0, .36, .06), 2.6, scale=5.0, crevice=.03, rough=.9)
    M['fire'] = NB('C01_OP_FireGlow').bsdf((1.0, .5, .12), .4, 0.0, None, (1.0, .42, .08), 9.0)
    M['ember'] = NB('C01_OP_Ember').bsdf((.6, .18, .03), .6, 0.0, None, (1.0, .3, .05), 3.0)
    M['window_dark'] = NB('C01_OP_WindowDark').bsdf((.01, .01, .015), .3, 0.0, None)
    M['steel'] = mat_metal('C01_OP_Steel', (.32, .31, .33), .38, 1.0, .4, ((.11, .06, .03), .35))
    M['steel_burnt'] = mat_metal('C01_OP_SteelBurnt', (.06, .055, .055), .6, 1.0, .5, ((.09, .045, .025), .5))
    M['hull'] = mat_metal('C01_OP_Hull', (.5, .47, .42), .5, .35, .45, ((.05, .04, .04), .45))
    M['hull_dark'] = mat_metal('C01_OP_HullDark', (.08, .075, .11), .42, .8, .3)
    M['hull_panel'] = mat_metal('C01_OP_HullPanel', (.045, .03, .1), .45, .5, .3)
    M['scorch'] = mat_stone('C01_OP_Scorch', (.01, .008, .008), (.05, .04, .035), (1.0, .3, .05), .8, scale=7.0, crevice=.02, rough=.9)
    M['cockpit'] = NB('C01_OP_Cockpit').bsdf((.02, .05, .08), .05, 0.0, None, (.35, .75, 1.0), .9, coat=1.0)
    M['engine'] = NB('C01_OP_EngineCore').bsdf((.5, .2, .9), .3, 0.0, None, (.62, .32, 1.0), 4.0)
    M['thruster'] = NB('C01_OP_Thruster').bsdf((1.0, .55, .2), .3, 0.0, None, (1.0, .5, .15), 3.0)
    M['warn'] = NB('C01_OP_Warning').bsdf((1.0, .1, .06), .3, 0.0, None, (1.0, .08, .04), 6.0)
    M['lamp'] = NB('C01_OP_Lamp').bsdf((1.0, .8, .5), .2, 0.0, None, (1.0, .72, .35), 6.0)
    M['canvas'] = mat_cloth('C01_OP_Canvas', (.32, .27, .2))
    M['canvas_red'] = mat_cloth('C01_OP_CanvasRed', (.3, .06, .05))
    M['blanket'] = mat_cloth('C01_OP_Blanket', (.12, .1, .2))
    M['crate'] = mat_stone('C01_OP_Crate', (.11, .07, .04), (.24, .16, .09), None, 0, scale=5.0, crevice=.025, rough=.75)
    M['paving'] = mat_stone('C01_OP_Paving', (.07, .06, .06), (.2, .18, .17), (1.0, .34, .06), .9, scale=1.4, crevice=.03, rough=.8)
    M['container'] = mat_metal('C01_OP_Container', (.18, .06, .05), .55, .8, .5, ((.1, .05, .03), .5))
    M['container_b'] = mat_metal('C01_OP_ContainerB', (.07, .09, .16), .55, .8, .5, ((.1, .05, .03), .5))
    M['hazard'] = mat_cloth('C01_OP_Hazard', (.7, .45, .08))
    return M


# ============================================================================ helpers
def asset(aid, profile, desc, shadow=True):
    PROFILE[aid] = profile
    return marked(aid, profile, desc, shadow)


def fx(c, kind, loc, size=1.0):
    """Runtime anchor (an empty, never rendered): FX_<kind>_<n>; size scales the runtime effect."""
    e = bpy.data.objects.new(f'FX_{kind}_{len(c.objects)}', None); c.objects.link(e); e.location = loc; e['fx_kind'] = kind; e['fx_size'] = size; e.empty_display_size = .2
    return e


def walls(prefix, c, M, w, d, h, mat, z=0.0, gaps=(), broken=0.0, seed=0, thick=.22):
    """Four plaster walls on a footprint w x d; gaps = sides without a wall ('N','S','E','W'); broken = fraction of the
    top edge chewed away (jagged blocks of uneven height)."""
    rng = random.Random(seed)
    for side, (cx, cy, sx, sy) in {'S': (0, -d / 2, w, thick), 'N': (0, d / 2, w, thick), 'W': (-w / 2, 0, thick, d), 'E': (w / 2, 0, thick, d)}.items():
        if side in gaps: continue
        n = max(1, int((sx if sx > sy else sy) / .55))
        for k in range(n):
            t = (k + .5) / n - .5; hh = h * (1 - broken * rng.random()) if broken else h
            if broken and rng.random() < broken * .35: hh *= .35
            x, y = (cx + t * sx, cy) if sx > sy else (cx, cy + t * sy)
            block(f'{prefix}_{side}{k}', c, ((sx / n) * 1.02 if sx > sy else thick, thick if sx > sy else (sy / n) * 1.02, hh), mat, (x, y, z + hh / 2), rough=.015, seed=seed + k)


def windows(prefix, c, M, w, d, z, mat, sides='SEW', n=2, size=(.42, .5)):
    for side in sides:
        for k in range(n):
            t = (k + .5) / n - .5
            if side == 'S': block(f'{prefix}_WinS{k}', c, (size[0], .06, size[1]), mat, (t * w * .8, -d / 2 - .11, z), rough=0)
            if side == 'E': block(f'{prefix}_WinE{k}', c, (.06, size[0], size[1]), mat, (w / 2 + .11, t * d * .8, z), rough=0)
            if side == 'W': block(f'{prefix}_WinW{k}', c, (.06, size[0], size[1]), mat, (-w / 2 - .11, t * d * .8, z), rough=0)


def plinth(prefix, c, M, w, d, h=.3):
    block(prefix + '_Plinth', c, (w + .5, d + .5, h), M['basalt'], (0, 0, h / 2), rough=.02, seed=3)
    block(prefix + '_Band', c, (w + .55, d + .55, .05), M['gold'], (0, 0, h - .03), bevel=.01)


def beams(prefix, c, M, rng, n, span, z, mat, burning=False):
    for k in range(n):
        x = -span / 2 + span * (k + .5) / n
        a = V(x + rng.uniform(-.2, .2), -span * .4, z + rng.uniform(-.3, .1)); b = V(x + rng.uniform(-.4, .4), span * .4, z + rng.uniform(-.6, .2))
        if rng.random() < .35: b.z = rng.uniform(.2, .6)      # snapped beam fallen to the floor
        tube(f'{prefix}_Beam{k}', c, [a, (a + b) / 2 + V(0, 0, .05), b], .07, mat)
        if burning and k % 2 == 0: fx(c, 'fire', ((a + b) / 2) + V(0, 0, .1), .7)


def debris(prefix, c, M, rng, n, r0, r1, mats, size=(.06, .2)):
    for k in range(n):
        a = rng.uniform(0, TAU); r = rng.uniform(r0, r1); s = rng.uniform(*size)
        block(f'{prefix}_{k}', c, (s * rng.uniform(1, 2.6), s * rng.uniform(.8, 1.8), s * rng.uniform(.3, .9)), mats[k % len(mats)],
              (math.cos(a) * r, math.sin(a) * r * .85, s * .2), (rng.uniform(-.5, .5), rng.uniform(-.5, .5), rng.uniform(0, TAU)), rough=.05, seed=k)


def crate(prefix, c, M, loc, s=.5, rot=0.0, mat=None, open_lid=False):
    block(prefix, c, (s, s * .8, s * .7), mat or M['crate'], (loc[0], loc[1], loc[2] + s * .35), (0, 0, rot), rough=.01, seed=1)
    for k in (-1, 1): block(f'{prefix}_Strap{k}', c, (s * 1.02, .03, s * .72), M['iron'], (loc[0] + k * s * .3 * math.cos(rot), loc[1] + k * s * .3 * math.sin(rot), loc[2] + s * .35), (0, 0, rot + PI / 2), rough=0)
    if open_lid: block(prefix + '_Lid', c, (s, s * .8, .05), mat or M['crate'], (loc[0] - s * .2, loc[1] - s * .6, loc[2] + s * .3), (.9, 0, rot), rough=0)


def wheel(name, c, M, loc, r=.38, rot=(PI / 2, 0, 0)):
    torus(name, c, r * .8, r * .25, M['hull_dark'], loc=loc, rot=rot, seg=16, rseg=8)
    lathe(name + '_Hub', c, [(0, -.12), (r * .45, -.12), (r * .45, .12), (0, .12)], M['steel'], seg=10, smooth=False).location = loc


# ============================================================================ Stage 1-3: the settlement
def gate(M):
    c = asset('C01_ENV_OUTPOST_GATE_001', 'structure1024', 'Stage 1-3: breached perimeter gate of Ember Hollow; the road leaves it heading east', shadow=False)
    rng = random.Random(3101)
    for k, (x, y, sx, sy, sz) in enumerate(((-3.1, 0, 2.0, 3.4, 1.8), (-1.6, 3.2, 1.8, 1.1, 1.5), (-1.5, -3.1, 1.6, 1.0, 1.2))):
        rock(f'Bank_{k}', c, M['basalt_ash'], (x, y, 0), (sx, sy, sz), 3101 + k * 7, .34, 4, .05)
    # wall runs either side of the gate, iron-capped basalt, blown open
    for s in (-1, 1):
        for k in range(4):
            h = (1.6 if s > 0 else 1.1) * (1 - .18 * k) * rng.uniform(.75, 1.0)
            block(f'Wall_{s}_{k}', c, (.75, .6, h), M['basalt'], (.1, s * (2.0 + k * .7), h / 2), (0, 0, rng.uniform(-.06, .06)), rough=.04, seed=3110 + k + s)
            block(f'WallCap_{s}_{k}', c, (.8, .66, .08), M['iron'], (.1, s * (2.0 + k * .7), h + .02), (rng.uniform(-.15, .15), 0, 0), bevel=.01)
    # gate towers: one standing with a dead lamp, one collapsed onto the bank
    block('TowerN', c, (1.0, 1.0, 2.8), M['plaster_soot'], (.4, 1.45, 1.4), rough=.03, seed=3121)
    hip_roof('TowerNRoof', c, 1.3, 1.3, .55, M['roof_burnt'], 2.8).location = (.4, 1.45, 0)
    block('TowerNSlit', c, (.06, .3, .5), M['fire'], (.92, 1.45, 2.0), rough=0)
    fx(c, 'fire', (.95, 1.45, 2.1), .6); fx(c, 'smoke', (.4, 1.45, 3.4), 1.0)
    for k in range(6):
        slab(f'TowerS_{k}', c, M['plaster_soot'] if k % 2 else M['basalt'], (.3 + rng.uniform(-.6, .9), -1.6 - rng.uniform(0, 1.2), .2 + k * .06), (.9, .7, .45), (rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.uniform(0, 3)), seed=3130 + k)
    block('TowerSStump', c, (1.0, 1.0, .9), M['plaster_soot'], (.4, -1.45, .45), rough=.06, seed=3139)
    # the blast door blown out flat onto the road's edge, a scorch fan behind it
    block('Door', c, (2.3, .18, 1.6), M['steel_burnt'], (1.8, .1, .12), (PI / 2 - .08, 0, .15), bevel=.02)
    for k in range(5): block(f'DoorRib_{k}', c, (.08, .1, 1.5), M['iron'], (1.0 + k * .4, .1, .26), (PI / 2 - .08, 0, .15), rough=0)
    lathe('Scorch', c, [(0, 0), (2.2, 0), (2.2, .012), (0, .015)], M['scorch'], seg=24).location = (1.2, 0, .005)
    fx(c, 'smoke', (1.6, .3, .4), .8); fx(c, 'spark', (.9, 1.0, 1.0), .6)
    tube('Hinge', c, [V(.9, 1.0, .2), V(.95, .95, 1.2), V(1.1, .9, 1.6)], .05, M['iron'])
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 16, 1.6, 3.4, (.08, .2))


def wall_run(M):
    c = asset('C01_ENV_OUTPOST_WALL_001', 'structure512', 'Stage 1-3: defensive wall run blown open in the middle')
    rng = random.Random(3201)
    for k in range(9):
        x = -2.6 + k * .65
        if 3 <= k <= 5:      # the breach
            slab(f'Breach_{k}', c, M['basalt'], (x + rng.uniform(-.2, .2), rng.uniform(-.9, .6), .15), (.6, .5, .3), (rng.uniform(-.5, .5), rng.uniform(-.5, .5), rng.uniform(0, 3)), seed=3210 + k)
            continue
        h = 1.4 * (1 - .12 * abs(k - 4)) * rng.uniform(.8, 1.0)
        block(f'Seg_{k}', c, (.66, .55, h), M['basalt'], (x, 0, h / 2), rough=.04, seed=3220 + k)
        block(f'Cap_{k}', c, (.7, .62, .1), M['iron'], (x, 0, h + .05), (0, rng.uniform(-.1, .1), 0), bevel=.01)
        if k in (1, 7): block(f'Spike_{k}', c, (.08, .08, .55), M['iron_burnt'], (x, -.1, h + .3), (.3, 0, 0), rough=0)
    tube('Rebar', c, [V(-.9, 0, 1.0), V(-.6, -.2, 1.25), V(-.3, -.4, 1.05)], .025, M['iron'])
    lathe('Scorch', c, [(0, 0), (1.3, 0), (1.3, .01), (0, .012)], M['scorch'], seg=20).location = (0, -.4, .005)
    fx(c, 'smoke', (0, -.3, .5), .7); fx(c, 'ember', (.2, -.5, .1), .6)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 14, .4, 2.4, (.05, .14))


def watchtower(M):
    c = asset('C01_ENV_OUTPOST_TOWER_001', 'structure512', 'Stage 1-3: watchtower snapped and leaning on its rubble')
    rng = random.Random(3301)
    block('Base', c, (1.4, 1.4, 1.0), M['basalt'], (0, 0, .5), rough=.04, seed=3301)
    for s in (-1, 1):
        for t in (-1, 1):
            taper_tube(f'Leg_{s}{t}', c, [V(s * .55, t * .55, .9), V(s * .5 + .25, t * .5, 2.0), V(s * .45 + .6, t * .45 - .1, 2.9)], [.08, .07, .06], M['steel'], 6, s + t)
    for z in (1.5, 2.3):
        torus(f'Ring_{z}', c, .75, .035, M['iron'], loc=(.3 + (z - 1.5) * .35, 0, z), rot=(0, .35, 0), seg=4, rseg=4)
    block('Cabin', c, (1.5, 1.3, .9), M['plaster_soot'], (1.1, -.1, 3.1), (0, .42, .1), rough=.03, seed=3310)
    block('CabinRoof', c, (1.75, 1.55, .12), M['roof_burnt'], (1.3, -.1, 3.6), (0, .42, .1), bevel=.02)
    block('CabinWin', c, (.06, .9, .3), M['fire'], (1.85, -.1, 3.35), (0, .42, .1), rough=0)
    sphere('Searchlight', c, .18, M['iron_burnt'], (1.6, -.7, 3.0), 12, 8)
    fx(c, 'fire', (1.7, -.1, 3.4), .8); fx(c, 'smoke', (1.4, -.1, 4.0), 1.2); fx(c, 'spark', (1.6, -.7, 3.0), .5)
    for k in range(7): slab(f'Fallen_{k}', c, M['plaster_soot'], (rng.uniform(-1.6, 1.8), rng.uniform(-1.5, 1.0), .12), (.5, .4, .25), (rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.uniform(0, 3)), seed=3320 + k)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 12, .9, 2.2, (.05, .14))


def house_rubble(M):
    c = asset('C01_ENV_OUTPOST_HOUSE_001', 'structure512', 'Stage 1-3: home reduced to a rubble heap around one standing corner')
    rng = random.Random(3401)
    plinth('H1', c, M, 2.6, 2.0)
    block('CornerA', c, (1.1, .24, 1.7), M['plaster_soot'], (-.75, -.9, 1.15), rough=.04, seed=3401)
    block('CornerB', c, (.24, 1.0, 1.4), M['plaster_soot'], (-1.25, -.45, 1.0), rough=.04, seed=3402)
    block('CornerWin', c, (.42, .06, .5), M['window_dark'], (-.75, -1.03, 1.35), rough=0)
    for k in range(18):
        x, y = rng.uniform(-1.2, 1.3), rng.uniform(-.9, .9)
        slab(f'Heap_{k}', c, M['plaster_soot'] if k % 3 else M['roof_burnt'], (x, y, .3 + rng.uniform(0, .35) * (1 - abs(x) / 1.4)), (rng.uniform(.3, .6), rng.uniform(.25, .5), .14), (rng.uniform(-.6, .6), rng.uniform(-.6, .6), rng.uniform(0, 3)), seed=3410 + k)
    for k in range(4): tube(f'Rafter_{k}', c, [V(rng.uniform(-1, 0), rng.uniform(-.6, .6), .4), V(rng.uniform(.2, 1.3), rng.uniform(-.8, .8), rng.uniform(.6, 1.0))], .05, M['charred'])
    fx(c, 'smoke', (.3, 0, .9), .8); fx(c, 'ember', (.5, .2, .5), .7)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 12, 1.5, 2.6, (.05, .12))


def house_half(M):
    c = asset('C01_ENV_OUTPOST_HOUSE_002', 'structure512', 'Stage 1-3: home half standing, roof burned through, beams burning')
    rng = random.Random(3501)
    w, d, h = 2.8, 2.1, 1.7
    plinth('H2', c, M, w, d)
    walls('H2W', c, M, w, d, h, M['plaster_soot'], z=.3, broken=.55, seed=3501)
    windows('H2', c, M, w, d, 1.2, M['fire'], 'SE', 2)
    beams('H2', c, M, rng, 5, w, 2.0, M['charred'], burning=True)
    block('RoofRemnant', c, (1.2, 2.3, .1), M['roof_burnt'], (-.95, 0, 2.1), (0, .35, 0), bevel=.02)
    block('Door', c, (.6, .08, 1.0), M['window_dark'], (.6, -d / 2 - .12, .8), rough=0)
    fx(c, 'door', (.6, -d / 2 - .4, .1)); fx(c, 'fire', (.2, .1, 1.0), 1.1); fx(c, 'smoke', (0, .2, 2.4), 1.4)
    for k in range(6): slab(f'Fallen_{k}', c, M['roof_burnt'], (rng.uniform(-1.6, 1.6), rng.uniform(-1.5, -1.1), .1), (.45, .35, .08), (rng.uniform(-.5, .5), 0, rng.uniform(0, 3)), seed=3520 + k)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 10, 1.6, 2.6, (.04, .1))


def house_burning(M):
    c = asset('C01_ENV_OUTPOST_HOUSE_003', 'structure512', 'Stage 1-3: home burning with its roof still on, fire in every window')
    rng = random.Random(3601)
    w, d, h = 2.4, 1.9, 1.5
    plinth('H3', c, M, w, d)
    walls('H3W', c, M, w, d, h, M['plaster'], z=.3, seed=3601)
    windows('H3', c, M, w, d, 1.1, M['fire'], 'SEW', 2)
    roof = hip_roof('H3Roof', c, w + .5, d + .5, .9, M['roof_burnt'], h + .3)
    for k in range(3): block(f'Hole_{k}', c, (.4, .35, .05), M['fire'], (rng.uniform(-.7, .7), rng.uniform(-.4, .3), h + .65), (.45, 0, rng.uniform(0, 1)), rough=0)
    block('Door', c, (.55, .08, .95), M['fire'], (-.5, -d / 2 - .12, .78), rough=0)
    block('Chimney', c, (.3, .3, .8), M['basalt'], (.7, .4, h + .9), rough=.03, seed=3)
    fx(c, 'door', (-.5, -d / 2 - .45, .1)); fx(c, 'fire', (0, 0, h + .9), 1.3); fx(c, 'fire', (.6, -d / 2 - .1, 1.1), .6)
    fx(c, 'smoke', (.2, .2, h + 1.6), 1.6); fx(c, 'smoke', (.7, .4, h + 1.4), .8)
    for k in range(3): crate(f'Crate_{k}', c, M, (1.6 + rng.uniform(-.1, .2), -.6 + k * .5, 0), .4, rng.uniform(0, 1))
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 8, 1.5, 2.4, (.04, .1))


def hall(M):
    c = asset('C01_ENV_OUTPOST_HALL_001', 'structure1024', 'Stage 1-3: community hall, front standing, back collapsed', shadow=False)
    rng = random.Random(3701)
    w, d, h = 5.2, 3.4, 2.4
    plinth('Hall', c, M, w, d, .4)
    walls('HallW', c, M, w, d, h, M['plaster_soot'], z=.4, gaps='N', broken=.25, seed=3701, thick=.3)
    for k in range(4):   # front colonnade
        x = -1.8 + k * 1.2
        lathe(f'Col_{k}', c, [(0, 0), (.22, 0), (.18, h), (.26, h + .1), (0, h + .12)], M['plaster'], seg=10, smooth=False).location = (x, -d / 2 - .6, .4)
    block('Pediment', c, (w + .2, .6, .4), M['plaster'], (0, -d / 2 - .55, h + .7), rough=.03, seed=2)
    star('Emblem', c, .35, .12, M['gold'], 8, .03, (0, -d / 2 - .87, h + .75), (PI / 2, 0, 0))
    windows('Hall', c, M, w, d, 1.5, M['fire'], 'S', 3, (.5, .8))
    block('RoofFront', c, (w + .5, 1.8, .16), M['roof_burnt'], (0, -.8, h + .55), (-.25, 0, 0), bevel=.02)
    for k in range(10): slab(f'BackFall_{k}', c, M['roof_burnt'] if k % 2 else M['plaster_soot'], (rng.uniform(-2.4, 2.4), rng.uniform(.6, 2.1), .35 + rng.uniform(0, .5)), (.8, .6, .2), (rng.uniform(-.6, .6), rng.uniform(-.6, .6), rng.uniform(0, 3)), seed=3710 + k)
    beams('Hall', c, M, rng, 6, w, h + .3, M['charred'], burning=True)
    block('Door', c, (1.0, .08, 1.5), M['window_dark'], (0, -d / 2 - .17, 1.15), rough=0)
    fx(c, 'door', (0, -d / 2 - 1.2, .1)); fx(c, 'smoke', (.5, 1.2, h + 1.5), 1.8); fx(c, 'fire', (-1.2, 1.0, 1.2), 1.2); fx(c, 'fire', (1.4, 1.4, .9), 1.0)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 22, 2.6, 4.6, (.06, .16))


def rover(M):
    c = asset('C01_ENV_OUTPOST_ROVER_001', 'structure512', 'Stage 1-3: overturned ground rover')
    rng = random.Random(3801); tilt = 2.4
    body = block('Body', c, (2.6, 1.3, .8), M['hull'], (0, 0, .7), (tilt, 0, .25), bevel=.08)
    block('Cab', c, (1.0, 1.1, .6), M['hull_panel'], (.6, -.35, .45), (tilt, 0, .25), bevel=.06)
    block('Glass', c, (.6, .9, .05), M['cockpit'], (.95, -.3, .32), (tilt + .4, 0, .25), rough=0)
    for k, (x, y) in enumerate(((-.9, .55), (.9, .7), (-1.0, -.1), (.8, .05))):
        wheel(f'Wheel_{k}', c, M, (x, y + .35, 1.15 + (k % 2) * .05), .36, (PI / 2 + tilt, 0, .25))
    block('Scorch', c, (1.2, .9, .05), M['scorch'], (-.4, .2, 1.13), (tilt, 0, .25), rough=0)
    crate('Spill', c, M, (1.5, -1.0, 0), .4, .6, open_lid=True)
    fx(c, 'smoke', (-.4, .3, 1.3), .9); fx(c, 'spark', (.9, .1, .9), .5)
    debris('Glass', c, M, rng, 8, .6, 1.6, [M['steel'], M['hull']], (.04, .1))


def hauler(M):
    c = asset('C01_ENV_OUTPOST_HAULER_001', 'structure512', 'Stage 1-3: burned-out cargo hauler, its cab crushed')
    rng = random.Random(3901)
    block('Bed', c, (3.4, 1.4, .3), M['steel_burnt'], (-.3, 0, .55), bevel=.03)
    for k in range(3): block(f'Rib_{k}', c, (.08, 1.45, .9), M['iron_burnt'], (-1.6 + k * 1.0, 0, 1.05), (0, .1 * k, 0), rough=0)
    block('Cargo', c, (1.0, .9, .7), M['container'], (-1.0, .1, 1.05), (.1, 0, .2), bevel=.03)
    block('Cab', c, (1.1, 1.4, .6), M['hull'], (1.75, 0, .9), (0, -.25, 0), bevel=.06)
    block('CabCrush', c, (1.2, 1.5, .25), M['steel'], (1.75, 0, 1.25), (.15, -.4, .1), bevel=.04)
    block('Glass', c, (.05, 1.2, .35), M['fire'], (2.32, 0, .95), (0, -.25, 0), rough=0)
    for k, x in enumerate((-1.6, -.2, 1.7)):
        for s in (-1, 1): wheel(f'Wheel_{k}{s}', c, M, (x, s * .75, .38), .36)
    fx(c, 'fire', (1.9, 0, 1.0), .9); fx(c, 'smoke', (1.6, 0, 1.8), 1.3); fx(c, 'fire', (-1.0, .1, 1.4), .6)
    debris('Bits', c, M, rng, 9, 1.0, 2.2, [M['steel_burnt'], M['hull']], (.05, .12))


def generator(M):
    c = asset('C01_ENV_OUTPOST_GENERATOR_001', 'structure512', 'Stage 1-3: damaged power generator, coils exposed and sparking')
    rng = random.Random(4001)
    block('Pad', c, (2.6, 1.8, .2), M['basalt'], (0, 0, .1), rough=.02, seed=1)
    block('Housing', c, (1.9, 1.2, 1.1), M['steel'], (0, 0, .75), bevel=.05)
    block('HousingSplit', c, (.9, 1.25, .6), M['steel_burnt'], (.6, -.2, 1.45), (.5, .3, .2), bevel=.04)
    for k in range(4): torus(f'Coil_{k}', c, .28, .06, M['bronze'], loc=(-.4 + k * .3, -.1, 1.4), rot=(0, PI / 2, 0), seg=16, rseg=6)
    crystal('Core', c, V(.2, -.1, 1.1), (0, 0, 1), .5, .12, M['core_dim'], 6, rng)
    for k in range(6): block(f'Fin_{k}', c, (.05, 1.25, .8), M['iron'], (-.85 + k * .1, 0, .75), rough=0)
    sphere('Warn', c, .07, M['warn'], (-.9, -.62, 1.35), 10, 6)
    for k in range(2): cable(f'Cable_{k}', c, M, (.9, .3 + k * .2, .6), (2.4, 1.2 + k * .5, .02), .25)
    fx(c, 'spark', (.4, -.2, 1.5), 1.0); fx(c, 'spark', (-.3, -.6, 1.2), .7); fx(c, 'light', (-.9, -.62, 1.35), .6); fx(c, 'smoke', (.4, -.1, 2.0), 1.0)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 8, 1.2, 2.2, (.04, .1))


def comms(M):
    c = asset('C01_ENV_OUTPOST_COMMS_001', 'structure512', "Stage 1-3: the outpost's communication array, mast down, dish torn")
    rng = random.Random(4101)
    block('Shack', c, (1.3, 1.1, 1.0), M['plaster_soot'], (-1.2, .3, .5), rough=.03, seed=1)
    block('ShackRoof', c, (1.5, 1.3, .1), M['iron_burnt'], (-1.2, .3, 1.05), (0, .1, 0), bevel=.01)
    block('Console', c, (.06, .6, .35), M['screen'], (-.53, .3, .7), rough=0)
    for k in range(3): taper_tube(f'Mast_{k}', c, [V(.2 + k * .25, -.2, .05), V(1.2 + k * .2, -.4, .6), V(2.3 + k * .1, -.6, .4)], [.06, .05, .04], M['steel'], 6, k)
    torus('Dish', c, .8, .05, M['steel'], loc=(2.0, .5, .45), rot=(1.2, .3, .5), seg=32, rseg=6, arc=TAU * .78)
    lathe('DishBowl', c, [(0, 0), (.75, .2), (.8, .24), (0, .05)], M['steel_burnt'], seg=24, arc=TAU * .75).location = (2.0, .5, .3)
    sphere('Blink', c, .06, M['warn'], (-1.2, -.25, 1.15), 10, 6)
    fx(c, 'light', (-1.2, -.25, 1.15), .5); fx(c, 'spark', (.9, -.35, .6), .7); fx(c, 'smoke', (-1.2, .3, 1.4), .7)
    cable('Feed', c, M, (-.55, .1, .6), (1.6, .4, .1), .25)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 9, 1.0, 2.4, (.04, .1))


def tank(M):
    c = asset('C01_ENV_OUTPOST_TANK_001', 'structure512', 'Stage 1-3: ruptured coolant tank on legs, smoking')
    rng = random.Random(4201)
    for s in (-1, 1):
        for t in (-1, 1): taper_tube(f'Leg_{s}{t}', c, [V(s * .7, t * .7, 0), V(s * .55, t * .55, 1.0)], [.07, .06], M['steel'], 6, s * t)
    lathe('Tank', c, [(0, 0), (.95, .05), (1.0, .3), (1.0, 1.4), (.9, 1.6), (0, 1.7)], M['steel'], seg=24, arc=TAU * .82, a0=-.9).location = (0, 0, 1.0)
    torus('Band', c, 1.02, .04, M['iron'], loc=(0, 0, 1.6), seg=24, rseg=4)
    block('Tear', c, (.5, .1, .7), M['ember'], (.3, -.95, 1.9), (0, 0, -.3), rough=0)
    for k in range(4): block(f'Peel_{k}', c, (.4, .05, .5), M['steel_burnt'], (.6 + k * .1, -1.1 - k * .08, 2.0 - k * .2), (.3, .2 * k, -.5), rough=0)
    lathe('Puddle', c, [(0, 0), (.7, 0), (.7, .008), (0, .01)], M['scorch'], seg=20).location = (.45, -1.05, .005)
    fx(c, 'smoke', (.3, -.9, 2.3), 1.3); fx(c, 'steam', (.4, -1.0, 2.0), .9)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 6, 1.0, 1.8, (.04, .09))


def shrine(M):
    c = asset('C01_ENV_OUTPOST_SHRINE_001', 'structure512', 'Stage 1-3: destroyed ancient shrine the settlement was built around')
    rng = random.Random(4301)
    A['engraved_disc']('Floor', c, M, 2.2, .0, mat='astral', rings=3, glyphs=16, broken=1.2)
    for k in range(5):
        a = TAU * k / 5 + .4; x, y = math.cos(a) * 1.7, math.sin(a) * 1.4
        h = [2.2, .7, 1.4, .4, 1.8][k]
        lathe(f'Pillar_{k}', c, [(0, 0), (.24, 0), (.2, h), (0, h)], M['astral'], seg=10, smooth=False).location = (x, y, 0)
        if h < 1.5: block(f'Drum_{k}', c, (.45, .4, .4), M['astral'], (x + rng.uniform(.4, .8), y + rng.uniform(-.5, .3), .2), (rng.uniform(0, 1), 1.4, 0), rough=.04, seed=k)
    crystal('Heart', c, V(0, 0, .1), (0, 0, 1), .9, .2, M['core_dim'], 6, rng)
    slab('Lintel', c, M['astral_dark'], (.4, -.4, .2), (2.0, .4, .3), (0, .1, .5), seed=4310)
    fx(c, 'ember', (0, 0, .5), .8)
    scatter_rubble('Chips', c, M['astral'], rng, 14, .8, 2.4, (.04, .1))


def burning_tree(M):
    c = asset('C01_ENV_OUTPOST_TREE_001', 'structure512', 'Stage 1-3: burning tree, still standing')
    rng = random.Random(4401); out = []
    limb('Trunk', c, M, rng, (0, 0, -.05), (.05, .02, 1), 2.8, .26, 3, out, 7, .14)
    lathe('Flare', c, [(0, 0), (.45, 0), (.32, .12), (.26, .4), (0, .4)], M['charred'], seg=10)
    for k, (pts, _r) in enumerate(out[:6]): fx(c, 'fire', pts[-1], .6 + .1 * (k % 3))
    fx(c, 'smoke', (0, 0, 3.4), 1.3)
    scatter_rubble('Ash', c, M['ash'], rng, 10, .5, 1.4, (.04, .1))


def felled_tree(M):
    c = asset('C01_ENV_OUTPOST_TREE_002', 'structure512', 'Stage 1-3: tree felled across rubble, its roots torn up')
    rng = random.Random(4501)
    taper_tube('Log', c, [V(-2.2, .3, .35), V(-1, .15, .42), V(.4, -.05, .4), V(1.8, -.3, .3), V(2.5, -.4, .2)], [.3, .27, .23, .16, .08], M['charred'], 9, 4501)
    for k in range(5):
        a = rng.uniform(-1, 1); taper_tube(f'Branch_{k}', c, [V(-.6 + k * .6, .1, .4), V(-.3 + k * .6, .8 * math.copysign(1, a), .7), V(k * .6, 1.3 * math.copysign(1, a), .5)], [.08, .05, .02], M['charred'], 6, k)
    for k in range(6):
        a = TAU * k / 6; taper_tube(f'Root_{k}', c, [V(-2.3, .3, .4), V(-2.5 + math.cos(a) * .5, .3 + math.sin(a) * .5, .5 + math.sin(a) * .3), V(-2.7 + math.cos(a) * .8, .3 + math.sin(a) * .8, .2)], [.1, .06, .02], M['timber'], 6, k)
    rock('Socket', c, M['basalt_ash'], (-2.5, .3, 0), (.6, .55, .3), 4510)
    fx(c, 'ember', (.4, 0, .5), .8); fx(c, 'smoke', (1.2, -.2, .7), .7)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 10, .6, 2.5, (.04, .12))


def market(M):
    c = asset('C01_ENV_OUTPOST_MARKET_001', 'structure512', 'Stage 1-3: collapsed market stalls, awnings torn')
    rng = random.Random(4601)
    for k, (x, y, fall) in enumerate(((-1.3, .2, 0), (0, -.3, .6), (1.3, .3, 1.1))):
        for s in (-1, 1): taper_tube(f'Pole_{k}{s}', c, [V(x + s * .5, y - .4, 0), V(x + s * .5 + fall * .3 * s, y - .4, 1.5 - fall * .6)], [.04, .035], M['timber'], 5, k)
        block(f'Counter_{k}', c, (1.1, .5, .7), M['timber'], (x, y, .35), (0, 0, rng.uniform(-.1, .1)), rough=.02, seed=k)
        block(f'Awning_{k}', c, (1.3, .9, .03), M['canvas_red'] if k % 2 else M['canvas'], (x, y - .1, 1.45 - fall * .6), (.3 + fall, fall * .4, 0), rough=0)
        for i in range(3): sphere(f'Goods_{k}{i}', c, .1, M['amberlight'] if (k + i) % 3 == 0 else M['crate'], (x - .3 + i * .3, y, .78), 8, 6)
    crate('Box1', c, M, (-.6, -1.0, 0), .45, .4, open_lid=True); crate('Box2', c, M, (.8, -1.1, 0), .38, -.3)
    fx(c, 'fire', (0, -.3, 1.0), .7); fx(c, 'smoke', (0, -.3, 1.6), .9)
    debris('Spill', c, M, rng, 10, .5, 2.0, [M['crate'], M['canvas']], (.04, .1))


def ground_pieces(M):
    for aid, seed, r, glow in (('C01_ENV_OUTPOST_CRATER_001', 4701, 1.5, True), ('C01_ENV_OUTPOST_CRATER_002', 4721, 1.0, False)):
        c = asset(aid, 'structure512', 'Stage 1-3: impact crater (ground level)'); rng = random.Random(seed)
        lathe('Bowl', c, [(0, .01), (r * .6, .02), (r, .07), (r * 1.25, .16), (r * 1.5, .02)], M['scorch'], seg=40)   # above z = 0: the export ground catches anything below it
        if glow: lathe('Molten', c, [(0, .025), (r * .45, .028), (r * .45, .03), (0, .032)], M['magma'], seg=24)
        for k in range(16 if glow else 10):
            a = rng.uniform(0, TAU); d = rng.uniform(r * 1.1, r * 1.9)
            rock(f'Thrown_{k}', c, M['basalt_ash'], (math.cos(a) * d, math.sin(a) * d * .85, 0), (rng.uniform(.06, .16),) * 2 + (rng.uniform(.04, .1),), seed + k)
        fx(c, 'smoke', (0, 0, .2), .7 if glow else .5)
        if glow: fx(c, 'ember', (0, 0, .1), .8)

    c = asset('C01_ENV_OUTPOST_DEBRIS_001', 'structure512', 'Stage 1-3: scattered building debris and roof tiles (ground level)'); rng = random.Random(4741)
    debris('Tiles', c, M, rng, 26, .2, 2.4, [M['roof_burnt'], M['plaster_soot'], M['timber']], (.06, .18))
    for k in range(3): tube(f'Beam_{k}', c, [V(rng.uniform(-2, 0), rng.uniform(-1, 1), .06), V(rng.uniform(0, 2), rng.uniform(-1, 1), .08)], .05, M['charred'])
    fx(c, 'ember', (.3, .1, .1), .6)

    c = asset('C01_ENV_OUTPOST_SUPPLIES_001', 'structure512', 'Stage 1-3: abandoned supplies, crates, cases and bedrolls (ground level)'); rng = random.Random(4761)
    for k, (x, y) in enumerate(((-1.1, .2), (-.5, .5), (.4, -.2), (1.0, .4))): crate(f'Crate_{k}', c, M, (x, y, 0), rng.uniform(.3, .45), rng.uniform(0, 2), M['crate'] if k % 2 else M['container_b'], open_lid=k == 2)
    for k in range(3): lathe(f'Roll_{k}', c, [(0, -.35), (.13, -.35), (.13, .35), (0, .35)], M['blanket'], seg=12).location = (-1.4 + k * .9, -.8, .13)
    for k in range(3): block(f'Case_{k}', c, (.4, .28, .14), M['hull'] if k else M['canvas_red'], (rng.uniform(-1.4, 1.4), rng.uniform(-1.2, -.6), .07), (0, 0, rng.uniform(0, 3)), bevel=.02)
    star('Medkit', c, .08, .03, M['warn'], 4, .01, (rng.uniform(-1, 1), -1.0, .15), (0, 0, 0))

    c = asset('C01_ENV_OUTPOST_WRECK_001', 'structure512', 'Stage 1-3: low burning wreckage (ground level)'); rng = random.Random(4781)
    for k in range(7): block(f'Plate_{k}', c, (rng.uniform(.4, .9), rng.uniform(.3, .6), .05), M['steel_burnt'] if k % 2 else M['hull'], (rng.uniform(-1.2, 1.2), rng.uniform(-.8, .8), .06), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, 3)), rough=0)
    block('Frame', c, (1.6, .1, .3), M['iron_burnt'], (0, 0, .15), (0, .2, .4), rough=0)
    sphere('Glow', c, .25, M['ember'], (.2, .1, .05), 12, 6, .3)
    fx(c, 'fire', (.2, .1, .2), .9); fx(c, 'smoke', (.2, .1, .8), 1.0)

    c = asset('C01_ENV_OUTPOST_WALKWAY_001', 'structure512', 'Stage 1-3: broken walkway over a glowing fissure (ground level)'); rng = random.Random(4801)
    lathe('Fissure', c, [(0, 0), (1.0, 0), (1.0, .015), (0, .02)], M['magma'], seg=12).scale = (2.4, .25, 1)
    for k in range(8):
        if k in (3, 4): continue
        block(f'Deck_{k}', c, (.36, 1.0, .06), M['steel'], (-1.6 + k * .42, 0, .18 - (.08 if k in (2, 5) else 0)), (0, (.25 if k == 2 else -.25 if k == 5 else 0), 0), rough=0)
    for s in (-1, 1): tube(f'Rail_{s}', c, [V(-1.7, s * .5, .45), V(-.5, s * .5, .45), V(-.2, s * .5, .1)], .025, M['iron'])
    fx(c, 'ember', (0, 0, .05), .9)

    c = asset('C01_ENV_OUTPOST_CRACKS_001', 'structure512', 'Stage 1-3: cracked, heaved paving (ground level)'); rng = random.Random(4821)
    for k in range(14):
        x, y = -1.6 + (k % 5) * .8 + rng.uniform(-.1, .1), -.9 + (k // 5) * .8 + rng.uniform(-.1, .1)
        block(f'Slab_{k}', c, (.74, .74, .1), M['paving'], (x, y, .05 + (rng.uniform(0, .12) if k % 4 == 0 else 0)), (rng.uniform(-.12, .12), rng.uniform(-.12, .12), rng.uniform(-.1, .1)), rough=.02, seed=k)

    c = asset('C01_ENV_OUTPOST_CABLES_001', 'structure512', 'Stage 1-3: downed power poles and cables (ground level)'); rng = random.Random(4841)
    taper_tube('PoleA', c, [V(-2.0, .2, .1), V(-.4, .0, .18)], [.08, .06], M['timber'], 6, 1)
    taper_tube('PoleB', c, [V(.6, -.5, 0), V(1.0, -.4, 1.0)], [.08, .06], M['timber'], 6, 2)
    block('CrossB', c, (.8, .06, .06), M['timber'], (1.0, -.4, .95), (0, 0, .2), rough=0)
    for k in range(3): cable(f'Line_{k}', c, M, (-.4, -.1 + k * .1, .2), (1.0, -.6 + k * .2, .95), .3, .015)
    for k in range(2): cable(f'Loose_{k}', c, M, (1.0, -.4, .95), (2.2, .3 + k * .4, .02), .4, .015)
    fx(c, 'spark', (2.2, .3, .05), .6)

    c = asset('C01_ENV_OUTPOST_PAD_001', 'structure1024', 'Stage 1-3: scorched landing pad (ground level, under the ship)', shadow=False); rng = random.Random(4861)
    lathe('Pad', c, [(0, 0), (4.6, 0), (4.6, .12), (4.4, .16), (0, .16)], M['basalt'], seg=8, smooth=False)
    torus('Ring', c, 3.6, .07, M['hazard'], loc=(0, 0, .17), seg=64, rseg=4, flat=.3)
    for k in range(8):
        a = TAU * k / 8; block(f'Mark_{k}', c, (.6, .14, .02), M['hazard'], (math.cos(a) * 4.0, math.sin(a) * 4.0, .17), (0, 0, a), rough=0)
        sphere(f'PadLight_{k}', c, .07, M['lamp'] if k % 2 else M['warn'], (math.cos(a + .4) * 4.3, math.sin(a + .4) * 4.3, .2), 8, 6)
    lathe('Scorch', c, [(0, 0), (2.8, 0), (2.8, .005), (0, .006)], M['scorch'], seg=32).location = (.3, .2, .165)
    for k in range(10): slab(f'Crack_{k}', c, M['basalt_ash'], (rng.uniform(-3.5, 3.5), rng.uniform(-3, 3), .12), (.5, .3, .08), (0, 0, rng.uniform(0, 3)), seed=4870 + k)

    c = asset('C01_ENV_OUTPOST_BEACON_001', 'structure512', 'Stage 1-3: evacuation beacons and emergency lights (ground level)'); rng = random.Random(4881)
    for k, (x, y) in enumerate(((-1.6, .3), (-.5, -.4), (.6, .4), (1.6, -.3))):
        lathe(f'Post_{k}', c, [(0, 0), (.12, 0), (.08, .55), (0, .58)], M['steel'], seg=8, smooth=False).location = (x, y, 0)
        sphere(f'Lamp_{k}', c, .09, M['warn'] if k % 2 else M['lamp'], (x, y, .62), 10, 6)
        fx(c, 'light', (x, y, .62), .5)
    block('Sign', c, (.9, .06, .5), M['hazard'], (0, .8, .45), (0, 0, .1), rough=0)
    lathe('SignPost', c, [(0, 0), (.04, 0), (.04, .25), (0, .25)], M['steel'], seg=6).location = (0, .8, 0)


def ship(M):
    """The evacuation vessel: an ivory and indigo hull on four landing legs, nose east, the boarding ramp on the camera
    side. State 'idle': ramp up. State 'ramp': 6 frames, the ramp lowering (the runtime plays it both ways)."""
    c = asset('C01_ENV_OUTPOST_SHIP_001', 'structure1024', 'Stage 1-3/1-4: damaged evacuation vessel, the ramp on the camera side', shadow=False)
    rng = random.Random(5001)
    shared = bpy.data.collections.new('ShipHull'); c.children.link(shared); shared['sb_shared'] = True
    L, R, Z = 8.4, 1.25, 1.75
    prof = [(0, -L / 2), (.7, -L / 2 + .05), (1.05, -L / 2 + .6), (R, -1.8), (R, 1.6), (1.0, L / 2 - 1.0), (.55, L / 2 - .2), (0, L / 2)]
    hull = lathe('Hull', shared, prof, M['hull'], seg=28); hull.rotation_euler = (0, PI / 2, 0); hull.location = (0, 0, Z); hull.scale = (.82, 1.0, 1.0)
    keel = lathe('Keel', shared, [(0, -L / 2 + .6), (.75, -L / 2 + .9), (.8, 2.2), (0, 2.8)], M['hull_dark'], seg=20); keel.rotation_euler = (0, PI / 2, 0); keel.location = (0, 0, Z - .55); keel.scale = (.6, 1.0, 1.0)
    for k in range(6):   # indigo hull panels, some missing, some hanging
        x = -2.6 + k * 1.0
        if k == 2: continue
        block(f'Panel_{k}', shared, (.85, .05, .7), M['hull_panel'], (x, -R * .85, Z + .25), (.15, 0, 0), rough=0)
    block('PanelHang', shared, (.8, .05, .6), M['hull_panel'], (-.6, -R * .95, Z - .3), (.6, .3, .2), rough=0)
    block('Breach', shared, (.8, .06, .5), M['ember'], (-.6, -R * .82, Z + .3), (.15, 0, 0), rough=0)
    for k in range(5): block(f'Scorch_{k}', shared, (rng.uniform(.4, .9), .04, rng.uniform(.2, .5)), M['scorch'], (rng.uniform(-3, 2.5), -R * .9, Z + rng.uniform(-.3, .6)), (.2, 0, rng.uniform(-.3, .3)), rough=0)
    plate('Spine', shared, [(3.2, -.32), (-3.7, -.45), (-3.7, .45), (3.2, .32)], .06, M['hull_panel'], (0, 0, Z + 1.0), bevel=.02)
    for k in range(5): torus(f'Seam_{k}', shared, 1.0, .015, M['hull_dark'], loc=(-1.6 + k * .75, 0, Z), rot=(0, PI / 2, 0), seg=28, rseg=4).scale = (1.03, 1.25 * 1.0, 1.0)
    torus('Trim', shared, 1.0, .03, M['gold'], loc=(1.6, 0, Z), rot=(0, PI / 2, 0), seg=28, rseg=4)
    torus('TrimB', shared, 1.05, .03, M['gold'], loc=(-1.8, 0, Z), rot=(0, PI / 2, 0), seg=28, rseg=4)
    # cockpit at the nose (east), command window
    block('Cockpit', shared, (1.0, 1.1, .35), M['cockpit'], (3.0, 0, Z + .55), (0, -.35, 0), bevel=.08)
    block('CockpitFrame', shared, (1.05, .1, .4), M['hull_dark'], (3.0, 0, Z + .57), (0, -.35, 0), rough=0)
    # stub wings and the two main engines at the tail (west), one damaged
    for s in (-1, 1):
        plate(f'Wing_{s}', shared, [(.6, s * .8), (-2.6, s * .8), (-3.1, s * 2.7), (-2.3, s * 2.75)], .14, M['hull'], (0, 0, Z - .15), (s * .06, 0, 0))
        plate(f'WingStripe_{s}', shared, [(-.2, s * 1.3), (-2.75, s * 1.3), (-3.0, s * 2.2), (-1.4, s * 2.2)], .02, M['hull_panel'], (0, 0, Z - .07 + abs(s) * .04), (s * .06, 0, 0), bevel=0)
        plate(f'Fin_{s}', shared, [(-2.0, 0), (-3.3, 0), (-3.5, 1.1), (-2.9, 1.1)], .1, M['hull_dark'], (0, s * .55, Z + .8), (PI / 2 - s * .35, 0, 0))
        sphere(f'WingLight_{s}', shared, .08, M['warn'], (-2.0, s * 2.55, Z), 10, 6); fx(shared, 'light', (-2.0, s * 2.55, Z), .6)
        eng = lathe(f'Engine_{s}', shared, [(0, 0), (.55, 0), (.6, .3), (.6, 1.6), (.45, 1.9), (0, 1.9)], M['hull_dark'], seg=20)
        eng.rotation_euler = (0, -PI / 2, 0); eng.location = (-2.3, s * 1.45, Z - .05)
        torus(f'Nozzle_{s}', shared, .45, .09, M['iron_burnt'], loc=(-4.25, s * 1.45, Z - .05), rot=(0, PI / 2, 0), seg=20, rseg=6)
        lathe(f'Core_{s}', shared, [(0, 0), (.38, 0), (.38, .05), (0, .06)], M['engine'] if s > 0 else M['core_dim'], seg=20).rotation_euler = (0, -PI / 2, 0)
        bpy.data.objects[f'Core_{s}'].location = (-4.2, s * 1.45, Z - .05)
        fx(shared, 'engine', (-4.35, s * 1.45, Z - .05), 1.2 if s > 0 else .8)
    fx(shared, 'smoke', (-3.6, -1.45, Z + .6), 1.4); fx(shared, 'spark', (-3.4, -1.9, Z - .3), .8); fx(shared, 'smoke', (-.6, -R, Z + .5), 1.0); fx(shared, 'spark', (-.6, -R - .1, Z + .2), .6)
    # VTOL thrusters under the hull (they ignite on lift-off)
    for k, (x, y) in enumerate(((2.0, 0), (-1.2, .9), (-1.2, -.9))):
        lathe(f'Vtol_{k}', shared, [(0, 0), (.32, 0), (.32, .18), (0, .2)], M['thruster'], seg=16).location = (x, y, Z - 1.0)
        fx(shared, 'thruster', (x, y, Z - 1.0), 1.0)
    # landing legs and feet
    for k, (x, y) in enumerate(((2.4, .9), (2.4, -.9), (-2.4, 1.1), (-2.4, -1.1))):
        taper_tube(f'Leg_{k}', shared, [V(x * .9, y * .7, Z - .6), V(x, y * 1.1, Z - 1.2), V(x * 1.02, y * 1.2, .12)], [.09, .08, .07], M['steel'], 6, k)
        lathe(f'Foot_{k}', shared, [(0, 0), (.3, 0), (.26, .1), (0, .12)], M['iron'], seg=10, smooth=False).location = (x * 1.02, y * 1.2, 0)
    # warning lights on the spine, antenna
    for k, x in enumerate((-2.6, -.2, 2.2)):
        sphere(f'Spine_{k}', shared, .07, M['warn'] if k != 1 else M['lamp'], (x, 0, Z + R * .82 + .04), 10, 6); fx(shared, 'light', (x, 0, Z + R * .82 + .05), .5)
    tube('Antenna', shared, [V(1.0, .2, Z + 1.0), V(.9, .25, Z + 1.6), V(.6, .3, Z + 1.9)], .02, M['steel'])
    # the boarding ramp: hinged on the hull's lower edge on the camera side; door glow behind it
    block('Doorway', shared, (1.2, .05, 1.0), M['lamp'], (.4, -R * .8, Z - .15), (.25, 0, 0), rough=0)
    hinge = V(.4, -R * .78, Z - .62)
    fx(shared, 'ramp', (.4, -R * .78 - 2.1 * math.cos(math.radians(33)), .05)); fx(shared, 'door', (.4, -R * .8, Z - .2))
    states = {}
    for st in ('idle', 'ramp'):
        sc = bpy.data.collections.new(f'Ship_{st}'); c.children.link(sc); sc['sb_state'] = st; states[st] = sc
    for st, sc in states.items():
        piv = bpy.data.objects.new(f'RampHinge_{st}', None); sc.objects.link(piv); piv.location = hinge
        ramp = block(f'Ramp_{st}', sc, (1.15, 2.1, .08), M['hull_dark'], (0, -1.05, 0), rough=0)
        ramp.parent = piv
        for k in range(4):
            r2 = block(f'RampRib_{st}_{k}', sc, (1.1, .05, .04), M['hazard'], (0, -.3 - k * .45, .05), rough=0); r2.parent = piv
        closed_a, open_a = math.radians(-82), math.radians(33)   # about X: negative folds the ramp up against the hull, positive lowers it to the ground
        if st == 'idle': piv.rotation_euler = (closed_a, 0, 0)
        else:
            sc['sb_frame_start'] = 1; sc['sb_frame_end'] = 6; sc['sb_fps'] = 12
            for f in range(1, 7):
                t = (f - 1) / 5; t = t * t * (3 - 2 * t); piv.rotation_euler = (closed_a * (1 - t) + open_a * t, 0, 0)
                piv.keyframe_insert('rotation_euler', frame=f)


# ============================================================================ Stage 1-4: the spaceport
def spaceport(M):
    c = asset('C01_ENV_OUTPOST_BUNKER_001', 'structure1024', 'Stage 1-4: breached perimeter bunker; the road leaves it heading east', shadow=False); rng = random.Random(5101)
    for k, (x, y, sx, sy, sz) in enumerate(((-3.0, 0, 2.0, 3.2, 1.6), (-1.4, 3.0, 1.6, 1.0, 1.3), (-1.3, -3.0, 1.5, 1.0, 1.1))):
        rock(f'Bank_{k}', c, M['basalt'], (x, y, 0), (sx, sy, sz), 5101 + k * 7, .34, 4, .05)
    block('Bunker', c, (2.2, 3.6, 1.3), M['basalt'], (-.4, 0, .65), rough=.03, seed=5)
    block('BunkerTop', c, (2.4, 3.8, .2), M['iron'], (-.4, 0, 1.38), (0, .05, 0), bevel=.02)
    block('Mouth', c, (.1, 1.8, .9), M['cavedark'], (.72, 0, .5), rough=0)
    for s in (-1, 1):
        slab(f'Blown_{s}', c, M['steel_burnt'], (1.6, s * 1.4, .1), (1.4, .9, .1), (0, 0, s * .5), seed=5110 + s)
        block(f'Turret_{s}', c, (.7, .7, .5), M['steel_burnt'], (-.4, s * 1.4, 1.7), (0, .4 * s, .3), bevel=.04)
        tube(f'Barrel_{s}', c, [V(-.1, s * 1.4, 1.75), V(.5, s * 1.6, 1.45)], .06, M['iron'])
    fx(c, 'fire', (.75, .4, .6), 1.0); fx(c, 'smoke', (-.2, 1.4, 2.2), 1.2); fx(c, 'spark', (-.3, -1.4, 1.8), .7)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 14, 1.8, 3.2, (.08, .18))

    c = asset('C01_ENV_OUTPOST_HANGAR_001', 'structure1024', 'Stage 1-4: damaged hangar, one door blown out', shadow=False); rng = random.Random(5201)
    w, d = 5.4, 3.6
    for k in range(7):   # standing arch ribs (half circles over the floor, the hangar runs along X)
        torus(f'Arch_{k}', c, 1.8, .08, M['steel'], a0=-PI / 2, arc=PI, loc=(-w / 2 + k * w / 6, 0, 0), rot=(0, -PI / 2, 0), seg=24, rseg=6)
    for k, (x0, x1) in enumerate(((-w / 2, -.5), (.4, w / 2))):   # the curved skin, a hole torn through it in the middle
        o = lathe(f'Skin_{k}', c, [(1.76, x0), (1.76, x1)], M['hull'], seg=24, arc=PI, a0=-PI / 2, cap=False); o.rotation_euler = (0, -PI / 2, 0)
    for k in range(5): slab(f'Torn_{k}', c, M['hull'], (-.1 + (k - 2) * .3, (k - 2) * .5, .1), (.5, .4, .05), (.3, .2 * k, k), seed=5230 + k)
    fx(c, 'smoke', (0, 0, 1.6), 1.2)
    block('DoorL', c, (.08, 1.7, 1.6), M['steel_burnt'], (w / 2 + .05, -.9, .8), rough=0)
    slab('DoorR', c, M['steel_burnt'], (w / 2 + 1.2, .9, .1), (1.7, 1.6, .1), (0, 0, .4), seed=5210)
    block('Inside', c, (.05, 3.0, 1.6), M['cavedark'], (w / 2 - .2, 0, .8), rough=0)
    fx(c, 'fire', (w / 2 - .4, .5, .4), 1.1); fx(c, 'smoke', (0, .4, 2.3), 1.6); fx(c, 'light', (w / 2 + .1, -1.8, 1.7), .6)
    sphere('Warn', c, .08, M['warn'], (w / 2 + .1, -1.8, 1.7), 10, 6)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 16, 3.0, 4.6, (.06, .16))

    c = asset('C01_ENV_OUTPOST_CONTROL_001', 'structure512', 'Stage 1-4: launch control tower, windows shattered'); rng = random.Random(5301)
    lathe('Stem', c, [(0, 0), (.75, 0), (.55, .4), (.45, 2.6), (0, 2.6)], M['plaster_soot'], seg=8, smooth=False)
    lathe('Cab', c, [(0, 2.5), (.7, 2.5), (1.15, 2.8), (1.15, 3.3), (.8, 3.5), (0, 3.55)], M['hull'], seg=8, smooth=False)
    for k in range(8):
        a = TAU * k / 8 + PI / 8
        if k in (5, 6): block(f'Win_{k}', c, (.5, .05, .4), M['window_dark'] if k % 2 else M['cockpit'], (math.cos(a) * 1.1, math.sin(a) * 1.1, 3.05), (0, 0, a + PI / 2), rough=0)
    tube('Mast', c, [V(0, 0, 3.5), V(.1, 0, 4.4)], .03, M['steel']); sphere('Top', c, .07, M['warn'], (.1, 0, 4.45), 10, 6)
    fx(c, 'light', (.1, 0, 4.45), .6); fx(c, 'spark', (.7, -.8, 3.0), .6); fx(c, 'smoke', (-.5, .3, 3.9), 1.0)
    debris('Glass', c, M, rng, 10, .9, 2.0, [M['steel'], M['hull']], (.04, .1))

    c = asset('C01_ENV_OUTPOST_FUEL_001', 'structure512', 'Stage 1-4: fuel tank cluster, one tank split and leaking flame'); rng = random.Random(5401)
    for k, (x, y, r, h) in enumerate(((-1.1, .3, .7, 2.0), (.4, .6, .6, 1.7), (1.3, -.3, .55, 1.4))):
        lathe(f'Tank_{k}', c, [(0, 0), (r, 0), (r, h), (r * .7, h + .25), (0, h + .3)], M['steel'] if k != 1 else M['steel_burnt'], seg=20, arc=TAU if k != 1 else TAU * .8).location = (x, y, 0)
        torus(f'TankBand_{k}', c, r + .02, .03, M['hazard'], loc=(x, y, h * .6), seg=20, rseg=4)
    tube('Pipe', c, [V(-1.1, .3, .3), V(-.2, .5, .3), V(.4, .6, .3), V(1.3, -.3, .3)], .06, M['iron'])
    block('Split', c, (.1, .4, 1.0), M['fire'], (.4, .0, 1.0), (0, 0, .3), rough=0)
    fx(c, 'fire', (.4, -.05, 1.2), 1.2); fx(c, 'smoke', (.4, .2, 2.4), 1.5)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 8, 1.4, 2.4, (.04, .1))

    c = asset('C01_ENV_OUTPOST_CRANE_001', 'structure512', 'Stage 1-4: toppled cargo crane'); rng = random.Random(5501)
    block('Base', c, (1.2, 1.2, .5), M['container'], (-1.8, .3, .25), bevel=.03)
    for k in range(6):
        x = -1.5 + k * .65
        for s in (-1, 1): tube(f'Chord_{k}{s}', c, [V(x, .3 + s * .18, .55 - k * .05), V(x + .65, .3 + s * .18, .5 - k * .05)], .035, M['hazard'])
        tube(f'Diag_{k}', c, [V(x, .12, .55 - k * .05), V(x + .65, .48, .5 - k * .05)], .025, M['steel'])
    tube('Hook', c, [V(2.4, .3, .25), V(2.6, -.3, .1)], .02, M['steel']); slab('Load', c, M['container_b'], (2.4, -.8, .3), (1.0, .6, .6), (0, 0, .3), seed=5510)
    fx(c, 'spark', (-1.5, .3, .6), .6)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 8, 1.2, 2.6, (.04, .1))

    c = asset('C01_ENV_OUTPOST_CONTAINERS_001', 'structure512', 'Stage 1-4: stacked cargo containers, the top one crushed'); rng = random.Random(5601)
    for k, (x, y, z, m, rot) in enumerate(((-.8, 0, 0, 'container', 0), (.9, .1, 0, 'container_b', .05), (0, 0, .9, 'container', -.08))):
        block(f'Box_{k}', c, (1.8, 1.0, .9), M[m], (x, y, z + .45), (0, 0, rot), bevel=.03)
        for i in range(5): block(f'Rib_{k}{i}', c, (.04, 1.02, .86), M['iron'], (x - .8 + i * .4, y, z + .45), (0, 0, rot), rough=0)
    block('Crush', c, (1.9, 1.05, .35), M['steel_burnt'], (0, 0, 1.75), (.2, .1, 0), bevel=.03)
    fx(c, 'smoke', (0, 0, 2.0), .9)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 6, 1.3, 2.2, (.04, .1))

    c = asset('C01_ENV_OUTPOST_RADAR_001', 'structure512', 'Stage 1-4: tracking radar, dish cracked'); rng = random.Random(5701)
    block('Plinth', c, (1.4, 1.4, .5), M['basalt'], (0, 0, .25), rough=.03, seed=1)
    lathe('Yoke', c, [(0, .5), (.35, .5), (.25, 1.4), (0, 1.4)], M['steel'], seg=10, smooth=False)
    o = lathe('Dish', c, [(0, 0), (1.3, .45), (1.35, .5), (0, .1)], M['hull'], seg=32, arc=TAU * .85); o.location = (0, 0, 1.5); o.rotation_euler = (1.0, 0, .3)
    tube('Feed', c, [V(0, 0, 1.5), V(0, -.5, 2.3)], .03, M['steel'])
    fx(c, 'spark', (.3, -.3, 1.6), .5); fx(c, 'light', (0, -.5, 2.3), .4); sphere('Tip', c, .06, M['warn'], (0, -.5, 2.32), 10, 6)
    scatter_rubble('Rubble', c, M['basalt_ash'], rng, 6, 1.0, 1.9, (.04, .09))

    c = asset('C01_ENV_OUTPOST_FENCE_001', 'structure512', 'Stage 1-4: broken security barrier (ground level)'); rng = random.Random(5801)
    for k in range(7):
        x = -2.4 + k * .8; tilt = 0 if k not in (3, 4) else 1.3 * (1 if k == 3 else -1)
        taper_tube(f'Post_{k}', c, [V(x, 0, 0), V(x + math.sin(tilt) * .7, 0, math.cos(tilt) * .7)], [.04, .035], M['steel'], 5, k)
        if k < 6 and k not in (2, 3, 4): block(f'Rail_{k}', c, (.8, .04, .08), M['hazard'], (x + .4, 0, .55), rough=0)

    c = asset('C01_ENV_OUTPOST_CRATER_003', 'structure512', 'Stage 1-4: crater with a burning fuel slick (ground level)'); rng = random.Random(5821)
    lathe('Bowl', c, [(0, .01), (.8, .02), (1.3, .08), (1.6, .14), (1.9, .02)], M['scorch'], seg=36)
    lathe('Slick', c, [(0, .025), (.9, .028), (.9, .03), (0, .032)], M['ember'], seg=20)
    for k in range(10):
        a = rng.uniform(0, TAU); d = rng.uniform(1.4, 2.2)
        rock(f'Thrown_{k}', c, M['basalt_ash'], (math.cos(a) * d, math.sin(a) * d * .85, 0), (rng.uniform(.06, .14),) * 2 + (.06,), 5821 + k)
    fx(c, 'fire', (0, 0, .1), 1.0); fx(c, 'smoke', (0, 0, .6), 1.0)

    c = asset('C01_ENV_OUTPOST_DEBRIS_002', 'structure512', 'Stage 1-4: cargo spill and hull plating (ground level)'); rng = random.Random(5841)
    debris('Plates', c, M, rng, 16, .2, 2.3, [M['hull'], M['steel_burnt'], M['container_b']], (.08, .22))
    for k in range(4): crate(f'Crate_{k}', c, M, (rng.uniform(-1.6, 1.6), rng.uniform(-1, 1), 0), rng.uniform(.25, .4), rng.uniform(0, 3), open_lid=k == 1)

    c = asset('C01_ENV_OUTPOST_GATHER_001', 'structure512', 'Stage 1-4: civilian waiting area, barriers, blankets and a lamp (ground level)'); rng = random.Random(5861)
    for k in range(4): block(f'Barrier_{k}', c, (.9, .2, .5), M['hazard'] if k % 2 else M['steel'], (-1.8 + k * 1.2, .9, .25), (0, 0, rng.uniform(-.1, .1)), bevel=.02)
    for k in range(5): block(f'Blanket_{k}', c, (.8, .6, .04), M['blanket'] if k % 2 else M['canvas'], (rng.uniform(-1.6, 1.6), rng.uniform(-.8, .3), .02), (0, 0, rng.uniform(0, 3)), rough=0)
    for k in range(3): crate(f'Bag_{k}', c, M, (rng.uniform(-1.6, 1.6), rng.uniform(-.6, .4), 0), .25, rng.uniform(0, 3), M['canvas_red'] if k else M['canvas'])
    lathe('LampPost', c, [(0, 0), (.06, 0), (.04, 1.2), (0, 1.2)], M['steel'], seg=6).location = (1.9, .6, 0); sphere('Lamp', c, .1, M['lamp'], (1.9, .6, 1.25), 10, 6)
    fx(c, 'light', (1.9, .6, 1.25), .5)

    c = asset('C01_ENV_OUTPOST_LIGHTS_001', 'structure512', 'Stage 1-4: runway lights in a line (ground level)')
    for k in range(6):
        x = -2.5 + k
        lathe(f'Base_{k}', c, [(0, 0), (.12, 0), (.1, .1), (0, .12)], M['steel'], seg=8).location = (x, 0, 0)
        sphere(f'L_{k}', c, .06, M['lamp'] if k != 3 else M['window_dark'], (x, 0, .14), 8, 6)
        if k != 3: fx(c, 'light', (x, 0, .14), .35)


# ============================================================================ frame fit and anchors
FIT = {'C01_ENV_OUTPOST_SHIP_001': 1.12, 'C01_ENV_OUTPOST_HALL_001': .9, 'C01_ENV_OUTPOST_HANGAR_001': .9, 'C01_ENV_OUTPOST_TOWER_001': .8,
       'C01_ENV_OUTPOST_TREE_001': .85, 'C01_ENV_OUTPOST_CONTROL_001': .78, 'C01_ENV_OUTPOST_HOUSE_003': .9, 'C01_ENV_OUTPOST_FUEL_001': .9}


def coll_objects(c):
    out = list(c.objects)
    for ch in c.children: out += coll_objects(ch)
    return out


def fit_and_anchor():
    for c in [c for c in bpy.data.collections if c.get('sb_asset_id')]:
        aid = c['sb_asset_id']; k = FIT.get(aid, 1.0); objs = coll_objects(c)
        for o in objs:
            if any(m and m.name.startswith(('C01_OP_Fire', 'C01_OP_Ember', 'C01_OP_Lamp', 'C01_OP_Warning', 'C01_OP_EngineCore', 'C01_OP_Thruster', 'C01_AD_Magma', 'C01_AD_AmberLight')) for m in getattr(o.data, 'materials', []) if m):
                o.visible_diffuse = False
            if o.parent is None and k != 1.0: o.location = o.location * k; o.scale = o.scale * k
        ortho = ORTHO[PROFILE[aid]]; e = math.radians(60); out = {}
        for o in objs:
            if not o.get('fx_kind'): continue
            p = o.matrix_world.translation if o.parent else o.location
            fxp, fyp = .5 + p.x / ortho, .64 - (p.y * math.sin(e) + p.z * math.cos(e)) / ortho
            out.setdefault(o['fx_kind'], []).append([round(fxp, 4), round(fyp, 4), round(float(o.get('fx_size', 1.0)) * k, 3)])
        ANCHORS[aid] = {'Profile': PROFILE[aid], **out}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    M = outpost_materials()
    gate(M); wall_run(M); watchtower(M); house_rubble(M); house_half(M); house_burning(M); hall(M); rover(M); hauler(M)
    generator(M); comms(M); tank(M); shrine(M); burning_tree(M); felled_tree(M); market(M); ground_pieces(M); ship(M); spaceport(M)
    bpy.context.view_layer.update()
    fit_and_anchor()
    out = BLENDER_ROOT / 'Environment' / 'Chapter01' / 'C01_ENV_OUTPOST_001.blend'
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    (PROJECT / 'tools' / 'outpost-anchors.json').write_text(json.dumps({'Note': 'Generated by ArtSource/Blender/Tools/procedural/fallen_outpost_structures.py: runtime anchors as sprite fractions (x right, y down) and effect size.', 'Assets': ANCHORS}, indent=1) + '\n', encoding='utf-8')
    print('SAVED', out, len(ANCHORS), 'assets')


main()
