"""Procedural source for the Prologue (tutorial) courtyard structures in the Emberfall Expanse.

    blender -b --factory-startup --python prologue_structures.py

Builds ArtSource/Blender/Environment/Chapter01/C01_ENV_PROLOGUE_001.blend holding three marked assets, rendered by
the BlenderPipeline exporter (same 60 degree orthographic camera, Emberfall lights, transparent film):

    C01_ENV_PROLOGUE_HOUSE_001       Warden and Astra's Celestial house: obsidian plinth, ivory walls, gold trim,
                                     indigo star roof with a small observatory turret, warm windows and lanterns.
    C01_ENV_PROLOGUE_GREENHOUSE_001  Astra's small greenhouse: obsidian round base, glass dome on gold ribs,
                                     violet Nebula Bloom flowers inside and in two planters outside.
    C01_ENV_PROLOGUE_MAGMA_001       a small magma pool in an obsidian rim (a non-buildable hazard of the courtyard).

Ground contact z = 0, footprint centred on the origin (pivot 0.5, 0.64). Materials and geometry helpers are shared
with astral_refinery.py, so the prologue reads as the same world. Nothing outside the .blend is written.
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
_src = (HERE / 'astral_refinery.py').read_text(encoding='utf-8')
_ns = {'__file__': str(HERE / 'astral_refinery.py'), '__name__': 'astral_refinery_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'astral_refinery.py'), 'exec'), _ns)   # helpers only, never its main()
NB, block, lathe, torus, tube, star, crystal, cluster, scatter_rubble = (_ns[k] for k in ('NB', 'block', 'lathe', 'torus', 'tube', 'star', 'crystal', 'cluster', 'scatter_rubble'))
mat_stone, mat_metal, mat_ivory, mat_magma, mat_crystal, mat_cloth = (_ns[k] for k in ('mat_stone', 'mat_metal', 'mat_ivory', 'mat_magma', 'mat_crystal', 'mat_cloth'))
TAU = math.tau
BLENDER_ROOT = Path(__file__).resolve().parents[2]


def materials():
    glass = NB('C01_Pro_Glass').bsdf((.78, .74, .95), .05, 0.0, None, coat=1.0, transmission=.92, ior=1.45)
    return dict(
        obsidian=NB('C01_Pro_Obsidian').bsdf((.008, .006, .012), .14, 0.0, None, coat=1.0),
        basalt=mat_stone('C01_Pro_Basalt', (.045, .036, .036), (.2, .17, .16), None, 0),
        ivory=mat_ivory('C01_Pro_Ivory', (.78, .72, .6), .4),
        ivory_dark=mat_ivory('C01_Pro_Ivory_Shade', (.55, .5, .42), .45),
        gold=mat_metal('C01_Pro_Gold', (.95, .68, .3), .26),
        roof=mat_stone('C01_Pro_Roof', (.08, .045, .18), (.2, .12, .36), None, 0, scale=9.0, crevice=.04, rough=.5),
        window=NB('C01_Pro_Window').bsdf((.9, .55, .2), .3, 0.0, None, (1.0, .62, .25), 6.0),
        lantern=NB('C01_Pro_Lantern').bsdf((1.0, .75, .4), .2, 0.0, None, (1.0, .7, .32), 9.0),
        door=mat_metal('C01_Pro_Door', (.22, .12, .06), .6, .2, .3),
        glass=glass,
        bloom=mat_crystal('C01_Pro_NebulaBloom', (.42, .16, .7), (.62, .3, 1.0), 2.2),
        bloom_core=NB('C01_Pro_BloomCore').bsdf((1.0, .85, .5), .3, 0.0, None, (1.0, .8, .45), 5.0),
        leaf=mat_cloth('C01_Pro_Leaf', (.06, .12, .1)),
        soil=mat_stone('C01_Pro_Soil', (.03, .02, .02), (.07, .05, .05), None, 0, scale=8.0),
        magma=mat_magma('C01_Pro_Magma', (1.0, .38, .05), strength=3.2),
        rubble=mat_stone('C01_Pro_Rubble', (.035, .03, .03), (.15, .13, .12), None, 0, scale=3.0),
        cloth=mat_cloth('C01_Pro_Banner', (.09, .035, .2)),
    )


def marked(asset_id, profile, desc, shadow=True):
    c = bpy.data.collections.new(asset_id); bpy.context.scene.collection.children.link(c)
    c['sb_asset_id'] = asset_id; c['sb_export'] = True; c['sb_profile'] = profile; c['sb_shadow'] = shadow
    c['sb_category'] = 'ENV'; c['sb_description'] = desc
    return c


def hip_roof(name, coll, w, d, h, mat, z):
    """Four-sided roof with a short ridge (eaves overhang the walls)."""
    import bmesh
    bm = bmesh.new()
    r = w * .18
    v = [bm.verts.new(p) for p in ((-w / 2, -d / 2, z), (w / 2, -d / 2, z), (w / 2, d / 2, z), (-w / 2, d / 2, z), (-r, 0, z + h), (r, 0, z + h))]
    for f in ((0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (3, 2, 1, 0)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _ns['obj'](name, coll, bm, mat)


def house(M):
    c = marked('C01_ENV_PROLOGUE_HOUSE_001', 'structure1024', "Prologue: Warden and Astra's Celestial house (ivory, gold, obsidian base, warm light)", shadow=False)   # its 16 m catcher shadow reaches the 12.8 m frame corners; the map draws a contact shadow
    W, D, H = 6.2, 3.4, 2.5
    # obsidian plinth with a gold inlay and front steps
    block('Plinth', c, (W + 1.2, D + 1.4, .32), M['obsidian'], (0, .1, .16), bevel=.06)
    block('PlinthInlay', c, (W + 1.25, D + 1.45, .05), M['gold'], (0, .1, .2), bevel=.01)   # a band round the plinth sides
    for i in range(3):
        block(f'Step_{i}', c, (1.6 - i * .25, .32, .1 + i * .1), M['obsidian'], (0, -D / 2 - .9 + i * .22, .05 + i * .05), bevel=.02)
    # ivory walls, pilasters and gold cornice
    block('Walls', c, (W, D, H), M['ivory'], (0, .25, .32 + H / 2), bevel=.04)
    for x in (-W / 2, -W / 6, W / 6, W / 2):
        block(f'Pilaster_{x:.2f}', c, (.26, .26, H + .1), M['ivory_dark'], (x, -D / 2 + .25, .32 + H / 2), bevel=.03)
    block('Cornice', c, (W + .3, D + .3, .16), M['gold'], (0, .25, .32 + H + .06), bevel=.03)
    # warm windows (front) and an arched door with a star above
    for x in (-W / 3, W / 3):
        block(f'Window_{x:.1f}', c, (.8, .06, .78), M['window'], (x, -D / 2 + .22, .32 + H * .55), bevel=.01)
        block(f'WindowFrame_{x:.1f}', c, (.96, .05, .94), M['gold'], (x, -D / 2 + .2, .32 + H * .55), bevel=.01)
        block(f'Sill_{x:.1f}', c, (1.0, .18, .07), M['gold'], (x, -D / 2 + .12, .32 + H * .55 - .5), bevel=.01)
    block('Door', c, (.9, .06, 1.35), M['door'], (0, -D / 2 + .22, .32 + .68), bevel=.02)
    block('DoorGlow', c, (.55, .04, .5), M['window'], (0, -D / 2 + .19, .32 + 1.05), bevel=.01)
    torus('DoorArch', c, .5, .05, M['gold'], a0=0, arc=math.pi, loc=(0, -D / 2 + .19, .32 + 1.35), rot=(math.pi / 2, 0, 0), rseg=8)
    star('DoorStar', c, .22, .07, M['gold'], 4, .05, (0, -D / 2 + .16, .32 + H - .15), (math.pi / 2, 0, 0))
    # indigo roof with gold ridge stars and a small observatory turret
    hip_roof('Roof', c, W + .4, D + .5, 1.05, M['roof'], .32 + H + .14)
    for k, (sx, sy, w, d) in enumerate(((0, -(D + .5) / 2 + .25, W + .44, .07), (0, (D + .5) / 2 + .25, W + .44, .07), (-(W + .4) / 2, .25, .07, D + .54), ((W + .4) / 2, .25, .07, D + .54))):
        block(f'Eave_{k}', c, (w, d, .08), M['gold'], (sx, sy, .32 + H + .16), bevel=.01)
    block('RoofRidge', c, ((W + .4) * .36, .12, .1), M['gold'], (0, .25, .32 + H + .14 + 1.05), bevel=.02)
    for i, x in enumerate((-(W + .4) * .18, (W + .4) * .18)):
        star(f'RidgeStar_{i}', c, .2, .06, M['gold'], 4, .05, (x, .25, .32 + H + 1.42), (math.pi / 2, 0, 0))
    tx, ty = W / 2 - .9, D / 2
    lathe('Turret', c, [(0, 0), (.72, 0), (.72, 1.6), (.8, 1.62), (.8, 1.72), (0, 1.72)], M['ivory'], seg=32).location = (tx, ty, .32 + H * .4)
    lathe('TurretDome', c, [(0, 0), (.82, 0), (.78, .25), (.62, .55), (.36, .78), (0, .86)], M['gold'], seg=32).location = (tx, ty, .32 + H * .4 + 1.72)
    block('TurretSlit', c, (.18, .05, .5), M['window'], (tx, ty - .72, .32 + H * .4 + 1.1), bevel=.01)
    tube('Telescope', c, [Vector((tx + .1, ty - .2, .32 + H * .4 + 2.3)), Vector((tx + .75, ty - .55, .32 + H * .4 + 2.75))], .09, M['gold'])
    star('TurretStar', c, .26, .08, M['gold'], 4, .06, (tx, ty, .32 + H * .4 + 2.75), (math.pi / 2, 0, 0))
    # lanterns either side of the steps, a banner with a gold star
    for sx in (-1, 1):
        x = sx * 1.25
        lathe(f'LanternPost{sx}', c, [(0, 0), (.11, 0), (.06, .1), (.05, .9), (0, .9)], M['obsidian'], seg=12).location = (x, -D / 2 - .85, 0)
        lathe(f'LanternCage{sx}', c, [(0, 0), (.13, .02), (.13, .26), (0, .3)], M['gold'], seg=8).location = (x, -D / 2 - .85, .9)
        o = lathe(f'Lantern{sx}', c, [(0, 0), (.09, .03), (.09, .22), (0, .25)], M['lantern'], seg=12); o.location = (x, -D / 2 - .85, .92)
    _ns['banner']('Banner', c, {'gold': M['gold'], 'cloth': M['cloth'], 'iron': M['obsidian']}, -W / 2 - .45, -D / 2 - .2, h=1.9, seed=8)
    # a few stepping stones and tool crates by the side wall (Warden is a technician)
    for i, (x, y) in enumerate(((-W / 2 - .2, D / 2 + .7), (-W / 2 + .5, D / 2 + .85))):
        block(f'Crate_{i}', c, (.5, .4, .38), M['door'], (x, y, .19), (0, 0, .2 * i), bevel=.02)
        block(f'CrateBand_{i}', c, (.52, .42, .05), M['gold'], (x, y, .3), (0, 0, .2 * i), bevel=.01)


def nebula_bloom(prefix, coll, M, loc, scale=1.0, rng=None):
    rng = rng or random.Random(1)
    x0, y0, z0 = loc
    lathe(prefix + 'Stem', coll, [(0, 0), (.03 * scale, 0), (.02 * scale, .32 * scale), (0, .32 * scale)], M['leaf'], seg=6).location = (x0, y0, z0)
    for k in range(6):
        a = TAU * k / 6 + rng.uniform(-.15, .15)
        o = lathe(prefix + f'Petal{k}', coll, [(0, 0), (.05 * scale, .02 * scale), (.06 * scale, .14 * scale), (0, .2 * scale)], M['bloom'], seg=6)
        o.location = (x0 + math.cos(a) * .05 * scale, y0 + math.sin(a) * .05 * scale, z0 + .3 * scale)
        o.rotation_euler = (math.cos(a + math.pi / 2) * .9, math.sin(a + math.pi / 2) * -.9, 0)
    _ns['sphere'](prefix + 'Core', coll, .045 * scale, M['bloom_core'], (x0, y0, z0 + .34 * scale), seg=10, ring=6)


def greenhouse(M):
    c = marked('C01_ENV_PROLOGUE_GREENHOUSE_001', 'structure512', "Prologue: Astra's small greenhouse with Nebula Bloom flowers")
    R = 1.45
    lathe('Base', c, [(0, 0), (R + .25, 0), (R + .25, .22), (R + .1, .26), (0, .26)], M['obsidian'], seg=40)
    torus('BaseInlay', c, R + .17, .025, M['gold'], loc=(0, 0, .24), rseg=6)
    lathe('Soil', c, [(0, 0), (R - .05, 0), (R - .05, .06), (0, .08)], M['soil'], seg=40).location = (0, 0, .26)
    # glass dome on gold ribs
    prof = [(R * math.cos(t), R * .95 * math.sin(t)) for t in [i * math.pi / 2 / 12 for i in range(13)]]
    lathe('Dome', c, prof, M['glass'], seg=40).location = (0, 0, .26)
    for k in range(8):
        torus(f'Rib_{k}', c, R + .01, .03, M['gold'], a0=0, arc=math.pi, loc=(0, 0, .26), rot=(math.pi / 2, 0, TAU * k / 16), rseg=6, flat=.95)
    torus('Girdle', c, R * .72, .03, M['gold'], loc=(0, 0, .26 + R * .66), rseg=6)
    star('Finial', c, .22, .06, M['gold'], 4, .05, (0, 0, .26 + R * .95 + .22), (math.pi / 2, 0, 0))
    block('DoorFrame', c, (.62, .06, 1.0), M['gold'], (0, -R + .02, .26 + .5), bevel=.01)
    rng = random.Random(17)
    for i in range(9):
        a = rng.uniform(0, TAU); r = rng.uniform(.15, R - .35)
        nebula_bloom(f'In{i}_', c, M, (math.cos(a) * r, math.sin(a) * r, .3), rng.uniform(1.6, 2.2), rng)
    # two planters of Nebula Bloom outside the door
    for sx in (-1, 1):
        x, y = sx * 1.05, -R - .45
        block(f'Planter{sx}', c, (.7, .42, .3), M['obsidian'], (x, y, .15), bevel=.03)
        block(f'PlanterRim{sx}', c, (.74, .46, .04), M['gold'], (x, y, .3), bevel=.01)
        for j in range(3):
            nebula_bloom(f'Out{sx}{j}_', c, M, (x - .2 + j * .2, y + rng.uniform(-.06, .06), .3), 1.5, rng)


def magma_pool(M):
    c = marked('C01_ENV_PROLOGUE_MAGMA_001', 'structure512', 'Prologue: small magma pool in an obsidian rim (non-buildable hazard)')
    rng = random.Random(23)
    n = 14
    ring = [(1.05 + rng.uniform(-.12, .12)) for _ in range(n)]
    for k in range(n):
        a = TAU * k / n; r = ring[k]
        block(f'Rim_{k}', c, (.5, .42, .3 + rng.uniform(0, .12)), M['obsidian'], (math.cos(a) * r, math.sin(a) * r * .8, .1), (rng.uniform(-.2, .2), rng.uniform(-.2, .2), a), bevel=.05, rough=.02, seed=k)
    o = lathe('Magma', c, [(0, 0), (1.0, 0), (1.0, .05), (0, .07)], M['magma'], seg=40); o.location = (0, 0, .02); o.scale = (1, .8, 1)
    for k in range(5):
        a = rng.uniform(0, TAU); r = rng.uniform(.2, .7)
        block(f'Crust_{k}', c, (.22, .18, .05), M['basalt'], (math.cos(a) * r, math.sin(a) * r * .8, .08), (0, 0, a), bevel=.02, rough=.02, seed=40 + k)
    scatter_rubble('Rubble', c, M['rubble'], rng, 12, 1.25, 1.7, (.05, .12))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    M = materials()
    house(M); greenhouse(M); magma_pool(M)
    out = BLENDER_ROOT / 'Environment' / 'Chapter01' / 'C01_ENV_PROLOGUE_001.blend'
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out)


main()
