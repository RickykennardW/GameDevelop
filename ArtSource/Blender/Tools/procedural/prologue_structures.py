"""Procedural source for the Prologue (tutorial) courtyard structures in the Emberfall Expanse.

    blender -b --factory-startup --python prologue_structures.py

Builds ArtSource/Blender/Environment/Chapter01/C01_ENV_PROLOGUE_001.blend holding three marked assets, rendered by
the BlenderPipeline exporter (same 60 degree orthographic camera, Emberfall lights, transparent film):

    C01_ENV_PROLOGUE_HOUSE_001       Warden and Astra's Celestial house: obsidian plinth, ivory walls, gold trim,
                                     indigo star roof with a small observatory turret, warm windows and lanterns.
    C01_ENV_PROLOGUE_GREENHOUSE_001  Astra's small greenhouse: obsidian round base, glass dome on gold ribs,
                                     violet Nebula Bloom flowers inside and in two planters outside.
    C01_ENV_PROLOGUE_MAGMA_001       a small magma pool in an obsidian rim (a non-buildable hazard of the courtyard).
    C01_ENV_PROLOGUE_CAVE_001        Training Spawn: a large basalt mound with a cave mouth the road runs out of (faces +X).
    C01_ENV_PROLOGUE_FLAG_001        Training Finish: a navy/gold checkered flag on a small basalt foundation.
    C01_ENV_PROLOGUE_DEADTREE_001/002  large and medium charred dead trees with ember-lit cracks.
    C01_ENV_PROLOGUE_STUMP_001       charred stump with dead roots.
    C01_ENV_PROLOGUE_BOULDER_001/002 a massive lava-cracked boulder; a group of medium volcanic rocks.
    C01_ENV_PROLOGUE_OBSIDIAN_001    obsidian crystal formation with amber cores.
    C01_ENV_PROLOGUE_BASALT_001      jagged basalt column outcrop.
    C01_ENV_PROLOGUE_ARCH_001        ruined ancient stone arch.
    C01_ENV_PROLOGUE_PILLARS_001     collapsed volcanic pillars (one broken standing, drums fallen).
    C01_ENV_PROLOGUE_MONUMENT_001    broken ancient obelisk monument with a gold star glyph.
    C01_ENV_PROLOGUE_WALL_001        small ruined wall with fallen blocks.
    C01_ENV_PROLOGUE_SPIKES_001      jagged basalt rock spikes.

Ground contact z = 0, footprint centred on the origin (pivot 0.5, 0.64). Materials and geometry helpers are shared
with astral_refinery.py, so the prologue reads as the same world. Nothing outside the .blend is written.
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, noise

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


def magma_pool(M, asset='C01_ENV_PROLOGUE_MAGMA_001', seed=23, sx=1.0, sy=.8, desc='Prologue: small magma pool in an obsidian rim (non-buildable hazard)', lobe=None):
    """sx, sy: pool radii; lobe=(x, y, r) adds a second, overlapping pool (kidney-shaped variants)."""
    c = marked(asset, 'structure512', desc)
    rng = random.Random(seed)
    n = 14
    ring = [(1.05 + rng.uniform(-.12, .12)) for _ in range(n)]
    for k in range(n):
        a = TAU * k / n; r = ring[k]
        block(f'Rim_{k}', c, (.5, .42, .3 + rng.uniform(0, .12)), M['obsidian'], (math.cos(a) * r * sx, math.sin(a) * r * sy, .1), (rng.uniform(-.2, .2), rng.uniform(-.2, .2), a), bevel=.05, rough=.02, seed=k)
    o = lathe('Magma', c, [(0, 0), (1.0, 0), (1.0, .05), (0, .07)], M['magma'], seg=40); o.location = (0, 0, .02); o.scale = (sx, sy, 1)
    if lobe:
        lx, ly, lr = lobe
        for k in range(10):
            a = TAU * k / 10; r = lr + .05 + rng.uniform(-.08, .08)
            if math.hypot(lx + math.cos(a) * r, ly + math.sin(a) * r * .8) < 1.0: continue   # rim only where the lobe leaves the main pool
            block(f'LobeRim_{k}', c, (.45, .38, .28 + rng.uniform(0, .1)), M['obsidian'], (lx + math.cos(a) * r, ly + math.sin(a) * r * .8, .1), (0, 0, a), bevel=.05, rough=.02, seed=50 + k)
        o = lathe('MagmaLobe', c, [(0, 0), (1.0, 0), (1.0, .05), (0, .07)], M['magma'], seg=32); o.location = (lx, ly, .025); o.scale = (lr, lr * .8, 1)
    for k in range(5):
        a = rng.uniform(0, TAU); r = rng.uniform(.2, .7)
        block(f'Crust_{k}', c, (.22, .18, .05), M['basalt'], (math.cos(a) * r, math.sin(a) * r * .8, .08), (0, 0, a), bevel=.02, rough=.02, seed=40 + k)
    scatter_rubble('Rubble', c, M['rubble'], rng, 12, 1.25, 1.7, (.05, .12))


# ============================================================================ volcanic set dressing (tutorial map overhaul)
def volcanic_materials(M):
    """Chapter 1 (Emberfall Expanse) art direction, shared with the other C01 assets (Astral Refinery): volcanic
    basalt, obsidian, restrained lava fractures and gold veins; the exporter adds the C01 lights and purple ambience."""
    M = dict(M); E = _ns['emberfall_materials']()
    M['lavarock'] = mat_stone('C01_Pro_LavaRock', (.025, .02, .02), (.11, .09, .085), (1.0, .32, .05), 3.0, scale=4.2, crevice=.022)
    M['basalt'] = mat_stone('C01_Pro_BasaltRough', (.03, .025, .025), (.13, .11, .105), None, 0, scale=4.5, crevice=.02)
    M['goldvein'] = mat_stone('C01_Pro_GoldVein', (.028, .022, .022), (.12, .1, .095), (1.0, .7, .3), 1.6, scale=3.4, crevice=.018)   # gold-veined basalt
    M['charred'] = mat_stone('C01_Pro_Charred', (.03, .022, .018), (.11, .085, .07), (1.0, .36, .06), 2.0, scale=5.0, crevice=.03, rough=.9)
    M['ruinstone'] = E['basalt_cold']          # dressed C01 masonry (the Refinery's weathered basalt)
    M['gold'] = E['gold_tarnished']            # old gold of the ruins
    M['obsidian'] = E['obsidian']
    M['amber'] = E['amber_hot']
    M['cavedark'] = NB('C01_Pro_CaveDark').bsdf((.002, .0015, .0015), .9, 0.0, None)
    M['caveglow'] = NB('C01_Pro_CaveGlow').bsdf((.3, .08, .01), .8, 0.0, None, (1.0, .36, .06), 7.0)
    M['amber'] = mat_crystal('C01_Pro_Amber', (.55, .2, .03), (1.0, .4, .06), 1.6)
    M['navy'] = mat_cloth('C01_Pro_FlagNavy', (.012, .016, .06))
    M['flaggold'] = mat_cloth('C01_Pro_FlagGold', (.85, .58, .2))
    M['purple'] = mat_cloth('C01_Pro_FlagPurple', (.16, .05, .3))
    return M


def rock(name, coll, mat, loc, size, seed, rough=.32, sub=3, sink=.18, rot=0.0):
    """Noise-displaced icosphere: natural volcanic rock. size = (x, y, z) half extents in metres."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    off = Vector((seed * 3.7, seed * 1.3, seed * 2.1))
    for v in bm.verts:
        p = v.co * 1.4 + off
        v.co *= 1 + noise.noise(p) * rough + noise.noise(p * 2.6) * rough * .5 + noise.noise(p * 6.3) * rough * .22 - abs(noise.noise(p * 4.1)) * rough * .35
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
        if v.co.z < -size[2] * sink: v.co.z = -size[2] * sink
    o = _ns['obj'](name, coll, bm, mat, smooth=True)
    o.location = (loc[0], loc[1], loc[2] + size[2] * sink); o.rotation_euler = (0, 0, rot)
    return o


