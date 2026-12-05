"""Prismatic Sovereign - the Solar Prism + Solar Prism pure fusion (Solar Prism 5-2 + Solar Prism 2-5).

    blender -b --factory-startup --python prism_fusion.py -- --out <abs dir> [--tier 1,2,3] [--views base,head,showcase] [--samples 64] [--size 512]

Reuses the Solar Prism materials and part helpers (solar_prism.py) so it reads as the same family, but with a
larger fusion silhouette: a twelve-fold double-rimmed sun pedestal and a heavy head where the long Focus
barrel is flanked by two angled Scatter refractor lenses around a three-column prism lattice.
E2 adds floating crystal pylons and folded rear refractor fans; E3 adds a tilted gold halo crown,
a second ring of rays and crystal blades along the barrel. Pivot = origin, forward = +Y.
"""
import math, sys, runpy
from pathlib import Path
from mathutils import Vector, Euler
import bpy

SP = runpy.run_path(str(Path(__file__).with_name('solar_prism.py')), run_name='solar_prism_lib')
setup, materials, add, shard, solid, ring, pillow, poly, blade, petal = (SP[k] for k in
    ('setup', 'materials', 'add', 'shard', 'solid', 'ring', 'pillow', 'poly', 'blade', 'petal'))


def pedestal(M, coll, tier):
    off = math.tau / 24
    solid(M, coll, 'nebula', poly(1.22, 72), None, 0, .15, 1.0, .01, 'Underlay')
    add('primitive_torus_add', M, 'gold', (0, 0, .13), coll=coll, major_radius=1.21, minor_radius=.04, major_segments=128, minor_segments=12)
    ring(M, coll, 'ivory', 12, .96, 1.19, .06, .19, .3, gap=.04, phase=off, n=6, soft=True)          # twelve domed outer segments
    ring(M, coll, 'ivory_dark', 12, 1.05, 1.09, .2, .255, .262, gap=.1, phase=off, n=6, bevel=.006)
    add('primitive_torus_add', M, 'gold', (0, 0, .31), coll=coll, major_radius=.95, minor_radius=.04, major_segments=128, minor_segments=12)
    ring(M, coll, 'ivory', 6, .62, .93, .2, .34, .42, gap=.04, phase=0, n=8, soft=True)              # six heavy inner segments
    add('primitive_torus_add', M, 'gold', (0, 0, .43), coll=coll, major_radius=.62, minor_radius=.035, major_segments=96, minor_segments=12)
    solid(M, coll, 'nebula', poly(.62, 72), None, .2, .4, 1.0, .006, 'Well')
    for k in range(6):                                  # gold studs + crystals on the inner joints
        a = math.tau * k / 6
        add('primitive_uv_sphere_add', M, 'gold', (math.cos(a) * .78, math.sin(a) * .78, .4), coll=coll, segments=16, ring_count=8, radius=.045)
    for k in range(12):
        a = off + math.tau * k / 12
        big = k % 2 == 0
        blade(M, coll, a, 1.34 if big else 1.27, .17, .5 if big else .3, .13 if big else .09)
        b = math.tau * k / 12; p = (math.cos(b) * 1.08, math.sin(b) * 1.08)
        add('primitive_uv_sphere_add', M, 'gold', (*p, .28), (0, 0, b), (.07, .045, .022), coll=coll, segments=24, ring_count=12, radius=1)
        shard(M, coll, (*p, .3), b, .14, .04, tilt=math.radians(4))
    if tier >= 2:                                       # floating crystal pylons between the outer rays
        for k in range(6):
            a = math.tau * k / 6 + off * 2; p = Vector((math.cos(a) * .79, math.sin(a) * .79, .5))
            add('primitive_cylinder_add', M, 'gold', (p.x, p.y, .44), coll=coll, vertices=6, radius=.06, depth=.06)
            shard(M, coll, p, a, .24, .06, tilt=math.radians(55))
    if tier >= 3:                                       # outer crown of fine rays
        for k in range(24):
            a = math.tau * k / 24
            blade(M, coll, a, 1.3, .1, .22 if k % 2 else .16, .045)


