"""Starfall Bastion: cinematic Galactic Campaign backdrops, one per chapter (Blender 5.x).

    blender -b --factory-startup --python campaign_backdrops.py -- --out ArtSource/Blender/Renders/Campaign [--only 1,3] [--scale .5] [--samples 96]

Each chapter is its own scene: rugged chapter terrain, a ruined arch as the focal point, floating
asteroids, a planet, a nebula star sky and volumetric haze. The UI is drawn on top by the game,
so the composition keeps its brightest detail behind the level path and leaves the top band and
the right-hand mission panel area calm. Output: C0N_campaign.png (1920x1080). Nothing is saved.
"""
import math, random, sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
import level_terrain as LT  # noqa: E402  (node helper, rock meshes)

CH = {
    1: dict(sky=((.02, .008, .02), (.35, .08, .25), (.9, .25, .06)), haze=(.55, .2, .12), sun=(1.0, .55, .3), ground=((.008, .007, .008), (.05, .04, .037)),
            accent=(1.0, .25, .03), accent_strength=10.0, arch='basalt', planet=(.18, .1, .22), rim=(.8, .35, 1.0)),
    2: dict(sky=((.005, .015, .03), (.04, .2, .3), (.2, .8, .9)), haze=(.15, .45, .55), sun=(.6, .9, 1.0), ground=((.01, .02, .025), (.06, .09, .1)),
            accent=(.1, .85, 1.0), accent_strength=4.0, arch='coral', water=True, planet=(.08, .2, .3), rim=(.3, .9, 1.0)),
    3: dict(sky=((.006, .015, .01), (.1, .25, .12), (.6, .3, .9)), haze=(.25, .45, .25), sun=(1.0, .9, .65), ground=((.01, .03, .008), (.06, .12, .03)),
            accent=(.6, .3, 1.0), accent_strength=3.0, arch='overgrown', planet=(.15, .25, .15), rim=(.6, .95, .5)),
    4: dict(sky=((.01, .015, .04), (.15, .25, .5), (.7, .85, 1.0)), haze=(.45, .55, .8), sun=(.85, .92, 1.0), ground=((.25, .3, .4), (.7, .76, .86)),
            accent=(.3, .6, 1.0), accent_strength=3.0, arch='ice', planet=(.25, .3, .45), rim=(.6, .75, 1.0)),
    5: dict(sky=((.01, .004, .03), (.25, .07, .45), (1.0, .6, .25)), haze=(.4, .2, .6), sun=(1.0, .8, .55), ground=((.012, .01, .02), (.07, .055, .09)),
            accent=(.65, .2, 1.0), accent_strength=8.0, arch='eclipse', planet=(.1, .05, .15), rim=(1.0, .65, .3)),
}


def sky(world, P, seed):
    nb = LT.NB(world)
    tc = nb.n('ShaderNodeTexCoord').outputs['Generated']
    neb = nb.noise(tc, 1.6, 8, .62, .8)
    neb2 = nb.noise(tc, 4.0, 6, .6)
    a = nb.mrange(neb.outputs['Fac'], .45, .78)
    col = nb.mix(a, P['sky'][0], P['sky'][1])
    col = nb.mix(nb.math('MULTIPLY', nb.mrange(neb2.outputs['Fac'], .55, .8), nb.mrange(neb.outputs['Fac'], .55, .75)), col, P['sky'][2])
    st = nb.voronoi(tc, 420.0)
    stars = nb.math('MULTIPLY', nb.mrange(st.outputs['Distance'], .0, .07, 1, 0), nb.mrange(nb.n('ShaderNodeSeparateColor', Color=st.outputs['Color']).outputs[0], .7, .75, 0, 1, False))
    st2 = nb.voronoi(tc, 120.0)
    stars2 = nb.math('MULTIPLY', nb.mrange(st2.outputs['Distance'], .0, .05, 1, 0), nb.mrange(nb.n('ShaderNodeSeparateColor', Color=st2.outputs['Color']).outputs[0], .93, .95, 0, 1, False))
    col = nb.mix(nb.math('ADD', stars, nb.math('MULTIPLY', stars2, 2.0), True), col, (1, .95, .9))
    bg = nb.n('ShaderNodeBackground', Strength=1.4); nb.link(col, bg.inputs['Color'])
    out = nb.n('ShaderNodeOutputWorld'); nb.link(bg.outputs[0], out.inputs['Surface'])


