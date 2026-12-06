"""The Solar Prism hybrid Fusions: Helios Lance, Sunshard Cannon, Corona Repeater, Spectrum Barrage (Star Cannon +
Solar Prism) and Aurora Bloom, Prism Blight, Solarflare Bloom, Halo Cataclysm (Nebula Bloom + Solar Prism).

    blender -b --factory-startup --python light_fusion.py -- --tower helios|aurora|sunshard|corona|spectrum|blight|solarflare|halo --out <abs dir>
            [--tier 1,2,3] [--views base,head,showcase] [--samples 64] [--size 512]

Both reuse the Solar Prism materials and part helpers (solar_prism.py), so they sit in the same family as
Prismatic Sovereign, and each borrows the silhouette language of its other parent:

Helios Lance  - Star Cannon heritage: a compass-star pedestal (four long star points, four short) and a heavy
                lance head. A long faceted crystal spear rides between two gold rails in front of an amber sun
                disc. E2 adds collimator rings and floating crystal pylons; E3 adds solar wings, a longer spear
                and an outer ring of fine rays.
Aurora Bloom  - Nebula Bloom heritage: a round pedestal ringed by violet nebula petals and glowing toxin pods,
                and a crystal flower head. A cluster of prism crystals stands in the flower, with a green-cyan
                refractor lens at the front (the beam emitter). E2 adds a second petal layer and more pods; E3 adds a
                floating aurora halo with lens beads.
Pivot = origin, forward = +Y. The head is scaled x1.3 at render time, like Prismatic Sovereign.
"""
import math, sys, runpy
from pathlib import Path
from mathutils import Vector, Euler
import bpy

SP = runpy.run_path(str(Path(__file__).with_name('solar_prism.py')), run_name='solar_prism_lib')
setup, materials, principled, add, shard, solid, ring, pillow, poly, blade = (SP[k] for k in
    ('setup', 'materials', 'principled', 'add', 'shard', 'solid', 'ring', 'pillow', 'poly', 'blade'))
C90 = math.radians(90)
HELIOS_SPEAR = [.62, .7, .8]       # spear length per tier (read by tools/build-light-fusions.py)
AURORA_LENS_Y = .62                 # emitter lens distance in front of the pivot (head units, before x1.3)


def extra_materials(M):
    M['sun'] = principled('Sun', (1, .78, .4), .2, 0, (1.0, .62, .18), 9.0)
    M['amber'] = principled('Amber', (.9, .55, .12), .15, 0, (1.0, .5, .08), 2.2, coat=.6)
    M['violet'] = principled('Violet', (.34, .16, .62), .35, .1, (.3, .08, .7), .35, coat=.6)
    M['violet_dark'] = principled('VioletShade', (.16, .07, .32), .4, 0, (.18, .04, .45), .25, coat=.5)
    M['toxin'] = principled('Toxin', (.2, .75, .32), .15, 0, (.12, .9, .38), 1.6)
    M['aurora_lens'] = principled('AuroraLens', (.4, .95, .8), .02, 0, (.2, .95, .7), 2.6)
    for i, c in enumerate(SPECTRUM):                    # Spectrum Barrage emitter beads
        M[f'spec{i}'] = principled(f'Spectrum{i}', c, .05, 0, c, 1.4)
    M['ember'] = principled('Ember', (.95, .35, .08), .25, 0, (1.0, .32, .05), 2.4, coat=.5)
    M['blight'] = principled('Blight', (.3, .85, .25), .1, 0, (.2, .95, .2), 1.4)
    M['halo'] = principled('HaloLight', (.88, .78, 1), .05, 0, (.78, .6, 1.0), 4.0)
    return M


SPECTRUM = [(1, .35, .35), (1, .8, .3), (.4, 1, .45), (.35, .8, 1), (.75, .5, 1)]


def vpetal(M, coll, a, r, z, length, width, height, mat='violet', trim='gold', tilt=0.0):
    """Petal arm in any material with a gold rim tucked underneath (Nebula Bloom petals are violet)."""
    c = (math.cos(a) * r, math.sin(a) * r)
    add('primitive_uv_sphere_add', M, mat, (*c, z), (0, -tilt, a), (length, width, height), coll=coll, segments=32, ring_count=16, radius=1)
    if trim: add('primitive_uv_sphere_add', M, trim, (*c, z - height * .35), (0, -tilt, a), (length * 1.08, width * 1.22, height * .7), coll=coll, segments=32, ring_count=16, radius=1)


