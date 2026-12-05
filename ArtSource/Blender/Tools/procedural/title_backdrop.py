"""Starfall Bastion title-screen key art: a floating fortress under a falling-star sky.

    blender -b --factory-startup --python title_backdrop.py -- --out <abs dir> [--scale .5] [--samples 128]

Reuses the campaign backdrop sky/terrain/asteroids/planet/haze builders (campaign_backdrops.py) and adds the
bastion: a floating rock island, stone towers with gold bands, a crystal spire, orbit rings and star streaks.
Writes title_backdrop.png (1920x1080 at scale 1).
"""
import bpy, bmesh, math, random, sys
from pathlib import Path
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).parent))
import campaign_backdrops as cb

P = dict(cb.CH[5])
P.update(sky=((.008, .004, .028), (.2, .07, .42), (1.0, .62, .28)), haze=(.38, .2, .62), rim=(.55, .4, 1.0))


def mat(name, color, rough=.6, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    return m


def link(coll, name, me, m, loc=(0, 0, 0), rot=(0, 0, 0)):
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); me.materials.append(m)
    ob.location = loc; ob.rotation_euler = rot
    for p in me.polygons: p.use_smooth = True
    return ob


def prim(kind, **kw):
    bm = bmesh.new()
    if kind == 'cyl': bmesh.ops.create_cone(bm, cap_ends=True, segments=kw.get('seg', 24), radius1=kw['r'], radius2=kw.get('r2', kw['r']), depth=kw['h'])
    elif kind == 'torus':
        R, r, nu, nv = kw['R'], kw['r'], 96, 12
        verts = [[bm.verts.new(((R + r * math.cos(v * math.tau / nv)) * math.cos(u * math.tau / nu), (R + r * math.cos(v * math.tau / nv)) * math.sin(u * math.tau / nu), r * math.sin(v * math.tau / nv))) for v in range(nv)] for u in range(nu)]
        for u in range(nu):
            for v in range(nv): bm.faces.new((verts[u][v], verts[(u + 1) % nu][v], verts[(u + 1) % nu][(v + 1) % nv], verts[u][(v + 1) % nv]))
    elif kind == 'ico': bmesh.ops.create_icosphere(bm, subdivisions=kw.get('sub', 1), radius=kw['r'])
    me = bpy.data.meshes.new(kind); bm.to_mesh(me); bm.free(); return me


def island(coll, M, at):
    """Inverted, eroded rock cone with a flat plaza on top."""
    bm = bmesh.new(); rings, seg, R, depth = 14, 72, 11.0, 15.0
    grid = []
    for i in range(rings + 1):
        t = i / rings; row = []
        for j in range(seg):
            a = math.tau * j / seg
            r = R * (1 - t) ** 1.35 + .25
            n = noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, t * 4))) * (1.6 + 2.2 * t)
            z = -t * depth + noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, 9))) * .6 * (t > 0)
            row.append(bm.verts.new(((r + n) * math.cos(a), (r + n) * math.sin(a) * .8, z)))
        grid.append(row)
    top = bm.verts.new((0, 0, 0)); tip = bm.verts.new((0, 0, -depth - 1.5))
    for j in range(seg):
        k = (j + 1) % seg
        bm.faces.new((top, grid[0][j], grid[0][k]))
        for i in range(rings): bm.faces.new((grid[i][k], grid[i][j], grid[i + 1][j], grid[i + 1][k]))
        bm.faces.new((grid[rings][k], grid[rings][j], tip))
    me = bpy.data.meshes.new('Island'); bm.to_mesh(me); bm.free()
    ob = link(coll, 'Island', me, M['rock'], at)
    disp = ob.modifiers.new('Rough', 'DISPLACE'); tex = bpy.data.textures.new('RockTex', 'CLOUDS'); tex.noise_scale = 1.6; disp.texture = tex; disp.strength = .7
    sub = ob.modifiers.new('Sub', 'SUBSURF'); sub.levels = sub.render_levels = 1
    return ob


def tower(coll, M, x, y, z, r, h, rng, crystal=False):
    link(coll, 'Tower', prim('cyl', r=r, r2=r * .82, h=h), M['stone'], (x, y, z + h / 2))
    for k in range(1, 4 if h > 8 else 3):
        link(coll, 'Band', prim('torus', R=r * (1 - .18 * k * 4 / h) + .02, r=.09 + r * .03), M['gold'], (x, y, z + h * k / (4 if h > 8 else 3)))
    cap_h = r * (3.2 if not crystal else 2.0)
    link(coll, 'Roof', prim('cyl', r=r * 1.12, r2=0.0, h=cap_h, seg=8), M['roof'], (x, y, z + h + cap_h / 2))
    link(coll, 'Finial', prim('cyl', r=.07, h=1.2), M['gold'], (x, y, z + h + cap_h + .5))
    if rng.random() < .7:  # warm window slits
        for a in (rng.uniform(0, math.tau) for _ in range(2)):
            link(coll, 'Window', prim('cyl', r=.09, h=.5, seg=6), M['window'], (x + math.cos(a) * r * .97, y + math.sin(a) * r * .97, z + h * rng.uniform(.45, .8)))