def ground_material(P, kind):
    mat = bpy.data.materials.new('Ground'); nb = LT.NB(mat)
    co = nb.n('ShaderNodeTexCoord').outputs['Object']
    n1 = nb.noise(co, .25, 8, .6).outputs['Fac']; n2 = nb.noise(co, 2.0, 8, .6).outputs['Fac']
    col = nb.mix(nb.mrange(nb.math('ADD', n1, nb.math('MULTIPLY', n2, .5)), .55, 1.05), P['ground'][0], P['ground'][1])
    geo = nb.n('ShaderNodeNewGeometry'); nz = nb.n('ShaderNodeSeparateXYZ'); nb.link(geo.outputs['Normal'], nz.inputs[0])
    flat = nb.mrange(nz.outputs['Z'], .55, .85)
    if kind == 'overgrown':
        col = nb.mix(nb.math('MULTIPLY', flat, nb.mrange(n2, .35, .5)), col, (.03, .085, .015))
    if kind == 'ice':
        col = nb.mix(nb.math('MULTIPLY', flat, .9), (.04, .06, .09), col)
    rid = nb.math('ABSOLUTE', nb.math('SUBTRACT', nb.noise(co, .045, 5, .5, .4).outputs['Fac'], .5))
    crack = nb.mrange(rid, .002, .006, 1, 0)
    halo = nb.mrange(rid, .006, .02, .05, 0)
    sep = nb.n('ShaderNodeSeparateXYZ'); nb.link(co, sep.inputs[0])
    low = nb.mrange(sep.outputs['Z'], .6, -.6)
    fine = nb.math('MULTIPLY', nb.mrange(nb.math('ABSOLUTE', nb.math('SUBTRACT', nb.noise(co, .4, 5, .5, .3).outputs['Fac'], .5)), .002, .006, 1, 0),
                   nb.mrange(nb.noise(co, .1, 3).outputs['Fac'], .62, .7))
    emit = nb.math('MULTIPLY', nb.math('ADD', nb.math('MULTIPLY', nb.math('ADD', crack, halo), low), nb.math('MULTIPLY', fine, .5)),
                   P['accent_strength'] * (1.0 if kind in ('basalt', 'eclipse') else .35))
    col = nb.mix(nb.math('MULTIPLY', crack, low), col, (.05, .012, .004))
    fine = nb.noise(co, 9.0, 8, .65).outputs['Fac']
    b = nb.bsdf(col, .75 if kind != 'ice' else .3, 0.0, P['accent'], emit, nb.bump(nb.math('ADD', nb.math('ADD', n2, nb.math('MULTIPLY', fine, .5)), crack), 1.0, .08))
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(b, out.inputs['Surface'])
    return mat


def terrain(coll, P, kind, seed):
    nx, ny = 360, 240
    xs = np.linspace(-70, 70, nx); ys = np.linspace(-12, 110, ny)
    gx, gy = np.meshgrid(xs, ys); px = gx.ravel(); py = gy.ravel()
    h = np.empty(len(px))
    off = Vector((seed * 3.1, seed * 1.7, 0))
    for i in range(len(px)):
        p = Vector((px[i] / 18, py[i] / 18, 0)) + off
        base = noise.fractal(p, 1.0, 2.0, 6) * 2.2
        ridge = (1 - abs(noise.noise(p * .7 + off))) ** 3 * 6
        far = max(0, (py[i] - 30) / 80)
        crag = (1 - abs(noise.noise(p * 3.0 - off))) ** 6 * 1.6 * max(0, noise.noise(p * .6 + off * 2) + .2) + abs(noise.noise(p * 11)) * .18
        h[i] = base + ridge * (.3 + .9 * far) + far * 4 + crag
    # valley through the middle, foreground cliffs on both sides
    h += np.clip((np.abs(px) - 20) / 10, 0, 1) ** 2 * 7 * np.clip(1 - (py - 5) / 40, 0, 1)
    if P.get('water'):
        h = np.maximum(h, -.4)
    me = bpy.data.meshes.new('Terrain')
    me.vertices.add(nx * ny); me.vertices.foreach_set('co', np.column_stack([px, py, h]).ravel().astype(np.float32))
    idx = np.arange(nx * ny).reshape(ny, nx)
    q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    me.loops.add(len(q) * 4); me.loops.foreach_set('vertex_index', q.ravel().astype(np.int32))
    me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', (np.arange(len(q)) * 4).astype(np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)); me.update(calc_edges=True)
    ob = bpy.data.objects.new('Terrain', me); coll.objects.link(ob); me.materials.append(ground_material(P, kind))
    if P.get('water'):
        wm = bpy.data.materials.new('Water'); nb = LT.NB(wm)
        co = nb.n('ShaderNodeTexCoord').outputs['Object']
        w = nb.bsdf((.005, .02, .03), .04, 0.0, P['accent'], .15, nb.bump(nb.noise(co, 1.5, 4).outputs['Fac'], .15, .05), coat=1.0)
        o = nb.n('ShaderNodeOutputMaterial'); nb.link(w, o.inputs['Surface'])
        bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 50, .15)); pl = bpy.context.object
        for c in pl.users_collection: c.objects.unlink(pl)
        coll.objects.link(pl); pl.data.materials.append(wm)