# ---------------------------------------------------------------- Helios Lance
def helios_pedestal(M, coll, tier):
    solid(M, coll, 'nebula', poly(1.18, 8, math.tau / 16), None, 0, .15, 1.0, .01, 'Underlay')
    add('primitive_torus_add', M, 'gold', (0, 0, .13), coll=coll, major_radius=1.1, minor_radius=.04, major_segments=128, minor_segments=12)
    ring(M, coll, 'ivory', 8, .9, 1.12, .06, .2, .3, gap=.045, phase=math.tau / 16, n=6, soft=True)
    add('primitive_torus_add', M, 'gold', (0, 0, .31), coll=coll, major_radius=.88, minor_radius=.04, major_segments=128, minor_segments=12)
    ring(M, coll, 'ivory_dark', 8, .58, .86, .2, .34, .4, gap=.04, phase=0, n=6, soft=True)
    add('primitive_torus_add', M, 'gold', (0, 0, .42), coll=coll, major_radius=.58, minor_radius=.035, major_segments=96, minor_segments=12)
    solid(M, coll, 'nebula', poly(.58, 64), None, .2, .4, 1.0, .006, 'Well')
    for k in range(8):                                   # compass star: four long points, four short
        a = math.tau * k / 8 + math.tau / 16 * 0; big = k % 2 == 0
        blade(M, coll, a + math.tau / 16, 1.5 if big else 1.3, .2, .62 if big else .32, .16 if big else .1)
        b = math.tau * k / 8; p = (math.cos(b) * .74, math.sin(b) * .74)
        add('primitive_uv_sphere_add', M, 'amber', (*p, .42), coll=coll, segments=16, ring_count=8, radius=.05)
    if tier >= 2:                                        # floating crystal pylons on the long points
        for k in range(4):
            a = math.tau * k / 4 + math.tau / 16; p = Vector((math.cos(a) * 1.0, math.sin(a) * 1.0, .5))
            add('primitive_cylinder_add', M, 'gold', (p.x, p.y, .4), coll=coll, vertices=6, radius=.06, depth=.08)
            shard(M, coll, p, a, .28, .065, tilt=math.radians(60))
    if tier >= 3:                                        # outer ring of fine rays
        for k in range(16):
            a = math.tau * k / 16
            blade(M, coll, a, 1.26, .1, .2 if k % 2 else .14, .04)


