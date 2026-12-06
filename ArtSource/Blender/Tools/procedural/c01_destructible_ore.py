"""Procedural source for C01_ENV_DESTRUCTIBLE_ORE_001 (Emberfall Expanse gold-bearing basalt).

Builds ArtSource/Blender/Environment/Chapter01/C01_ENV_DESTRUCTIBLE_ORE_001.blend:

    blender -b --factory-startup --python c01_destructible_ore.py

The .blend is the editable source afterwards; this script exists so the asset can be
regenerated or varied (change SEED). It never writes outside that .blend.
Geometry: faceted basalt made as the intersection of random cutting planes with a
noise-eroded ellipsoid (natural fracture faces), gold crystal clusters and veins.
States: intact / damaged / destroyed, all built around the same origin (pivot).
"""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

ASSET = 'C01_ENV_DESTRUCTIBLE_ORE_001'
SEED = 1101
OUT = Path(__file__).resolve().parents[2] / 'Environment' / 'Chapter01' / f'{ASSET}.blend'


# ----------------------------------------------------------------------------- materials

def _bsdf_input(bsdf, *names):
    for n in names:
        if n in bsdf.inputs:
            return bsdf.inputs[n]
    raise KeyError(names)


def basalt_material(name, vein_emission, vein_width, crack_glow):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); out.location = (1400, 0)
    tc = N.new('ShaderNodeTexCoord')
    # Rock albedo: dark basalt with ash-grey weathering and faint reddish oxidation.
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 2.4; n1.inputs['Detail'].default_value = 12; n1.inputs['Roughness'].default_value = .62
    L.new(tc.outputs['Object'], n1.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); r = ramp.color_ramp
    r.elements[0].position = .32; r.elements[0].color = (.016, .014, .017, 1)
    r.elements[1].position = .72; r.elements[1].color = (.095, .082, .084, 1)
    e = r.elements.new(.52); e.color = (.05, .036, .034, 1)
    L.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    # Fine fracture network (darker crevices) and erosion pits.
    vfine = N.new('ShaderNodeTexVoronoi'); vfine.feature = 'DISTANCE_TO_EDGE'; vfine.inputs['Scale'].default_value = 4.5
    L.new(tc.outputs['Object'], vfine.inputs['Vector'])
    crev = N.new('ShaderNodeMapRange'); crev.inputs['From Min'].default_value = 0; crev.inputs['From Max'].default_value = .028
    crev.inputs['To Min'].default_value = 1; crev.inputs['To Max'].default_value = 0
    L.new(vfine.outputs['Distance'], crev.inputs['Value'])
    darken = N.new('ShaderNodeMix'); darken.data_type = 'RGBA'; darken.blend_type = 'MULTIPLY'
    L.new(crev.outputs['Result'], darken.inputs['Factor']); L.new(ramp.outputs['Color'], darken.inputs[6]); darken.inputs[7].default_value = (.55, .5, .5, 1)
    # Gold-bearing veins: a coarse fracture network masked to a few zones.
    warp = N.new('ShaderNodeTexNoise'); warp.inputs['Scale'].default_value = 1.6; warp.inputs['Detail'].default_value = 3
    L.new(tc.outputs['Object'], warp.inputs['Vector'])
    mixv = N.new('ShaderNodeMix'); mixv.data_type = 'VECTOR'; mixv.inputs['Factor'].default_value = .18
    L.new(tc.outputs['Object'], mixv.inputs[4]); L.new(warp.outputs['Color'], mixv.inputs[5])
    vein = N.new('ShaderNodeTexVoronoi'); vein.feature = 'DISTANCE_TO_EDGE'; vein.inputs['Scale'].default_value = 3.1
    L.new(mixv.outputs[1], vein.inputs['Vector'])
    vmask = N.new('ShaderNodeMapRange'); vmask.inputs['From Min'].default_value = 0; vmask.inputs['From Max'].default_value = vein_width
    vmask.inputs['To Min'].default_value = 1; vmask.inputs['To Max'].default_value = 0
    L.new(vein.outputs['Distance'], vmask.inputs['Value'])
    zone = N.new('ShaderNodeTexNoise'); zone.inputs['Scale'].default_value = 1.3; zone.inputs['Detail'].default_value = 2
    L.new(tc.outputs['Object'], zone.inputs['Vector'])
    zmask = N.new('ShaderNodeMapRange'); zmask.inputs['From Min'].default_value = .5; zmask.inputs['From Max'].default_value = .6
    L.new(zone.outputs['Fac'], zmask.inputs['Value'])
    veinf = N.new('ShaderNodeMath'); veinf.operation = 'MULTIPLY'
    L.new(vmask.outputs['Result'], veinf.inputs[0]); L.new(zmask.outputs['Result'], veinf.inputs[1])
    # Height detail for bump: grain + crevices + slightly sunken veins.
    grain = N.new('ShaderNodeTexNoise'); grain.inputs['Scale'].default_value = 38; grain.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], grain.inputs['Vector'])
    h1 = N.new('ShaderNodeMath'); h1.operation = 'MULTIPLY_ADD'
    L.new(crev.outputs['Result'], h1.inputs[0]); h1.inputs[1].default_value = -.5; L.new(grain.outputs['Fac'], h1.inputs[2])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .55; bump.inputs['Distance'].default_value = .02
    L.new(h1.outputs['Value'], bump.inputs['Height'])
    rock = N.new('ShaderNodeBsdfPrincipled')
    L.new(darken.outputs[2], _bsdf_input(rock, 'Base Color'))
    _bsdf_input(rock, 'Roughness').default_value = .86
    try: _bsdf_input(rock, 'Specular IOR Level', 'Specular').default_value = .35
    except KeyError: pass
    L.new(bump.outputs['Normal'], _bsdf_input(rock, 'Normal'))
    if crack_glow > 0:
        # Heat bleeding from the gold veins into the surrounding basalt (restrained halo).
        halo = N.new('ShaderNodeMapRange'); halo.inputs['From Min'].default_value = 0; halo.inputs['From Max'].default_value = vein_width * 3.2
        halo.inputs['To Min'].default_value = 1; halo.inputs['To Max'].default_value = 0
        L.new(vein.outputs['Distance'], halo.inputs['Value'])
        hz = N.new('ShaderNodeMath'); hz.operation = 'MULTIPLY'
        L.new(halo.outputs['Result'], hz.inputs[0]); L.new(zmask.outputs['Result'], hz.inputs[1])
        hp = N.new('ShaderNodeMath'); hp.operation = 'POWER'; hp.inputs[1].default_value = 2.5
        L.new(hz.outputs['Value'], hp.inputs[0])
        mulg = N.new('ShaderNodeMath'); mulg.operation = 'MULTIPLY'; mulg.inputs[1].default_value = crack_glow
        L.new(hp.outputs['Value'], mulg.inputs[0]); L.new(mulg.outputs['Value'], _bsdf_input(rock, 'Emission Strength'))
        _bsdf_input(rock, 'Emission Color').default_value = (1.0, .34, .05, 1)
    gold = N.new('ShaderNodeBsdfPrincipled')
    _bsdf_input(gold, 'Base Color').default_value = (1.0, .52, .1, 1)
    _bsdf_input(gold, 'Metallic').default_value = 1.0; _bsdf_input(gold, 'Roughness').default_value = .32
    _bsdf_input(gold, 'Emission Color').default_value = (1.0, .42, .06, 1); _bsdf_input(gold, 'Emission Strength').default_value = vein_emission
    L.new(bump.outputs['Normal'], _bsdf_input(gold, 'Normal'))
    mix = N.new('ShaderNodeMixShader')
    L.new(veinf.outputs['Value'], mix.inputs['Fac']); L.new(rock.outputs[0], mix.inputs[1]); L.new(gold.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs['Surface'])
    return m