def arch(coll, P, kind, rng):
    import bmesh
    R, r = 7.0, 1.35
    bm = bmesh.new()
    mesh = bpy.data.meshes.new('arch')
    nu, nv = 140, 28
    gap = .16 if kind != 'eclipse' else 0.0
    verts = []
    for i in range(nu + 1):
        u = math.pi * (-.08 + 1.16 * i / nu)
        if kind == 'eclipse': u = math.tau * i / nu
        ring = []
        for j in range(nv):
            v = math.tau * j / nv
            rr = r * (1 + .25 * noise.noise(Vector((math.cos(u) * 2, math.sin(u) * 2, v))) if kind != 'eclipse' else .55)
            if kind != 'eclipse' and abs(u - math.pi * .62) < gap * math.pi: rr *= .55  # erosion notch
            x = (R + rr * math.cos(v)) * math.cos(u); z = (R + rr * math.cos(v)) * math.sin(u); y = rr * math.sin(v)
            ring.append(bm.verts.new((x, y, z)))
        verts.append(ring)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((verts[i][j], verts[i][(j + 1) % nv], verts[i + 1][(j + 1) % nv], verts[i + 1][j]))
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True
    ob = bpy.data.objects.new('Arch', mesh); coll.objects.link(ob)
    ob.location = (4.5, 30, 0.5 if kind != 'eclipse' else 7.5); ob.rotation_euler = (0, 0, math.radians(-14))
    if kind == 'eclipse':
        ob.rotation_euler = (math.radians(90), 0, math.radians(-14))
    mat = bpy.data.materials.new('ArchMat'); nb = LT.NB(mat)
    co = nb.n('ShaderNodeTexCoord').outputs['Object']
    n = nb.noise(co, 1.2, 8, .6).outputs['Fac']
    if kind == 'ice':
        b = nb.bsdf((.25, .45, .7), .08, 0.0, P['accent'], .3, nb.bump(n, .4, .1), coat=1.0)
        mat.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .6
    elif kind == 'eclipse':
        b = nb.bsdf((1.0, .66, .26), nb.mrange(n, .3, .7, .15, .35), 1.0, normal=nb.bump(n, .2, .05))
    else:
        base = {'basalt': ((.015, .012, .012), (.08, .06, .055)), 'coral': ((.03, .05, .06), (.18, .2, .2)), 'overgrown': ((.04, .04, .03), (.15, .14, .1))}[kind]
        col = nb.mix(nb.mrange(n, .35, .75), base[0], base[1])
        if kind == 'overgrown':
            geo = nb.n('ShaderNodeNewGeometry'); nz = nb.n('ShaderNodeSeparateXYZ'); nb.link(geo.outputs['Normal'], nz.inputs[0])
            col = nb.mix(nb.math('MULTIPLY', nb.mrange(nz.outputs['Z'], .2, .6), nb.mrange(n, .4, .55)), col, (.03, .09, .015))
        rid = nb.math('ABSOLUTE', nb.math('SUBTRACT', nb.noise(co, .35, 6, .5, .3).outputs['Fac'], .5))
        vein = nb.math('MULTIPLY', nb.mrange(rid, .004, .012, 1, 0), nb.mrange(nb.noise(co, .3, 3).outputs['Fac'], .55, .65))
        b = nb.bsdf(col, .7, 0.0, P['accent'], nb.math('MULTIPLY', vein, P['accent_strength'] * .6), nb.bump(nb.math('ADD', n, vein), .7, .1))
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(b, out.inputs['Surface']); mesh.materials.append(mat)
    # portal light inside the arch
    pm = bpy.data.materials.new('Portal'); nb = LT.NB(pm)
    co = nb.n('ShaderNodeTexCoord').outputs['Generated']
    grad = nb.n('ShaderNodeTexGradient', _gradient_type='SPHERICAL'); nb.link(co, grad.inputs['Vector'])
    sw = nb.n('ShaderNodeTexNoise', Scale=6.0, Detail=6.0); nb.link(co, sw.inputs['Vector'])
    k = nb.math('MULTIPLY', nb.math('POWER', grad.outputs['Fac'], 2.2), nb.mrange(sw.outputs['Fac'], .3, .7, .5, 1.2))
    em = nb.n('ShaderNodeEmission', Strength=6.0); nb.set(em.inputs['Color'], P['accent'] if kind != 'eclipse' else (.6, .25, 1.0))
    tr = nb.n('ShaderNodeBsdfTransparent')
    o = nb.n('ShaderNodeOutputMaterial'); nb.link(nb.mixshader(k, tr.outputs[0], em.outputs[0]), o.inputs['Surface'])
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=R * .92, fill_type='NGON', location=ob.location, rotation=(math.radians(90), 0, math.radians(-14)))
    disc = bpy.context.object
    for c in disc.users_collection: c.objects.unlink(disc)
    coll.objects.link(disc); disc.data.materials.append(pm)
    if kind != 'eclipse': disc.location.z += 1.2
    if kind == 'eclipse':
        for k2, (rr, w) in enumerate(((10.5, .25), (12.5, .18))):
            bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=w, major_segments=128, minor_segments=12,
                                             location=ob.location, rotation=(math.radians(90 + 12 * (k2 + 1)), math.radians(20 * k2), math.radians(-14)))
            t = bpy.context.object
            for c in t.users_collection: c.objects.unlink(t)
            coll.objects.link(t); t.data.materials.append(mesh.materials[0])