def helios_head(M, coll, tier):
    z = .34
    add('primitive_cylinder_add', M, 'nebula', (0, 0, z + .04), coll=coll, vertices=64, radius=.46, depth=.08)
    for s in (-1, 1):                                    # heavy shoulder petals either side of the lance
        vpetal(M, coll, C90 + s * math.radians(72), .3, z + .12, .34, .18, .085, mat='ivory')
        vpetal(M, coll, C90 + s * math.radians(140), .32, z + .12, .3, .14, .075, mat='ivory')
    # amber sun disc at the rear of the lance, ringed by short gold rays
    add('primitive_torus_add', M, 'gold', (0, 0, z + .2), coll=coll, major_radius=.24, minor_radius=.04, major_segments=72, minor_segments=12)
    disc = solid(M, coll, 'amber', poly(.22, 48), None, z + .1, z + .26, .8, .02, 'SunDisc'); pillow(disc)
    add('primitive_uv_sphere_add', M, 'sun', (0, 0, z + .3), coll=coll, segments=24, ring_count=12, radius=.08)
    for k in range(10):
        a = math.tau * k / 10 + C90
        if abs(math.sin(a) - 1) < .2: continue           # leave the front open for the lance
        blade(M, coll, a, .36, z + .2, .14 if k % 2 else .2, .045)
    # two gold rails carrying the crystal spear
    ln = HELIOS_SPEAR[tier - 1]; y0 = .26
    for s in (-1, 1):                                    # gold rails either side of the spear, tipped with prongs
        add('primitive_cube_add', M, 'gold', (s * .13, y0 + ln * .45, z + .16), (0, 0, 0), (.032, ln * .45, .03), bevel=.01, coll=coll, size=2)
        add('primitive_cone_add', M, 'gold', (s * .13, y0 + ln * .9 + .06, z + .16), (-C90, 0, 0), (1, 1, 1), bevel=.006, coll=coll, vertices=8, radius1=.036, radius2=0, depth=.12)
        add('primitive_uv_sphere_add', M, 'gold', (s * .13, y0 + .02, z + .17), coll=coll, segments=16, ring_count=8, radius=.05)
    shard(M, coll, Vector((0, y0 + ln * .5, z + .27)), C90, ln * 1.05, .095, tilt=0)          # the lance crystal
    add('primitive_cone_add', M, 'gold', (0, y0 + .02, z + .27), (-C90, 0, 0), (1, .7, 1), bevel=.006, coll=coll, vertices=6, radius1=.1, radius2=.06, depth=.08)
    for f in ((.5,) if tier == 1 else (.32, .68)):       # collimator rings clasping spear and rails
        add('primitive_torus_add', M, 'gold', (0, y0 + ln * f, z + .22), (C90, 0, 0), (1.3, 1, .8), coll=coll, major_radius=.13, minor_radius=.022, major_segments=48, minor_segments=8)
        if tier >= 2:
            for s in (-1, 1): add('primitive_uv_sphere_add', M, 'lens', (s * .17, y0 + ln * f, z + .22), coll=coll, segments=10, ring_count=6, radius=.026)
    if tier >= 3:                                        # solar wings sweeping back from the shoulders
        for s in (-1, 1):
            for k, (ang, r, l) in enumerate(((128, .42, .44), (150, .4, .38), (170, .36, .3))):
                shard(M, coll, Vector((math.cos(math.radians(90 + s * ang)) * r, math.sin(math.radians(90 + s * ang)) * r, z + .22)),
                      math.radians(90 + s * ang), l, .05, tilt=math.radians(8), mat='crystal' if k else 'amber')
    for k in range(2 + 2 * (tier >= 2)):                 # rear refractor fins
        side = 1 if k % 2 else -1; row = k // 2; a = math.radians(270 + side * (20 + 16 * row))
        shard(M, coll, Vector((math.cos(a) * .4, math.sin(a) * .4, z + .2)), a, .26, .05, tilt=math.radians(10))


# ---------------------------------------------------------------- Aurora Bloom
def aurora_pedestal(M, coll, tier):
    solid(M, coll, 'nebula', poly(1.18, 72), None, 0, .15, 1.0, .01, 'Underlay')
    add('primitive_torus_add', M, 'gold', (0, 0, .13), coll=coll, major_radius=1.15, minor_radius=.04, major_segments=128, minor_segments=12)
    for k in range(10):                                  # ring of violet nebula petals lying outward
        a = math.tau * k / 10 + math.tau / 20
        vpetal(M, coll, a, .9, .2, .3, .17, .07, mat='violet_dark' if k % 2 else 'violet')
    ring(M, coll, 'ivory', 6, .55, .8, .18, .34, .4, gap=.04, phase=0, n=8, soft=True)
    add('primitive_torus_add', M, 'gold', (0, 0, .34), coll=coll, major_radius=.81, minor_radius=.035, major_segments=96, minor_segments=12)
    add('primitive_torus_add', M, 'gold', (0, 0, .42), coll=coll, major_radius=.55, minor_radius=.035, major_segments=96, minor_segments=12)
    solid(M, coll, 'nebula', poly(.55, 64), None, .2, .4, 1.0, .006, 'Well')
    pods = 5 if tier == 1 else 10
    for k in range(pods):                                # glowing toxin seed pods in gold cups between the petals
        a = math.tau * k / pods; p = (math.cos(a) * 1.04, math.sin(a) * 1.04)
        add('primitive_uv_sphere_add', M, 'gold', (*p, .22), coll=coll, segments=16, ring_count=8, radius=.075, scale=(1, 1, .55))
        add('primitive_uv_sphere_add', M, 'toxin', (*p, .27), coll=coll, segments=16, ring_count=8, radius=.055)
    if tier >= 3:                                        # crystal sprouts between the petals
        for k in range(10):
            a = math.tau * k / 10
            shard(M, coll, Vector((math.cos(a) * .86, math.sin(a) * .86, .34)), a, .24, .045, tilt=math.radians(40))