def taper_tube(name, coll, pts, radii, mat, sides=8, seed=0):
    """Tapered, slightly gnarled tube through pts (branch / trunk / root)."""
    import bmesh
    bm = bmesh.new(); rings = []
    for i, (p, r) in enumerate(zip(pts, radii)):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.orthogonal().normalized(); b = t.cross(a).normalized(); ring = []
        for k in range(sides):
            ang = TAU * k / sides; rr = r * (1 + .18 * noise.noise(Vector((i * .7, k * .9, seed))))
            ring.append(bm.verts.new(p + (a * math.cos(ang) + b * math.sin(ang)) * rr))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for k in range(sides): bm.faces.new((A[k], A[(k + 1) % sides], B[(k + 1) % sides], B[k]))
    bm.faces.new(list(reversed(rings[0]))); tip = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1] * 2)
    for k in range(sides): bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _ns['obj'](name, coll, bm, mat, smooth=True)


def limb(prefix, coll, M, rng, start, direction, length, r0, depth, out, n=6, jitter=.28):
    pts, radii = [Vector(start)], [r0]
    d = Vector(direction).normalized(); p = Vector(start)
    for i in range(1, n + 1):
        d = (d + Vector((rng.uniform(-jitter, jitter), rng.uniform(-jitter, jitter), rng.uniform(-.1, .14)))).normalized()
        p = p + d * length / n; pts.append(p.copy()); radii.append(r0 * (1 - i / n * .78))
    taper_tube(f'{prefix}', coll, pts, radii, M['charred'], 8 if depth < 2 else 6, rng.random() * 50)
    out.append((pts, radii))
    if depth <= 0: return
    for k in range(rng.randint(2, 4) if depth > 1 else rng.randint(2, 3)):
        i = rng.randint(max(2, n // 3), n - 1)
        a = rng.uniform(0, TAU); side = Vector((math.cos(a), math.sin(a), 0))
        nd = (d * .5 + side * .85 + Vector((0, 0, rng.uniform(.2, .6)))).normalized()
        limb(f'{prefix}_{k}', coll, M, rng, pts[i], nd, length * rng.uniform(.42, .6), radii[i] * .68, depth - 1, out, max(3, n - 1), .3)


def dead_tree(asset, M, seed, height, girth, desc):
    c = marked(asset, 'structure512', desc)
    rng = random.Random(seed); out = []
    limb('Trunk', c, M, rng, (0, 0, -.05), (rng.uniform(-.05, .05), rng.uniform(-.04, .04), 1), height, girth, 3, out, 7, .1)
    lathe('Flare', c, [(0, 0), (girth * 1.7, 0), (girth * 1.25, .12), (girth * 1.0, .35), (girth * .9, .6), (0, .6)], M['charred'], seg=10)
    for k in range(6):   # dead roots gripping the basalt, curling into the ground
        a = TAU * k / 6 + rng.uniform(-.3, .3); L = rng.uniform(.8, 1.3) * (girth / .34)
        pts = [Vector((math.cos(a) * girth * .6, math.sin(a) * girth * .6, .22))]
        for i in range(1, 5):
            b = a + rng.uniform(-.25, .25) * i / 4; r = girth * .6 + L * i / 4
            pts.append(Vector((math.cos(b) * r, math.sin(b) * r, max(-.04, .22 - i * .075))))
        taper_tube(f'Root_{k}', c, pts, [girth * .42, girth * .3, girth * .2, girth * .12, girth * .06], M['charred'], 6, k)
    for k in range(4):
        a = rng.uniform(0, TAU); r = rng.uniform(girth + .4, girth + 1.0)
        rock(f'Base_{k}', c, M['basalt'], (math.cos(a) * r, math.sin(a) * r * .8, 0), (rng.uniform(.12, .22),) * 2 + (rng.uniform(.08, .14),), k + seed)
    scatter_rubble('Ash', c, M['rubble'], rng, 8, girth + .3, girth + 1.3, (.04, .1))


def stump(M, asset='C01_ENV_PROLOGUE_STUMP_001', seed=61, log=False):
    """log=True: variant B, a stump beside its own fallen, broken trunk."""
    c = marked(asset, 'structure512', 'Prologue: charred stump beside its fallen trunk' if log else 'Prologue: charred tree stump with dead roots')
    rng = random.Random(seed); out = []
    if log:
        pts = [Vector((.55, -.1, .2)), Vector((1.2, -.35, .24)), Vector((1.9, -.55, .22)), Vector((2.4, -.8, .18))]
        taper_tube('Log', c, pts, [.36, .32, .26, .2], M['charred'], 9, 3)
        rock('LogEnd', c, M['charred'], (2.45, -.82, 0), (.22, .22, .2), 9, .5)
        for k in range(2):
            limb(f'LogSnag_{k}', c, M, rng, pts[k + 1], (rng.uniform(-.3, .3), rng.uniform(-.8, .8), 1), .6, .07, 0, out, 3)
    limb('Stump', c, M, rng, (0, 0, -.05), (0, 0, 1), .85, .5, 0, out, 3, .05)
    lathe('Flare', c, [(0, 0), (.85, 0), (.62, .12), (.52, .32), (.48, .5), (0, .5)], M['charred'], seg=10)
    rock('Top', c, M['charred'], (0, 0, .62), (.42, .42, .16), 13, .5)
    for k in range(5):
        a = TAU * k / 5 + rng.uniform(-.25, .25); L = rng.uniform(.45, .8)
        pts = [Vector((math.cos(a) * .45, math.sin(a) * .45, .18))]
        for i in range(1, 4):
            b = a + rng.uniform(-.3, .3) * i / 3
            pts.append(Vector((math.cos(b) * (.45 + L * i / 3), math.sin(b) * (.45 + L * i / 3), max(-.05, .18 - i * .08))))
        taper_tube(f'Root_{k}', c, pts, [.16, .11, .07, .04], M['charred'], 6, k)
    for k in range(3):
        limb(f'Snag_{k}', c, M, rng, (rng.uniform(-.15, .15), rng.uniform(-.1, .1), .65), (rng.uniform(-.6, .6), rng.uniform(-.3, .3), 1), rng.uniform(.25, .5), .1, 0, out, 3)
    scatter_rubble('Ash', c, M['rubble'], rng, 6, .7, 1.4, (.04, .09))


def boulder_large(M, asset='C01_ENV_PROLOGUE_BOULDER_001', seed=71, split=False):
    """split=True: a tall boulder cracked in two, the halves leaning apart over a glowing seam (variant B)."""
    c = marked(asset, 'structure512', 'Prologue: split volcanic boulder with a lava seam' if split else 'Prologue: massive lava-cracked volcanic boulder')
    rng = random.Random(seed)
    if split:
        a = rock('HalfW', c, M['lavarock'], (-.62, .05, 0), (.85, 1.05, 1.55), 4, .26, 4); a.rotation_euler = (0, -.16, .1)
        b = rock('HalfE', c, M['goldvein'], (.62, -.05, 0), (.8, 1.0, 1.35), 5, .26, 4); b.rotation_euler = (0, .2, -.08)
        _ns['sphere']('Seam', c, .32, M['caveglow'], (0, 0, .12), seg=16, ring=8, squash=.3)
        rock('Foot', c, M['basalt'], (.2, 1.1, 0), (.6, .45, .45), 17, .3)
    else:
        rock('Main', c, M['lavarock'], (0, 0, 0), (1.55, 1.25, 1.25), 3, .3, 4)
        rock('Side', c, M['goldvein'], (1.25, -.45, 0), (.7, .6, .55), 9, .32)
        rock('Back', c, M['basalt'], (-1.1, .7, 0), (.75, .6, .7), 14, .3)
    for k in range(3): rock(f'Chip_{k}', c, M['basalt'], (rng.uniform(-1.6, 1.8), rng.uniform(-1.4, -1.0), 0), (.18, .15, .13), 20 + k)
    scatter_rubble('Rubble', c, M['rubble'], rng, 10, 1.6, 2.2, (.05, .12))


def boulder_group(M):
    c = marked('C01_ENV_PROLOGUE_BOULDER_002', 'structure512', 'Prologue: group of medium volcanic rocks')
    rng = random.Random(83)
    for k, (x, y, s) in enumerate(((-.55, .1, .75), (.6, .25, .6), (.05, -.55, .45), (1.1, -.5, .3))):
        rock(f'Rock_{k}', c, M['lavarock'] if k % 2 == 0 else M['goldvein'], (x, y, 0), (s, s * .85, s * .8), 30 + k * 7, .3)
    scatter_rubble('Rubble', c, M['rubble'], rng, 9, 1.0, 1.8, (.04, .1))


def obsidian(M):
    c = marked('C01_ENV_PROLOGUE_OBSIDIAN_001', 'structure512', 'Prologue: obsidian crystal formation with amber cores')
    rng = random.Random(91)
    rock('Bed', c, M['goldvein'], (0, 0, 0), (1.3, 1.05, .32), 41, .25)
    glass = NB('C01_Pro_ObsidianGlass').bsdf((.012, .01, .02), .06, 0.0, None, coat=1.0)
    for k in range(11):   # tall glassy blades leaning out of the bed
        a = rng.uniform(0, TAU); r = rng.uniform(0, .75) if k else 0
        crystal(f'Blade_{k}', c, Vector((math.cos(a) * r, math.sin(a) * r * .8, .15)), (math.cos(a) * .4 * r + rng.uniform(-.1, .1), math.sin(a) * .3 * r, 1),
                (2.6 if not k else rng.uniform(.9, 2.0)) * (1.15 - r * .45), .3 if not k else rng.uniform(.14, .24), glass, 6, rng)
    for k in range(3):
        a = rng.uniform(0, TAU)
        crystal(f'Amber_{k}', c, Vector((math.cos(a) * .55, math.sin(a) * .45 - .2, .15)), (math.cos(a) * .5, math.sin(a) * .3, 1), rng.uniform(.5, .8), .1, M['amber'], 5, rng)
    scatter_rubble('Glass', c, M['obsidian'], rng, 8, 1.1, 1.7, (.04, .09))


def basalt_columns(M, asset='C01_ENV_PROLOGUE_BASALT_001', seed=101, ex=1.6, ey=1.2, peak=2.6, desc='Prologue: jagged basalt column outcrop'):
    """ex, ey: outcrop half extents; peak: tallest column (variant B is a long, low stepped ridge)."""
    c = marked(asset, 'structure512', desc)
    rng = random.Random(seed)
    cells = []
    for q in range(-5, 6):
        for r in range(-3, 4):
            x = (q + r * .5) * .46; y = r * .4
            if math.hypot(x / ex, y / ey) > 1: continue
            cells.append((x, y))
    for k, (x, y) in enumerate(cells):
        h = (peak - math.hypot(x * (1.6 / ex), y - .9) * 1.05) * rng.uniform(.75, 1.1) + (y + 1.2) * .35
        h = max(.35, h)
        o = lathe(f'Column_{k}', c, [(0, 0), (.25, 0), (.25, h), (.2, h + .05), (0, h + .08)], M['lavarock'] if k % 3 == 0 else M['goldvein'] if k % 5 == 1 else M['basalt'], seg=6, smooth=False)
        o.location = (x + rng.uniform(-.02, .02), y, -.05); o.rotation_euler = (rng.uniform(-.05, .05), rng.uniform(-.05, .05), rng.uniform(-.08, .08))
    for k in range(4):
        o = lathe(f'Fallen_{k}', c, [(0, 0), (.22, 0), (.22, .9), (0, .9)], M['basalt'], seg=6, smooth=False)
        o.location = (rng.uniform(-1.4, 1.4), rng.uniform(-1.4, -1.0), .2); o.rotation_euler = (math.pi / 2 + rng.uniform(-.2, .2), 0, rng.uniform(0, math.pi))
    scatter_rubble('Rubble', c, M['rubble'], rng, 10, 1.4, 2.0, (.05, .12))


def ruin_arch(M):
    c = marked('C01_ENV_PROLOGUE_ARCH_001', 'structure512', 'Prologue: ruined ancient stone arch')
    rng = random.Random(113); span = 1.25
    for sx in (-1, 1):
        block(f'Footing{sx}', c, (.75, .75, .25), M['obsidian'], (sx * span, 0, .12), bevel=.03)
        z = .25
        for i in range(5 if sx < 0 else 4):
            hgt = .42
            block(f'Stone{sx}_{i}', c, (.58 - i * .02, .58 - i * .02, hgt - .02), M['ruinstone'], (sx * span + rng.uniform(-.02, .02), 0, z + hgt / 2), (0, 0, rng.uniform(-.06, .06)), rough=.025, seed=i + sx * 9, sub=2)
            z += hgt
        if sx < 0: block('Band', c, (.62, .62, .06), M['gold'], (sx * span, 0, z - .2), bevel=.01)
    zc = .25 + 5 * .42; n = 9
    for i in range(n):
        if i in (5, 6, 7, 8): continue   # the right half of the arch has fallen
        a = math.pi - math.pi * (i + .5) / n
        block(f'Voussoir_{i}', c, (.34, .5, .32), M['ruinstone'], (span * math.cos(a), 0, zc + span * .7 * math.sin(a)), (0, -(a - math.pi / 2), 0), rough=.02, seed=i * 5, sub=1)
    star('Glyph', c, .2, .06, M['gold'], 4, .04, (-span, -.3, 1.2), (math.pi / 2, 0, 0))
    for k in range(4):   # the fallen voussoirs
        block(f'Fallen_{k}', c, (.34, .5, .3), M['ruinstone'], (rng.uniform(.4, 1.9), rng.uniform(-1.1, -.4), .14), (rng.uniform(-.4, .4), rng.uniform(-.5, .5), rng.uniform(0, 3)), rough=.03, seed=40 + k, sub=1)
    scatter_rubble('Rubble', c, M['rubble'], rng, 12, 1.2, 2.2, (.05, .13))


def pillars(M):
    c = marked('C01_ENV_PROLOGUE_PILLARS_001', 'structure512', 'Prologue: collapsed volcanic pillars')
    rng = random.Random(127)
    block('Plinth', c, (2.6, 1.3, .22), M['obsidian'], (0, .2, .11), bevel=.03)
    z = .22
    for i in range(4):
        o = lathe(f'Drum_{i}', c, [(0, 0), (.36, 0), (.36, .42), (0, .42)], M['ruinstone'], seg=20); o.location = (-.7, .2, z); o.rotation_euler = (0, 0, rng.uniform(0, 1)); z += .43
    rock('Break', c, M['ruinstone'], (-.7, .2, z - .1), (.34, .34, .22), 7, .45)
    o = lathe('Stub', c, [(0, 0), (.36, 0), (.36, .5), (0, .5)], M['ruinstone'], seg=20); o.location = (.75, .25, .22)
    rock('StubBreak', c, M['ruinstone'], (.75, .25, .62), (.34, .34, .15), 11, .5)
    for k in range(3):   # fallen drums lying across the plinth edge
        o = lathe(f'Fallen_{k}', c, [(0, 0), (.36, 0), (.36, .42), (0, .42)], M['ruinstone'], seg=20)
        o.location = (.1 + k * .5, -.75 - k * .1, .36); o.rotation_euler = (math.pi / 2, 0, rng.uniform(-.6, .6))
    block('Capital', c, (.9, .9, .25), M['ruinstone'], (1.6, -.6, .2), (.25, .1, .6), rough=.03, seed=3)
    block('CapitalGold', c, (.92, .92, .05), M['gold'], (1.6, -.6, .33), (.25, .1, .6), bevel=.01)
    scatter_rubble('Rubble', c, M['rubble'], rng, 12, 1.3, 2.2, (.05, .12))


def monument(M):
    c = marked('C01_ENV_PROLOGUE_MONUMENT_001', 'structure512', 'Prologue: broken ancient obelisk monument')
    rng = random.Random(131)
    for i, (w, h) in enumerate(((2.2, .2), (1.7, .2), (1.25, .2))):
        block(f'Step_{i}', c, (w, w, h), M['obsidian'] if i != 1 else M['ruinstone'], (0, 0, .1 + i * .2), bevel=.03)
    import bmesh
    bm = bmesh.new(); H = 2.5; b0, b1 = .42, .3
    vs = [bm.verts.new(v) for v in ((-b0, -b0, 0), (b0, -b0, 0), (b0, b0, 0), (-b0, b0, 0), (-b1, -b1, H), (b1, -b1, H * .9), (b1, b1, H), (-b1, b1, H * .94))]
    for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _ns['obj']('Obelisk', c, bm, M['goldvein'], mods=[('BEVEL', dict(width=.03, segments=2, limit_method='ANGLE'))]); o.location = (0, 0, .6)
    rock('Snap', c, M['lavarock'], (0, 0, .6 + H - .1), (.32, .32, .2), 5, .5)
    star('Glyph', c, .26, .08, M['gold'], 4, .04, (0, -.4, 1.7), (math.pi / 2 - .03, 0, 0))
    block('GlyphBand', c, (.9, .02, .05), M['gold'], (0, -.4, 1.25), bevel=.005)
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in ((-b1, -b1, 0), (b1, -b1, 0), (b1, b1, 0), (-b1, b1, 0), (0, 0, .8))]
    for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)): bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _ns['obj']('Top', c, bm, M['lavarock']); o.location = (1.25, -.85, .28); o.rotation_euler = (0, math.pi / 2 - .15, .5)
    scatter_rubble('Rubble', c, M['rubble'], rng, 12, 1.3, 2.3, (.05, .13))