def gold_crystal_material(name, emission):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N.get('Principled BSDF')
    _bsdf_input(b, 'Base Color').default_value = (1.0, .6, .14, 1)
    _bsdf_input(b, 'Metallic').default_value = 1.0; _bsdf_input(b, 'Roughness').default_value = .22
    _bsdf_input(b, 'Emission Color').default_value = (1.0, .45, .08, 1); _bsdf_input(b, 'Emission Strength').default_value = emission
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .15
    L.new(nz.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], _bsdf_input(b, 'Normal'))
    return m


# ----------------------------------------------------------------------------- geometry

def rock_radius_fn(rng, planes=16, cap=1.1, upper_bias=.35):
    cuts = []
    for _ in range(planes):
        v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1) + upper_bias)).normalized()
        cuts.append((v, rng.uniform(.7, .96)))
    off = Vector((rng.uniform(-50, 50), rng.uniform(-50, 50), rng.uniform(-50, 50)))

    def radius(d):
        r = cap
        for n, dist in cuts:
            k = d.dot(n)
            if k > 1e-4:
                r = min(r, dist / k)
        r *= 1 + .03 * noise.fractal(d * 2.2 + off, 1.0, 2.0, 4)
        return r
    return radius, off


def make_rock(name, coll, rng, size, loc=(0, 0, 0), rot=0.0, subdiv=6, planes=24, base=-.12, fine=.012, material=None):
    radius, off = rock_radius_fn(rng, planes)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        d = v.co.normalized(); p = d * radius(d)
        p += d * (fine * noise.noise(p * 14 + off) + fine * .5 * noise.noise(p * 33 - off))
        p = Vector((p.x * sx, p.y * sy, p.z * sz))
        if p.z < base:
            p.z = base + (p.z - base) * .12
        v.co = p
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, me); coll.objects.link(obj)
    obj.location = loc; obj.rotation_euler = (0, 0, rot)
    if material: me.materials.append(material)
    return obj, (lambda d: Vector((d.x * sx, d.y * sy, d.z * sz)) * radius(d))