def aurora_head(M, coll, tier):
    z = .34
    add('primitive_cylinder_add', M, 'nebula', (0, 0, z + .04), coll=coll, vertices=64, radius=.48, depth=.08)
    n = 6
    for k in range(n):                                   # the flower: six violet petals (front one parted for the lens)
        a = C90 + math.tau * k / n + math.tau / (2 * n)
        vpetal(M, coll, a, .3, z + .13, .32, .16, .08, mat='violet' if k % 2 else 'violet_dark', tilt=math.radians(-10))
    if tier >= 2:                                        # second, inner layer of ivory petals
        for k in range(n):
            a = C90 + math.tau * k / n
            if abs(math.sin(a) - 1) < .1: continue
            vpetal(M, coll, a, .22, z + .2, .22, .11, .06, mat='ivory', tilt=math.radians(-18))
    add('primitive_torus_add', M, 'gold', (0, 0, z + .2), coll=coll, major_radius=.2, minor_radius=.035, major_segments=64, minor_segments=10)
    # prism crystal cluster standing in the flower, toxin core at its heart
    add('primitive_uv_sphere_add', M, 'toxin', (0, 0, z + .3), coll=coll, segments=24, ring_count=12, radius=.1)
    for k in range(5 + 2 * (tier >= 2)):
        a = math.tau * k / (5 + 2 * (tier >= 2)); r = .12
        shard(M, coll, Vector((math.cos(a) * r, math.sin(a) * r, z + .38)), a, .36 + .06 * (k % 2), .07, tilt=math.radians(50))
    # front refractor: gold arm with the green-cyan emitter lens (beam origin)
    y = AURORA_LENS_Y
    add('primitive_cube_add', M, 'gold', (0, y * .6, z + .22), (0, 0, 0), (.045, y * .3, .035), bevel=.01, coll=coll, size=2)
    add('primitive_uv_sphere_add', M, 'gold', (0, y - .03, z + .22), coll=coll, segments=24, ring_count=12, radius=1, scale=(.13, .1, .06))
    add('primitive_uv_sphere_add', M, 'aurora_lens', (0, y, z + .27), coll=coll, segments=16, ring_count=8, radius=.07)
    for s in (-1, 1):                                    # refractor wings either side of the lens
        shard(M, coll, Vector((s * .12, y - .06, z + .24)), C90 + s * math.radians(35), .24, .05, tilt=math.radians(10))
    if tier >= 3:                                        # floating aurora halo with lens beads
        t = add('primitive_torus_add', M, 'gold', (0, 0, z + .5), coll=coll, major_radius=.38, minor_radius=.024, major_segments=96, minor_segments=12)
        t.rotation_euler = (math.radians(-18), 0, 0)
        for k in range(9):
            a = math.tau * k / 9; v = Vector((math.cos(a) * .38, math.sin(a) * .38, 0)); v.rotate(Euler((math.radians(-18), 0, 0)))
            add('primitive_uv_sphere_add', M, 'aurora_lens' if k % 3 else 'toxin', (v.x, v.y, z + .5 + v.z), coll=coll, segments=12, ring_count=6, radius=.032)


# ---------------------------------------------------------------- shared pedestals for the build-specific hybrids
def star_pedestal(M, coll, tier, points=8, gem='amber', long=1.5, short=1.3):
    """Star Cannon heritage: octagonal plinth with a compass star (four long points, four short)."""
    solid(M, coll, 'nebula', poly(1.18, 8, math.tau / 16), None, 0, .15, 1.0, .01, 'Underlay')
    add('primitive_torus_add', M, 'gold', (0, 0, .13), coll=coll, major_radius=1.1, minor_radius=.04, major_segments=128, minor_segments=12)
    ring(M, coll, 'ivory', 8, .9, 1.12, .06, .2, .3, gap=.045, phase=math.tau / 16, n=6, soft=True)
    ring(M, coll, 'ivory_dark', 8, .58, .86, .2, .34, .4, gap=.04, phase=0, n=6, soft=True)
    add('primitive_torus_add', M, 'gold', (0, 0, .42), coll=coll, major_radius=.58, minor_radius=.035, major_segments=96, minor_segments=12)
    solid(M, coll, 'nebula', poly(.58, 64), None, .2, .4, 1.0, .006, 'Well')
    for k in range(points):
        a = math.tau * k / points; big = k % 2 == 0
        blade(M, coll, a + math.tau / (2 * points), long if big else short, .2, .6 if big else .3, .15 if big else .1)
        p = (math.cos(a) * .74, math.sin(a) * .74)
        add('primitive_uv_sphere_add', M, gem, (*p, .42), coll=coll, segments=16, ring_count=8, radius=.05)
    if tier >= 2:
        for k in range(4):
            a = math.tau * k / 4 + math.tau / 16; p = Vector((math.cos(a) * 1.0, math.sin(a) * 1.0, .5))
            add('primitive_cylinder_add', M, 'gold', (p.x, p.y, .4), coll=coll, vertices=6, radius=.06, depth=.08)
            shard(M, coll, p, a, .26, .06, tilt=math.radians(60))
    if tier >= 3:
        for k in range(16): blade(M, coll, math.tau * k / 16, 1.26, .1, .2 if k % 2 else .14, .04)