def ruin_wall(M):
    c = marked('C01_ENV_PROLOGUE_WALL_001', 'structure512', 'Prologue: small ruined wall with fallen blocks')
    rng = random.Random(139)
    heights = [3, 2, 3, 1, 0, 2, 1]
    for i, n in enumerate(heights):
        x = -1.65 + i * .55
        for j in range(n):
            if rng.random() < .12 and j == n - 1: continue
            block(f'B{i}_{j}', c, (.52, .5, .36), M['ruinstone'], (x + rng.uniform(-.03, .03), 0, .18 + j * .37), (0, 0, rng.uniform(-.06, .06)), rough=.025, seed=i * 3 + j, sub=1)
    block('Coping', c, (1.1, .56, .1), M['obsidian'], (-1.4, 0, 3 * .37 + .06), bevel=.02)
    for k in range(5):
        block(f'Fallen_{k}', c, (.5, .48, .34), M['ruinstone'], (rng.uniform(-1.4, 1.6), rng.uniform(-1.1, -.5), .16), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, 3)), rough=.03, seed=60 + k, sub=1)
    scatter_rubble('Rubble', c, M['rubble'], rng, 12, 1.0, 2.2, (.05, .12))


def spikes(M, asset='C01_ENV_PROLOGUE_SPIKES_001', seed=149, style='crown'):
    """crown: a ring of spikes; fan: tall spikes all leaning one way (wind-carved); crag: one huge fang among many small."""
    c = marked(asset, 'structure512', {'crown': 'Prologue: jagged basalt rock spikes', 'fan': 'Prologue: leaning basalt fangs', 'crag': 'Prologue: basalt crag with one great fang'}[style])
    rng = random.Random(seed)
    rock('Base', c, M['goldvein'], (0, 0, 0), (1.0, .8, .3) if style != 'fan' else (1.3, .6, .28), 51 + seed % 7, .3)
    count = {'crown': 8, 'fan': 6, 'crag': 12}[style]
    for k in range(count):
        a = rng.uniform(0, TAU); r = rng.uniform(0, .7)
        base = Vector((math.cos(a) * r, math.sin(a) * r * .8, .1))
        if style == 'fan':
            base = Vector((-1.0 + k * .38 + rng.uniform(-.08, .08), rng.uniform(-.25, .25), .1))
            axis = (.55 + rng.uniform(-.1, .1), rng.uniform(-.1, .1), 1); L = rng.uniform(1.6, 2.6); R = rng.uniform(.18, .26)
        elif style == 'crag':
            axis = (math.cos(a) * .5, math.sin(a) * .4, 1) if k else (.05, .05, 1); L = 3.0 if not k else rng.uniform(.4, .9); R = .42 if not k else rng.uniform(.1, .16)
            if not k: base = Vector((0, 0, .1))
        else:
            axis = (math.cos(a) * .35 + rng.uniform(-.2, .2), math.sin(a) * .3, 1); L = rng.uniform(1.0, 2.4) * (1.2 - r * .5); R = rng.uniform(.16, .28)
        crystal(f'Spike_{k}', c, base, axis, L, R, M['lavarock'] if k % 3 == 0 else M['basalt'], 5, rng)
    scatter_rubble('Rubble', c, M['rubble'], rng, 10, 1.0, 1.8, (.05, .11))