def asteroids(coll, P, rng):
    mat = bpy.data.materials.new('Asteroid'); nb = LT.NB(mat)
    co = nb.n('ShaderNodeTexCoord').outputs['Object']
    n = nb.noise(co, 2.0, 8, .6).outputs['Fac']
    b = nb.bsdf(nb.mix(nb.mrange(n, .4, .8), P['ground'][0], (.09, .075, .07)), .8, normal=nb.bump(n, .8, .05))
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(b, out.inputs['Surface'])
    meshes = [LT.rock_mesh(f'ast{k}', rng, 5, 18) for k in range(6)]
    for me in meshes: me.materials.append(mat)
    spots = [(-26, 55, 22, 3.2), (-14, 70, 30, 2.0), (22, 60, 26, 2.6), (34, 80, 34, 3.8), (-36, 85, 36, 4.5), (10, 90, 40, 1.6), (-6, 48, 18, 1.0), (28, 42, 15, 1.3),
             (-22, 38, 13, .8), (16, 75, 22, 1.1)]
    for k, (x, y, z, s) in enumerate(spots):
        ob = bpy.data.objects.new(f'ast{k}', rng.choice(meshes)); coll.objects.link(ob)
        ob.location = (x, y, z); ob.scale = (s, s * rng.uniform(.7, 1.2), s * rng.uniform(.5, .9))
        ob.rotation_euler = (rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3))


def spires(coll, P, kind, rng):
    mat = bpy.data.materials['Asteroid']
    meshes = [LT.rock_mesh(f'spire{k}', rng, 5, 14) for k in range(4)]
    for me in meshes: me.materials.append(mat)
    for x, y, s, hgt in ((-17, 6, 3.2, 9), (-21, 14, 2.6, 13), (-12, 22, 1.8, 7), (18, 7, 3.0, 10), (23, 16, 2.4, 14), (12, 26, 1.6, 6),
                         (-30, 30, 3.5, 15), (32, 34, 3.2, 16), (-8, 40, 1.4, 5), (9, 46, 1.3, 6)):
        ob = bpy.data.objects.new('spire', rng.choice(meshes)); coll.objects.link(ob)
        ob.location = (x, y, 4.0 if abs(x) > 15 else 1.0); ob.scale = (s, s * rng.uniform(.8, 1.2), hgt * .6); ob.rotation_euler = (rng.uniform(-.1, .1), rng.uniform(-.1, .1), rng.uniform(0, 6))