def bloom_pedestal(M, coll, tier, petal=('violet', 'violet_dark'), pod='toxin'):
    """Nebula Bloom heritage: round plinth ringed by petals with glowing pods in gold cups."""
    solid(M, coll, 'nebula', poly(1.18, 72), None, 0, .15, 1.0, .01, 'Underlay')
    add('primitive_torus_add', M, 'gold', (0, 0, .13), coll=coll, major_radius=1.15, minor_radius=.04, major_segments=128, minor_segments=12)
    for k in range(10):
        vpetal(M, coll, math.tau * k / 10 + math.tau / 20, .9, .2, .3, .17, .07, mat=petal[k % 2])
    ring(M, coll, 'ivory', 6, .55, .8, .18, .34, .4, gap=.04, phase=0, n=8, soft=True)
    add('primitive_torus_add', M, 'gold', (0, 0, .34), coll=coll, major_radius=.81, minor_radius=.035, major_segments=96, minor_segments=12)
    add('primitive_torus_add', M, 'gold', (0, 0, .42), coll=coll, major_radius=.55, minor_radius=.035, major_segments=96, minor_segments=12)
    solid(M, coll, 'nebula', poly(.55, 64), None, .2, .4, 1.0, .006, 'Well')
    pods = 5 if tier == 1 else 10
    for k in range(pods):
        a = math.tau * k / pods; p = (math.cos(a) * 1.04, math.sin(a) * 1.04)
        add('primitive_uv_sphere_add', M, 'gold', (*p, .22), coll=coll, segments=16, ring_count=8, radius=.075, scale=(1, 1, .55))
        add('primitive_uv_sphere_add', M, pod, (*p, .27), coll=coll, segments=16, ring_count=8, radius=.055)
    if tier >= 3:
        for k in range(10):
            a = math.tau * k / 10
            shard(M, coll, Vector((math.cos(a) * .86, math.sin(a) * .86, .34)), a, .24, .045, tilt=math.radians(40))


def turret_plate(M, coll, z, r=.46):
    add('primitive_cylinder_add', M, 'nebula', (0, 0, z + .04), coll=coll, vertices=64, radius=r, depth=.08)
    add('primitive_torus_add', M, 'gold', (0, 0, z + .08), coll=coll, major_radius=r - .02, minor_radius=.025, major_segments=96, minor_segments=10)


# ---------------------------------------------------------------- Sunshard Cannon (Star 5-2 + Prism 2-5)
def sunshard_head(M, coll, tier):
    """One fat crystal-clad mortar barrel loaded with an amber sun shell; spare shards racked along the sides."""
    z = .34; turret_plate(M, coll, z, .48)
    for s in (-1, 1):
        vpetal(M, coll, C90 + s * math.radians(100), .3, z + .12, .3, .17, .085, mat='ivory')
    ln = .5 + .06 * (tier - 1)
    add('primitive_cylinder_add', M, 'gold', (0, .12 + ln / 2, z + .2), (-C90, 0, 0), coll=coll, vertices=10, radius=.17, depth=ln, bevel=.01)
    add('primitive_cylinder_add', M, 'nebula', (0, .12 + ln / 2 + .02, z + .2), (-C90, 0, 0), coll=coll, vertices=10, radius=.135, depth=ln + .02)
    for k in range(6):                                   # crystal cladding around the barrel
        a = math.tau * k / 6
        shard(M, coll, Vector((math.cos(a) * .17, .14 + ln * .5, z + .2 + math.sin(a) * .1)), C90, ln * .9, .05, tilt=0)
    for f in (.15, .95):
        add('primitive_torus_add', M, 'gold', (0, .12 + ln * f, z + .2), (C90, 0, 0), coll=coll, major_radius=.17, minor_radius=.03, major_segments=48, minor_segments=8)
    add('primitive_uv_sphere_add', M, 'sun', (0, .14 + ln, z + .22), coll=coll, segments=24, ring_count=12, radius=.1)   # the loaded shell
    add('primitive_uv_sphere_add', M, 'amber', (0, -.12, z + .24), coll=coll, segments=24, ring_count=12, radius=.16)
    for s in (-1, 1):                                    # shard racks
        for k in range(2 + (tier >= 2) + (tier >= 3)):
            shard(M, coll, Vector((s * (.3 + .02 * k), -.1 + k * .12, z + .2)), C90 + s * math.radians(12), .26, .05, tilt=math.radians(20),
                  mat='crystal' if k % 2 else 'amber')
    if tier >= 3:
        for k in range(8):
            a = C90 + math.tau * k / 8 + math.tau / 16
            if abs(math.sin(a) - 1) < .3: continue
            blade(M, coll, a, .5, z + .14, .16, .045)