def cave(M):
    """Training Spawn. A basalt hill with a dark cave mouth on its +X face, framed by two rock shoulders and a lintel;
    the road runs out of the mouth (route start just in front of it). Built from overlapping rock masses (no booleans)."""
    c = marked('C01_ENV_PROLOGUE_CAVE_001', 'structure1024', 'Prologue: volcanic cave mouth (Training Spawn)', shadow=False)   # its catcher shadow reaches the frame corners, like the house
    rng = random.Random(157)
    rock('Hill', c, M['lavarock'], (-2.5, .3, 0), (2.2, 2.8, 2.1), 61, .22, 4, .05)
    rock('HillN', c, M['goldvein'], (-.6, 2.3, 0), (1.8, 1.2, 1.4), 62, .26, 3, .08)
    rock('HillS', c, M['basalt'], (-1.6, -2.4, 0), (1.5, 1.0, .9), 63, .26, 3, .08)
    rock('ShoulderN', c, M['lavarock'], (.15, 1.35, 0), (1.0, .75, 1.35), 64, .24, 3, .05)
    rock('ShoulderS', c, M['basalt'], (.4, -1.55, 0), (.95, .55, .42), 65, .24, 3, .1)   # low: the camera looks over it into the mouth
    rock('Lintel', c, M['lavarock'], (-1.45, .1, 1.3), (.75, 1.7, .6), 66, .22, 3, 0)
    # the mouth: an open, dark throat between the shoulders (seen from above as a black notch in the hill) with a
    # faint ember glow deep inside; the road runs out of its east edge
    o = lathe('Throat', c, [(0, 0), (1.0, 0), (1.0, .7), (.92, .78), (0, .82)], M['cavedark'], seg=28); o.location = (-.35, -.05, 0); o.scale = (1.15, .95, 1)
    _ns['sphere']('Ember', c, .45, M['caveglow'], (-.75, .05, .8), seg=20, ring=10, squash=.12)
    for k in range(6):
        _ns['sphere'](f'Coal_{k}', c, .045, M['caveglow'], (rng.uniform(-1.0, .3), rng.uniform(-.55, .55), .83), seg=8, ring=4, squash=.5)
    for k, (x, y, sz) in enumerate(((1.0, .85, .3), (1.05, -.9, .34), (.9, 1.7, .28), (.85, -1.8, .3))):
        rock(f'Lip_{k}', c, M['basalt'], (x, y, 0), (sz, sz * .85, sz * .8), 70 + k, .3)
    for k, (x, y, sz) in enumerate(((-3.6, -1.4, .55), (-3.4, 1.9, .6), (-1.6, -3.1, .5), (-1.4, 3.1, .55))):
        rock(f'Foot_{k}', c, M['basalt'], (x, y, 0), (sz, sz * .85, sz * .8), 80 + k, .3)
    cluster('ShardN', c, (-.6, 2.5, 1.2), M['obsidian'], rng, 5, 1.2, .5)
    cluster('ShardS', c, (-1.8, -2.2, 1.1), M['obsidian'], rng, 4, 1.0, .5)
    cluster('Amber', c, (-.4, 1.6, 1.4), M['amber'], rng, 3, .45, .45)
    scatter_rubble('Rubble', c, M['rubble'], rng, 16, 3.4, 4.4, (.06, .15), avoid=((3.8, 0, 1.4),))