def crystal(name, coll, base, axis, length, radius, rng, material, sides=6):
    """Hexagonal crystal: prism body, faceted tip, slightly irregular. Convex hull, flat shaded."""
    axis = axis.normalized(); q = axis.to_track_quat('Z', 'Y')
    pts = []
    tw = rng.uniform(0, math.pi)
    for ring_z, ring_r in ((-.15 * length, radius * .9), (.62 * length, radius * rng.uniform(.85, 1.0))):
        for i in range(sides):
            a = tw + i * 2 * math.pi / sides
            rr = ring_r * rng.uniform(.86, 1.08)
            pts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, ring_z)))
    pts.append(Vector((rng.uniform(-.2, .2) * radius, rng.uniform(-.2, .2) * radius, length)))
    bm = bmesh.new()
    verts = [bm.verts.new(q @ p) for p in pts]
    bmesh.ops.convex_hull(bm, input=verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); coll.objects.link(obj)
    obj.location = base; me.materials.append(material)
    return obj


def crystal_cluster(prefix, coll, at, normal, rng, material, count, scale):
    up = Vector((0, 0, 1))
    for i in range(count):
        ax = (normal * .55 + up * .75 + Vector((rng.uniform(-.45, .45), rng.uniform(-.45, .45), 0))).normalized()
        length = scale * rng.uniform(.55, 1.0) * (1.25 if i == 0 else 1)
        crystal(f'{prefix}_{i}', coll, at + Vector((rng.uniform(-.06, .06), rng.uniform(-.06, .06), -.03)), ax,
                length, length * rng.uniform(.17, .24), rng, material)


def surface_point(fn, obj, direction):
    d = Vector(direction).normalized(); local = fn(d)
    m = obj.matrix_world
    return m @ local, (m.to_3x3() @ d).normalized()


def fracture(obj, point, normal, depth=1.0, rough=.025, seed=0):
    """Remove a chunk with a planar break: everything beyond the plane is pressed onto it,
    with a little noise so the fresh fracture face reads as broken stone, not a cut."""
    c = Vector(point); n = Vector(normal).normalized(); inv = obj.matrix_world.inverted(); off = Vector((seed, seed * 1.7, seed * .3))
    for v in obj.data.vertices:
        w = obj.matrix_world @ v.co
        k = (w - c).dot(n)
        if k > 0:
            w = w - n * k * depth
            w += n * rough * (noise.noise(w * 9 + off) + .5 * noise.noise(w * 23 - off))
            v.co = inv @ w


# ----------------------------------------------------------------------------- scene