# ---------------------------------------------------------------- Corona Repeater (Star 2-5 + Prism 5-2)
def corona_head(M, coll, tier):
    """Twin slim gold barrels with crystal tips in front of a burning corona disc of short rays."""
    z = .34; turret_plate(M, coll, z, .44)
    add('primitive_torus_add', M, 'gold', (0, -.06, z + .2), coll=coll, major_radius=.22, minor_radius=.035, major_segments=72, minor_segments=12)
    disc = solid(M, coll, 'ember', [(x, y - .06) for x, y in poly(.2, 48)], None, z + .1, z + .26, .8, .02, 'Corona'); pillow(disc)
    add('primitive_uv_sphere_add', M, 'sun', (0, -.06, z + .3), coll=coll, segments=24, ring_count=12, radius=.08)
    rays = 12 + 4 * (tier >= 3)
    for k in range(rays):
        a = math.tau * k / rays
        if abs(math.sin(a) - 1) < .45: continue
        blade(M, coll, a, .36, z + .2, .12 if k % 2 else .18, .04, mat='gold' if k % 2 else 'amber')
    ln = .5 + .06 * (tier - 1)
    for s in (-1, 1):
        x = s * .09
        add('primitive_cylinder_add', M, 'gold', (x, .1 + ln / 2, z + .24), (-C90, 0, 0), coll=coll, vertices=12, radius=.05, depth=ln, bevel=.006)
        shard(M, coll, Vector((x, .12 + ln + .04, z + .24)), C90, .16, .045, tilt=0)
        for f in (.3, .7):
            add('primitive_torus_add', M, 'gold', (x, .1 + ln * f, z + .24), (C90, 0, 0), coll=coll, major_radius=.06, minor_radius=.016, major_segments=32, minor_segments=8)
        if tier >= 2:                                    # heat fins
            for f in (.25, .45, .65):
                add('primitive_cube_add', M, 'amber', (x + s * .07, .1 + ln * f, z + .24), (0, 0, 0), (.035, .012, .05), bevel=.004, coll=coll, size=2)
    shard(M, coll, Vector((0, .14 + ln * .5, z + .3)), C90, ln * .8, .035, tilt=0)   # sight crystal between the barrels


# ---------------------------------------------------------------- Spectrum Barrage (Star 2-5 + Prism 2-5)
def spectrum_head(M, coll, tier):
    """A big triangular prism splits light into a fan of short coloured emitter tubes (3, E3: 5)."""
    z = .34; turret_plate(M, coll, z, .46)
    tri = solid(M, coll, 'crystal', [(0, .3), (-.26, -.12), (.26, -.12)], None, z + .08, z + .34, .85, .02, 'Prism'); pillow(tri, 2)
    for p in ((0, .3), (-.26, -.12), (.26, -.12)):
        add('primitive_uv_sphere_add', M, 'gold', (*p, z + .3), coll=coll, segments=16, ring_count=8, radius=.05)
    add('primitive_uv_sphere_add', M, 'core', (0, .05, z + .38), coll=coll, segments=20, ring_count=10, radius=.06)
    n = 5 if tier >= 3 else 3; spread = 18 if n == 3 else 14; ln = .36 + .04 * (tier - 1)
    for i in range(n):
        a = C90 + math.radians(spread * (i - (n - 1) / 2)); d = Vector((math.cos(a), math.sin(a), 0)); o = Vector((0, .28, z + .24))
        mid = o + d * ln / 2; end = o + d * ln
        add('primitive_cylinder_add', M, 'gold', tuple(mid), (C90, 0, a - C90), coll=coll, vertices=10, radius=.05, depth=ln, bevel=.006)
        add('primitive_uv_sphere_add', M, f'spec{i % 5 if n == 5 else (0, 2, 3)[i]}', tuple(end), coll=coll, segments=14, ring_count=7, radius=.065)
    for s in (-1, 1):
        shard(M, coll, Vector((s * .32, -.05, z + .2)), C90 + s * math.radians(120), .28, .05, tilt=math.radians(15))
        if tier >= 2: shard(M, coll, Vector((s * .26, -.26, z + .2)), C90 + s * math.radians(150), .24, .045, tilt=math.radians(15))