def finish_flag(M):
    c = marked('C01_ENV_PROLOGUE_FLAG_001', 'structure512', 'Prologue: Training Finish flag on a basalt foundation')
    lathe('Foundation', c, [(0, 0), (.95, 0), (.95, .16), (.82, .2), (.7, .2), (.7, .32), (0, .32)], M['basalt'], seg=8, smooth=False)
    torus('Ring', c, .9, .025, M['gold'], loc=(0, 0, .18), rseg=6, seg=8)
    for k in range(4):
        a = TAU * k / 4 + math.pi / 4
        star(f'Stud_{k}', c, .1, .035, M['gold'], 4, .02, (math.cos(a) * .55, math.sin(a) * .55, .33))
    H = 2.9
    lathe('Pole', c, [(0, 0), (.06, 0), (.045, H), (0, H)], M['obsidian'], seg=12).location = (0, 0, .32)
    for z in (.5, 1.4, H - .1):
        torus(f'Band_{z}', c, .055, .018, M['gold'], loc=(0, 0, .32 + z), rseg=6, seg=12)
    crystal('Finial', c, Vector((0, 0, .32 + H)), (0, 0, 1), .32, .07, M['gold'], 4)
    star('FinialStar', c, .16, .05, M['gold'], 4, .03, (0, -.02, .32 + H + .12), (math.pi / 2, 0, 0))
    # checkered cloth, navy and gold with a purple hoist band; ripples in Y, faces the camera (-Y)
    import bmesh
    nx, nz, W, Hc, z0 = 8, 5, 1.35, .85, .32 + H - .12
    bm = bmesh.new(); grid = []
    for iz in range(nz * 2 + 1):
        row = []
        for ix in range(nx * 2 + 1):
            u = ix / (nx * 2); v = iz / (nz * 2)
            x = .06 + u * W; y = math.sin(u * 5.2) * .12 * u - .02; z = z0 - v * Hc - u * .12
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iz in range(nz * 2):
        for ix in range(nx * 2):
            f = bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
            f.material_index = 2 if ix < 2 else (ix // 2 + iz // 2) % 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Cloth'); bm.to_mesh(me); bm.free()
    for mat in (M['navy'], M['flaggold'], M['purple']): me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new('Cloth', me); c.objects.link(o)
    o.modifiers.new('thick', 'SOLIDIFY').thickness = .02
    star('ClothStar', c, .14, .05, M['gold'], 4, .02, (.16, -.06, z0 - Hc * .5), (math.pi / 2, 0, 0))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    M = materials()
    house(M); greenhouse(M); magma_pool(M)
    V = volcanic_materials(M)
    cave(V); finish_flag(V)
    dead_tree('C01_ENV_PROLOGUE_DEADTREE_001', V, 5, 3.3, .34, 'Prologue: giant charred dead tree with ember-lit cracks')
    dead_tree('C01_ENV_PROLOGUE_DEADTREE_002', V, 19, 2.9, .24, 'Prologue: medium charred dead tree')
    stump(V); boulder_large(V); boulder_group(V); obsidian(V); basalt_columns(V)
    ruin_arch(V); pillars(V); monument(V); ruin_wall(V); spikes(V)
    # variants: every structure placed on the map is its own model (no repeated sprite)
    dead_tree('C01_ENV_PROLOGUE_DEADTREE_003', V, 37, 3.1, .38, 'Prologue: giant charred dead tree, variant B')
    dead_tree('C01_ENV_PROLOGUE_DEADTREE_004', V, 43, 2.6, .27, 'Prologue: medium charred dead tree, variant B')
    stump(V, 'C01_ENV_PROLOGUE_STUMP_002', 67, log=True)
    boulder_large(V, 'C01_ENV_PROLOGUE_BOULDER_003', 77, split=True)
    basalt_columns(V, 'C01_ENV_PROLOGUE_BASALT_002', 107, 2.3, .75, 1.9, 'Prologue: long stepped basalt ridge')
    spikes(V, 'C01_ENV_PROLOGUE_SPIKES_002', 151, 'fan'); spikes(V, 'C01_ENV_PROLOGUE_SPIKES_003', 157, 'crag')
    magma_pool(M, 'C01_ENV_PROLOGUE_MAGMA_002', 29, 1.35, .62, 'Prologue: long magma channel in an obsidian rim')
    magma_pool(M, 'C01_ENV_PROLOGUE_MAGMA_003', 31, .9, .75, 'Prologue: twin magma pools in an obsidian rim', lobe=(1.0, -.35, .6))
    out = BLENDER_ROOT / 'Environment' / 'Chapter01' / 'C01_ENV_PROLOGUE_001.blend'
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out)


main()