def build(coll, rng):
    M = dict(rock=mat('Rock', (.05, .042, .06), .85), stone=mat('Stone', (.16, .14, .17), .55), roof=mat('Roof', (.07, .05, .12), .35, .3),
             gold=mat('Gold', (1.0, .7, .3), .22, 1.0), window=mat('Window', (1, .7, .35), .5, 0, (1.0, .62, .25), 18),
             crystal=mat('Crystal', (.7, .55, 1.0), .05, 0, (.62, .42, 1.0), 40), streak=mat('Streak', (1, .9, .7), .5, 0, (1.0, .82, .55), 30))
    cx, cy, cz = 26.0, 80.0, 23.5
    island(coll, M, (cx, cy, cz))
    # curtain wall of towers around the plaza, keep in front low, back tall
    for k in range(9):
        a = math.tau * k / 9 + .2; d = rng.uniform(6.0, 8.2)
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d * .8
        back = math.sin(a) > 0
        tower(coll, M, x, y, cz - .2, rng.uniform(.75, 1.15), rng.uniform(5.5, 9.0) * (1.25 if back else .75), rng)
    wall = prim('cyl', r=7.3, h=2.4, seg=48); link(coll, 'Wall', wall, M['stone'], (cx, cy, cz + 1.0)).scale = (1, .8, 1)
    for k in range(4):
        a = math.tau * k / 4 + .6
        tower(coll, M, cx + math.cos(a) * 3.2, cy + math.sin(a) * 2.6, cz, rng.uniform(1.1, 1.4), rng.uniform(10, 13), rng)
    # the great spire and its starfall crystal
    tower(coll, M, cx, cy, cz, 1.9, 20.0, rng, crystal=True)
    cr = link(coll, 'Crystal', prim('ico', r=1.5, sub=1), M['crystal'], (cx, cy, cz + 26.8)); cr.scale = (.75, .75, 1.6)
    light = bpy.data.objects.new('CrystalLight', bpy.data.lights.new('CrystalLight', 'POINT')); coll.objects.link(light)
    light.location = (cx, cy, cz + 26.8); light.data.energy = 9000; light.data.color = (.65, .45, 1.0); light.data.shadow_soft_size = 1.5
    for R, tilt, sp in ((4.2, 18, 0), (5.6, -24, 40), (7.4, 9, 80)):
        link(coll, 'Orbit', prim('torus', R=R, r=.08), M['gold'], (cx, cy, cz + 26.8), (math.radians(tilt), math.radians(sp * .3), math.radians(sp)))
    beam = link(coll, 'Beam', prim('cyl', r=.18, r2=.02, h=60), mat('Beam', (.6, .45, 1), .5, 0, (.55, .35, 1.0), 6), (cx, cy, cz + 57))
    # falling stars: long thin tapered streaks across the upper sky
    for k in range(7):
        x, z = rng.uniform(-60, 70), rng.uniform(32, 62); ln = rng.uniform(8, 18)
        s = link(coll, 'Star', prim('cyl', r=.16, r2=.0, h=ln, seg=8), M['streak'], (x, 95, z), (0, math.radians(-128 + rng.uniform(-6, 6)), 0))
        link(coll, 'StarHead', prim('ico', r=.32), M['streak'], (x + math.cos(math.radians(-38)) * ln / 2, 95, z - math.sin(math.radians(38)) * ln / 2))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = Path(argv[argv.index('--out') + 1]); out.mkdir(parents=True, exist_ok=True)
    scale = float(argv[argv.index('--scale') + 1]) if '--scale' in argv else 1.0
    samples = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 128
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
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
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -.2
    rng = random.Random(77)
    world = bpy.data.worlds.new('Sky'); sc.world = world; cb.sky(world, P, 7)
    coll = bpy.data.collections.new('Title'); sc.collection.children.link(coll)
    cb.terrain(coll, P, 'eclipse', 7); cb.asteroids(coll, P, rng); cb.planet(coll, P); cb.haze(coll, P)
    build(coll, rng)
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 1.5; sun.data.color = (1.0, .74, .5); sun.data.angle = math.radians(2)
    sun.rotation_euler = Vector((.45, -.8, -.4)).normalized().to_track_quat('-Z', 'Y').to_euler()
    fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'SUN')); coll.objects.link(fill)
    fill.data.energy = .6; fill.data.color = P['rim']; fill.rotation_euler = Vector((-.5, .6, -.4)).normalized().to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); coll.objects.link(cam); sc.camera = cam
    cam.data.lens = 28; cam.data.clip_end = 1000; cam.location = (0, -18, 11); cam.rotation_euler = (math.radians(96), 0, 0)
    sc.render.filepath = str(out / 'title_backdrop.png')
    bpy.ops.render.render(write_still=True)
    print('SB_TITLE_DONE', flush=True)


if __name__ == '__main__':
    main()