# ---------------------------------------------------------------- Prism Blight (Bloom 5-2 + Prism 2-5)
def blight_head(M, coll, tier):
    """A poisoned flower with a toxin crystal at its heart and a fan of thin splitter crystals (one per beam)."""
    z = .34; turret_plate(M, coll, z, .48)
    for k in range(6):
        a = C90 + math.tau * k / 6 + math.tau / 12
        vpetal(M, coll, a, .3, z + .13, .3, .15, .08, mat='violet' if k % 2 else 'violet_dark', tilt=math.radians(-10))
    add('primitive_torus_add', M, 'gold', (0, 0, z + .2), coll=coll, major_radius=.2, minor_radius=.035, major_segments=64, minor_segments=10)
    add('primitive_uv_sphere_add', M, 'blight', (0, 0, z + .3), coll=coll, segments=24, ring_count=12, radius=.12)
    for k in range(5):
        a = math.tau * k / 5
        shard(M, coll, Vector((math.cos(a) * .1, math.sin(a) * .1, z + .36)), a, .26, .06, tilt=math.radians(55), mat='crystal')
    n = (4, 5, 7)[tier - 1]
    for i in range(n):                                   # splitter crystals fanned forward
        a = C90 + math.radians(14 * (i - (n - 1) / 2))
        shard(M, coll, Vector((math.cos(a) * .36, math.sin(a) * .36, z + .26)), a, .38 if i == (n - 1) // 2 else .3, .06, tilt=math.radians(6),
              mat='crystal' if i % 2 else 'aurora_lens')
    add('primitive_uv_sphere_add', M, 'blight', (0, .58, z + .27), coll=coll, segments=14, ring_count=7, radius=.06)


# ---------------------------------------------------------------- Solarflare Bloom (Bloom 2-5 + Prism 5-2)
def solarflare_head(M, coll, tier):
    """A sun flower: amber petals around a pod launcher cup, with a long marking-lens arm to the front."""
    z = .34; turret_plate(M, coll, z, .48)
    for k in range(8):
        a = C90 + math.tau * k / 8 + math.tau / 16
        vpetal(M, coll, a, .3, z + .12, .28, .13, .07, mat='amber' if k % 2 else 'ivory', tilt=math.radians(-12))
    add('primitive_cylinder_add', M, 'gold', (0, -.04, z + .24), coll=coll, vertices=24, radius=.16, depth=.14, bevel=.01)
    add('primitive_cylinder_add', M, 'nebula', (0, -.04, z + .3), coll=coll, vertices=24, radius=.12, depth=.04)
    for k in range(1 + (tier >= 3)):                     # loaded sun pods
        add('primitive_uv_sphere_add', M, 'sun', (k * .1 - .05 * (tier >= 3), -.04, z + .34), coll=coll, segments=20, ring_count=10, radius=.08)
    y = .62
    add('primitive_cube_add', M, 'gold', (0, y * .55, z + .24), (0, 0, 0), (.04, y * .3, .032), bevel=.01, coll=coll, size=2)
    add('primitive_torus_add', M, 'gold', (0, y - .02, z + .26), (C90, 0, 0), coll=coll, major_radius=.075, minor_radius=.02, major_segments=40, minor_segments=8)
    add('primitive_uv_sphere_add', M, 'lens', (0, y, z + .26), coll=coll, segments=16, ring_count=8, radius=.06)
    for s in (-1, 1):
        shard(M, coll, Vector((s * .1, y - .1, z + .24)), C90 + s * math.radians(30), .2, .04, tilt=math.radians(10), mat='amber')
    if tier >= 2:
        for k in range(10):
            a = math.tau * k / 10 + C90
            if abs(math.sin(a) - 1) < .3: continue
            blade(M, coll, a, .5, z + .14, .14, .04)