def state_collection(parent, name, state):
    c = bpy.data.collections.new(name); parent.children.link(c); c['sb_state'] = state
    return c


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0   # project rule: no .blend1 backups
    scene = bpy.context.scene; scene.name = ASSET
    asset = bpy.data.collections.new(ASSET); scene.collection.children.link(asset)
    asset['sb_asset_id'] = ASSET; asset['sb_export'] = True; asset['sb_profile'] = 'prop256'; asset['sb_shadow'] = True
    asset['sb_category'] = 'ENV'
    asset['sb_description'] = 'Emberfall Expanse destructible gold-bearing basalt deposit (intact / damaged / destroyed)'

    rock_intact = basalt_material('C01_Basalt_Ore_Intact', vein_emission=1.6, vein_width=.035, crack_glow=.5)
    rock_damaged = basalt_material('C01_Basalt_Ore_Damaged', vein_emission=3.2, vein_width=.045, crack_glow=1.2)
    rock_rubble = basalt_material('C01_Basalt_Ore_Rubble', vein_emission=1.4, vein_width=.04, crack_glow=.6)
    gold = gold_crystal_material('C01_Gold_Crystal', .35)
    gold_hot = gold_crystal_material('C01_Gold_Crystal_Exposed', .9)

    # ---------------- intact: one main deposit, two satellite rocks, three crystal clusters
    st = state_collection(asset, ASSET + '_intact', 'intact')
    rng = random.Random(SEED)
    main, fn = make_rock('Ore_Main', st, rng, (.92, .78, .9), rot=.35, material=rock_intact)
    sat_specs = [((-.84, -.2, 0), (.42, .36, .46), 1.9), ((.76, .4, 0), (.38, .32, .4), 4.0), ((.22, -.74, 0), (.22, .2, .2), 2.6)]
    for i, (loc, size, rot) in enumerate(sat_specs):
        make_rock(f'Ore_Satellite_{i}', st, random.Random(SEED + 10 + i), size, loc, rot, subdiv=5, planes=12, base=-.08, material=rock_intact)
    bpy.context.view_layer.update()
    for i, (d, count, scale) in enumerate((((.15, -.6, .5), 5, .55), ((-.62, .05, .45), 4, .42), ((.5, .3, .75), 3, .36))):
        p, n = surface_point(fn, main, d)
        crystal_cluster(f'Gold_Intact_{i}', st, p - n * .05, n, random.Random(SEED + 40 + i), gold, count, scale)

    # ---------------- damaged: same rock, a chunk broken out, hotter veins, fragments at the base
    sd = state_collection(asset, ASSET + '_damaged', 'damaged')
    rng = random.Random(SEED)
    dmain, dfn = make_rock('Ore_Main_Damaged', sd, rng, (.92, .78, .9), rot=.35, material=rock_damaged)
    bpy.context.view_layer.update()
    fracture(dmain, (.3, -.3, .5), (.55, -.62, .56), seed=3)
    fracture(dmain, (.25, -.1, .62), (.1, -.25, .96), seed=7)
    fracture(dmain, (-.42, .1, .55), (-.75, .2, .62), .9, seed=11)
    for i, (loc, size, rot) in enumerate(sat_specs[:2]):
        make_rock(f'Ore_Satellite_Damaged_{i}', sd, random.Random(SEED + 10 + i), size, loc, rot, subdiv=5, planes=12, base=-.08, material=rock_damaged)
    frag_rng = random.Random(SEED + 77)
    for i in range(7):
        a = frag_rng.uniform(-1.6, .6); r = frag_rng.uniform(.75, 1.05); s = frag_rng.uniform(.09, .2)
        make_rock(f'Fragment_Damaged_{i}', sd, random.Random(SEED + 100 + i), (s * 1.3, s, s * .8),
                  (math.cos(a) * r * 1.05, math.sin(a) * r * .85, 0), frag_rng.uniform(0, 6), subdiv=3, planes=9, base=-.03, material=rock_damaged)
    bpy.context.view_layer.update()
    for i, (d, count, scale) in enumerate((((.3, -.62, .4), 5, .42), ((-.62, .12, .4), 2, .3))):
        p, n = surface_point(dfn, dmain, d)
        crystal_cluster(f'Gold_Damaged_{i}', sd, p - n * .08, n, random.Random(SEED + 50 + i), gold_hot, count, scale)

    # ---------------- destroyed: low stump, scattered rubble and loose gold
    sx = state_collection(asset, ASSET + '_destroyed', 'destroyed')
    make_rock('Ore_Stump', sx, random.Random(SEED + 5), (.62, .52, .34), rot=.35, subdiv=5, planes=18, base=-.04, material=rock_rubble)
    for i, (loc, size) in enumerate((((-.45, .2, .05), (.3, .24, .22)), ((.42, -.1, .02), (.26, .22, .2)), ((.05, .42, .1), (.22, .2, .18)))):
        make_rock(f'Rubble_Big_{i}', sx, random.Random(SEED + 400 + i), size, loc, i * 1.7, subdiv=4, planes=12, base=-.02, material=rock_rubble)
    rr = random.Random(SEED + 200)
    for i in range(16):
        a = rr.uniform(0, 2 * math.pi); r = rr.uniform(.45, 1.05); s = rr.uniform(.06, .16)
        make_rock(f'Rubble_{i}', sx, random.Random(SEED + 300 + i), (s * rr.uniform(1, 1.5), s, s * .7),
                  (math.cos(a) * r * 1.1, math.sin(a) * r * .9, 0), rr.uniform(0, 6), subdiv=3, planes=8, base=-.025, material=rock_rubble)
    for i in range(6):
        a = rr.uniform(0, 2 * math.pi); r = rr.uniform(.1, .8)
        base = Vector((math.cos(a) * r, math.sin(a) * r * .8, .02))
        ax = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(.05, .5)))
        crystal(f'Loose_Gold_{i}', sx, base, ax, rr.uniform(.12, .22), rr.uniform(.03, .05), rr, gold_hot)

    # Viewport: show only the intact state by default (render visibility is handled by the exporter).
    for lc in bpy.context.view_layer.layer_collection.children[ASSET].children:
        lc.hide_viewport = lc.name != ASSET + '_intact'

    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    print('SAVED', OUT)


build()