def head(M, coll, tier):
    z = .34; c90 = math.radians(90)
    add('primitive_cylinder_add', M, 'nebula', (0, 0, z + .04), coll=coll, vertices=64, radius=.5, depth=.08)
    for k in (1, 2):                                    # rear petal arms (scatter side)
        petal(M, coll, c90 + math.tau * k / 3, .4, z + .12, .4, .18, .08)
    for s in (-1, 1):                                   # forward-flanking petals carrying the refractor lenses
        petal(M, coll, c90 + s * math.radians(38), .36, z + .13, .3, .15, .075)
    petal(M, coll, c90, .32, z + .12, .32, .22, .085)
    add('primitive_torus_add', M, 'gold', (0, 0, z + .18), coll=coll, major_radius=.32, minor_radius=.045, major_segments=72, minor_segments=12)
    disc = solid(M, coll, 'ivory', poly(.31, 48), None, z + .1, z + .23, .86, .03, 'Crown'); pillow(disc)
    # three-column prism lattice around a bright sun core
    for k in range(3):
        a = c90 + math.tau * k / 3; p = (math.cos(a) * .13, math.sin(a) * .13)
        col = solid(M, coll, 'crystal', [(p[0] + x, p[1] + y) for x, y in poly(.075, 6)], None, z + .2, z + .5 + .04 * (tier >= 2), 1.0, 0, 'Column')
        add('primitive_cone_add', M, 'crystal', (*p, z + .57 + .04 * (tier >= 2)), smooth=False, coll=coll, vertices=6, radius1=.075, radius2=0, depth=.14)
        g = math.radians(60) + a
        add('primitive_cone_add', M, 'gold', (math.cos(g) * .22, math.sin(g) * .22, z + .36), (0, math.radians(-18), g), (.8, 1.5, 1), bevel=.008, coll=coll, vertices=8, radius1=.05, radius2=0, depth=.28)
    add('primitive_uv_sphere_add', M, 'core', (0, 0, z + .34), coll=coll, segments=24, ring_count=12, radius=.07)
    for r in range(2 + (tier >= 2)):
        t = add('primitive_torus_add', M, 'gold', (0, 0, z + .32 + .05 * r), coll=coll, major_radius=.25 + .07 * r, minor_radius=.02, major_segments=72, minor_segments=10)
        t.rotation_euler = (math.radians(12 * r), math.radians(-7 * r), 0)
    if tier >= 3:                                       # tilted halo crown
        t = add('primitive_torus_add', M, 'gold', (0, -.04, z + .52), coll=coll, major_radius=.42, minor_radius=.028, major_segments=96, minor_segments=12)
        t.rotation_euler = (math.radians(-24), 0, 0)
        for k in range(8):
            a = math.tau * k / 8; v = Vector((math.cos(a) * .42, math.sin(a) * .42, 0)); v.rotate(Euler((math.radians(-24), 0, 0)))
            add('primitive_uv_sphere_add', M, 'lens', (v.x, v.y - .04, z + .52 + v.z), coll=coll, segments=12, ring_count=6, radius=.03)
    # Focus barrel: ivory collar, long gold barrel, bands, fins and the blue lens
    ln = .5 + .08 * (tier >= 2) + .06 * (tier >= 3); w = .1; y0 = .5
    add('primitive_uv_sphere_add', M, 'ivory', (0, y0 - .03, z + .18), coll=coll, segments=32, ring_count=16, radius=.15, scale=(1, 1, .7))
    add('primitive_cylinder_add', M, 'gold', (0, y0 + ln / 2, z + .18), (c90, 0, 0), bevel=.01, coll=coll, vertices=24, radius=w, depth=ln)
    for f in (.18, .45, .72, 1.0):
        add('primitive_torus_add', M, 'gold', (0, y0 + ln * f, z + .18), (c90, 0, 0), coll=coll, major_radius=w + .014, minor_radius=.022, major_segments=32, minor_segments=8)
    add('primitive_cylinder_add', M, 'lens', (0, y0 + ln + .012, z + .18), (c90, 0, 0), coll=coll, vertices=24, radius=w - .02, depth=.02)
    for s in (-1, 1):
        add('primitive_cone_add', M, 'gold', (s * (w + .06), y0 + ln * .3, z + .18), (0, c90, c90 * (1 - s)), (1.5, .5, 1), bevel=.006, coll=coll, vertices=8, radius1=.06, radius2=0, depth=.15)
        shard(M, coll, Vector((s * .18, y0 + .06, z + .22)), math.radians(90 - 14 * s), .34, .045, tilt=math.radians(6))
        if tier >= 3:
            shard(M, coll, Vector((s * .13, y0 + ln * .55, z + .22)), math.radians(90 - 8 * s), .3, .04, tilt=math.radians(4))
    # Scatter refractor lenses on the forward petals, angled outward
    for s in (-1, 1):
        a = c90 + s * math.radians(38); p = Vector((math.cos(a) * .58, math.sin(a) * .58, z + .2))
        add('primitive_uv_sphere_add', M, 'gold', tuple(p), (0, 0, a), (.11, .075, .05), coll=coll, segments=24, ring_count=12, radius=1)
        add('primitive_uv_sphere_add', M, 'lens', (p.x, p.y, p.z + .04), coll=coll, segments=16, ring_count=8, radius=.05)
        shard(M, coll, p + Vector((math.cos(a) * .06, math.sin(a) * .06, .02)), a, .2, .045, tilt=math.radians(8))
    # rear refractor fans
    for k in range([4, 6, 8][tier - 1]):
        side = 1 if k % 2 else -1; row = k // 2
        a = math.radians(270 + side * (14 + 14 * row))
        shard(M, coll, Vector((math.cos(a) * (.46 + .05 * row), math.sin(a) * (.46 + .05 * row), z + .2)), a, .34 + .05 * row, .055, tilt=math.radians(10))