# ---------------------------------------------------------------- Halo Cataclysm (Bloom 2-5 + Prism 2-5)
def halo_head(M, coll, tier):
    """A big seed of light cradled in a standing gold halo ringed with crystal rays, short mortar cup in front."""
    z = .34; turret_plate(M, coll, z, .48)
    for k in range(6):
        a = C90 + math.tau * k / 6
        vpetal(M, coll, a, .3, z + .12, .3, .16, .08, mat='violet' if k % 2 else 'ivory', tilt=math.radians(-10))
    add('primitive_uv_sphere_add', M, 'halo', (0, 0, z + .32), coll=coll, segments=28, ring_count=14, radius=.16)
    add('primitive_torus_add', M, 'gold', (0, 0, z + .3), coll=coll, major_radius=.26, minor_radius=.035, major_segments=96, minor_segments=12)
    rays = (8, 8, 12)[tier - 1]
    for k in range(rays):
        a = math.tau * k / rays + C90
        shard(M, coll, Vector((math.cos(a) * .36, math.sin(a) * .36, z + .3)), a, .2 + .04 * (k % 2), .04, tilt=math.radians(8),
              mat='crystal' if k % 2 else 'aurora_lens')
    add('primitive_cylinder_add', M, 'gold', (0, .5, z + .24), coll=coll, vertices=16, radius=.08, depth=.12, bevel=.008)
    add('primitive_uv_sphere_add', M, 'halo', (0, .5, z + .3), coll=coll, segments=14, ring_count=7, radius=.055)
    if tier >= 2:
        t = add('primitive_torus_add', M, 'gold', (0, 0, z + .5), coll=coll, major_radius=.34, minor_radius=.022, major_segments=96, minor_segments=12)
        t.rotation_euler = (math.radians(-18), 0, 0)
    if tier >= 3:
        for k in range(6):
            a = math.tau * k / 6; v = Vector((math.cos(a) * .34, math.sin(a) * .34, 0)); v.rotate(Euler((math.radians(-18), 0, 0)))
            add('primitive_uv_sphere_add', M, 'halo', (v.x, v.y, z + .5 + v.z), coll=coll, segments=12, ring_count=6, radius=.03)


TOWERS = {'helios': ('HL', helios_pedestal, helios_head), 'aurora': ('AB', aurora_pedestal, aurora_head),
          'sunshard': ('SS', lambda M, c, t: star_pedestal(M, c, t, gem='amber'), sunshard_head),
          'corona': ('CR', lambda M, c, t: star_pedestal(M, c, t, gem='ember', long=1.45, short=1.32), corona_head),
          'spectrum': ('SB', lambda M, c, t: star_pedestal(M, c, t, gem='lens'), spectrum_head),
          'blight': ('PB', lambda M, c, t: bloom_pedestal(M, c, t, ('violet', 'violet_dark'), 'blight'), blight_head),
          'solarflare': ('SF', lambda M, c, t: bloom_pedestal(M, c, t, ('violet', 'amber'), 'sun'), solarflare_head),
          'halo': ('HC', lambda M, c, t: bloom_pedestal(M, c, t, ('violet', 'ivory_dark'), 'halo'), halo_head)}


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
    arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    prefix, pedestal, head = TOWERS[arg('--tower', 'helios')]
    out = Path(arg('--out', '')); out.mkdir(parents=True, exist_ok=True)
    tiers = [int(t) for t in arg('--tier', '1,2,3').split(',')]
    views = arg('--views', 'base,head,showcase').split(',')
    samples = int(arg('--samples', '64')); size = int(arg('--size', '0'))
    for tier, view in [(t, v) for t in tiers for v in views]:
        sc = setup(samples); M = extra_materials(materials())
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
        sc.render.filepath = str(out / f'{prefix}_E{tier}_{view}.png')
        bpy.ops.render.render(write_still=True)
        print('LF_DONE', prefix, tier, view, flush=True)


if __name__ == '__main__':
    main()