def planet(coll, P):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=36, location=(100, 330, 50))
    pl = bpy.context.object
    for c in pl.users_collection: c.objects.unlink(pl)
    coll.objects.link(pl)
    for p in pl.data.polygons: p.use_smooth = True
    mat = bpy.data.materials.new('Planet'); nb = LT.NB(mat)
    co = nb.n('ShaderNodeTexCoord').outputs['Object']
    n = nb.noise(co, .08, 8, .6, .4).outputs['Fac']
    col = nb.mix(nb.mrange(n, .35, .7), (.01, .01, .015), P['planet'])
    fr = nb.n('ShaderNodeLayerWeight', Blend=.25)
    b = nb.bsdf(col, .8, 0.0, P['rim'], nb.math('MULTIPLY', nb.math('POWER', fr.outputs['Facing'], 3.0), 3.0))
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(b, out.inputs['Surface'])
    pl.data.materials.append(mat)


def haze(coll, P):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 60, 8)); cube = bpy.context.object
    for c in cube.users_collection: c.objects.unlink(cube)
    coll.objects.link(cube); cube.scale = (220, 150, 30)
    mat = bpy.data.materials.new('Haze'); nb = LT.NB(mat)
    co = nb.n('ShaderNodeTexCoord').outputs['Object']
    sep = nb.n('ShaderNodeSeparateXYZ'); nb.link(co, sep.inputs[0])
    dens = nb.math('MULTIPLY', nb.mrange(sep.outputs['Z'], .1, -.35, .0, 1.0), .008)
    v = nb.n('ShaderNodeVolumePrincipled'); nb.set(v.inputs['Color'], P['haze']); nb.link(dens, v.inputs['Density'])
    o = nb.n('ShaderNodeOutputMaterial'); nb.link(v.outputs[0], o.inputs['Volume'])
    cube.data.materials.append(mat)


def render_chapter(n, out, scale, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    P = CH[n]; rng = random.Random(n * 101)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
        for d in prefs.devices: d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.volume_bounces = 0
    sc.render.resolution_x = round(1920 * scale); sc.render.resolution_y = round(1080 * scale)
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -.3
    world = bpy.data.worlds.new('Sky'); sc.world = world; sky(world, P, n)
    coll = bpy.data.collections.new('Backdrop'); sc.collection.children.link(coll)
    kind = P['arch']
    terrain(coll, P, kind, n)
    arch(coll, P, kind, rng)
    asteroids(coll, P, rng)
    spires(coll, P, kind, rng)
    planet(coll, P)
    haze(coll, P)
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 2.2; sun.data.color = P['sun']; sun.data.angle = math.radians(2)
    sun.rotation_euler = Vector((-.35, -.85, -.35)).normalized().to_track_quat('-Z', 'Y').to_euler()
    fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'SUN')); coll.objects.link(fill)
    fill.data.energy = .5; fill.data.color = P['rim']; fill.rotation_euler = Vector((.5, .6, -.4)).normalized().to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); coll.objects.link(cam); sc.camera = cam
    cam.data.lens = 30; cam.data.clip_end = 1000
    cam.location = (0, -16, 13); cam.rotation_euler = (math.radians(80), 0, 0)
    sc.render.filepath = str(out / f'C0{n}_campaign.png')
    bpy.ops.render.render(write_still=True)
    print('SB_BACKDROP_DONE', n, flush=True)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = Path(argv[argv.index('--out') + 1]); out.mkdir(parents=True, exist_ok=True)
    only = [int(x) for x in argv[argv.index('--only') + 1].split(',')] if '--only' in argv else [1, 2, 3, 4, 5]
    scale = float(argv[argv.index('--scale') + 1]) if '--scale' in argv else 1.0
    samples = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 96
    for n in only:
        render_chapter(n, out, scale, samples)


if __name__ == '__main__':
    main()