def camera(sc, view):
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    if view == 'showcase':
        cam.data.lens = 50; cam.location = (4.2, -6.3, 4.2)
        cam.rotation_euler = (Vector((0, .05, .5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x = sc.render.resolution_y = 1254
    else:
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = 3.4; cam.location = (0, 0, 10)
        sc.render.resolution_x = sc.render.resolution_y = 512


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = Path(argv[argv.index('--out') + 1]); out.mkdir(parents=True, exist_ok=True)
    tiers = [int(t) for t in (argv[argv.index('--tier') + 1] if '--tier' in argv else '1,2,3').split(',')]
    views = (argv[argv.index('--views') + 1] if '--views' in argv else 'base,head,showcase').split(',')
    samples = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 64
    size = int(argv[argv.index('--size') + 1]) if '--size' in argv else 0
    for tier, view in [(t, v) for t in tiers for v in views]:
        sc = setup(samples); M = materials()
        base_c = bpy.data.collections.new('Pedestal'); head_c = bpy.data.collections.new('Head')
        sc.collection.children.link(base_c); sc.collection.children.link(head_c)
        if view in ('top', 'base', 'showcase'): pedestal(M, base_c, tier)
        if view in ('top', 'head', 'showcase'): head(M, head_c, tier)
        for ob in head_c.objects: ob.location *= 1.3; ob.scale *= 1.3
        if view == 'showcase':
            turn = Euler((0, 0, math.radians(-40)))
            for ob in head_c.objects: ob.location.rotate(turn); ob.rotation_euler = (turn.to_matrix() @ ob.rotation_euler.to_matrix()).to_euler()
        camera(sc, view)
        if size and view != 'showcase': sc.render.resolution_x = sc.render.resolution_y = size
        sc.render.filepath = str(out / f'PF_E{tier}_{view}.png')
        bpy.ops.render.render(write_still=True)
        print('PF_DONE', tier, view, flush=True)


if __name__ == '__main__':
    main()
