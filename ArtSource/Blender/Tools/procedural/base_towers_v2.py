"""Star Cannon (Tower 01) and Nebula Bloom (Tower 02) rebuilt in the Solar Prism style (redesign V2, preview stage).

    blender -b --factory-startup --python base_towers_v2.py -- --tower star|nebula --out <abs dir>
            [--state 0_0,5_2] [--views top,base,head,showcase,hero,layers] [--samples 64] [--size 352]
    layers: one top-down render per game-rig part (SC: base, housing, barrel0, barrel1; NB: base, head, core).

Goal: keep each tower's original silhouette and features, but build it from the same materials, part helpers,
lighting and painted finish as Solar Prism (solar_prism.py / solar_prism_post.py), so the three base towers read as
one family.

Star Cannon  - static round ivory dial: four big gold compass points (crystal diamonds on the side points), four
               small gold arrowheads on the diagonals, starry enamel well. Rotating head: a long ivory barrel with a
               blue starry channel and a glowing muzzle lens, a violet core orb at its root, ivory wing plates with
               blue crystal fins, a gold rear point.
               Path 1 (Stellar Destruction): thicker, gold-banded barrel and more crystals; 5 = heavy segmented lance.
               Path 2 (Celestial Barrage): faster look; 3+ adds the twin side barrels, 5 a central crystal spike.
Nebula Bloom - lotus: eight outer ivory petals with gold rims and crystal insets, an inner petal ring, a violet
               nebula bowl with a gold rim and a core orb.
               Path 1 (Toxic Sporebloom): clusters of glowing seed pods; 3+ a violet crystal lotus rises in the bowl.
               Path 2 (Cataclysm Bloom): crystal-inlaid outer petals; 3+ an ornate gold ring and a wider bowl.
State "P1_P2" selects upgrade geometry. Pivot = origin, forward = +Y.
"""
import math, sys, runpy
from pathlib import Path
from mathutils import Vector, Euler
import bpy

SP = runpy.run_path(str(Path(__file__).with_name('solar_prism.py')), run_name='solar_prism_lib')
setup, materials, principled, add, shard, solid, ring, pillow, poly, blade, petal = (SP[k] for k in
    ('setup', 'materials', 'principled', 'add', 'shard', 'solid', 'ring', 'pillow', 'poly', 'blade', 'petal'))
C90 = math.radians(90)
HERO = {'on': False}                  # set for the shop hero shot: deeper petal cups, taller staging
ROLE = {}                             # --views layers: role name -> collection, so the game rig gets separate parts


def rc(coll, role):
    """Collection for a rig role (barrel0/barrel1/head/core) when rendering layers, else the caller's."""
    return ROLE.get(role, coll)


def deep_crystal():
    """Saturated blue crystal like the painted Star Cannon shards (Solar Prism's crystal, pushed deeper)."""
    m = principled('CrystalDeep', (.02, .02, .4), .08, 0, None, 0, coat=.5, spec=.7); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .35
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (.05, .03, .6, 1); ramp.color_ramp.elements[1].color = (.12, .3, 1.0, 1)
    nt.links.new(lw.outputs['Facing'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .85
    return m


def extra(M, deep=True):
    M['violet'] = principled('Violet', (.34, .16, .62), .35, .1, (.3, .08, .7), .35, coat=.6)
    M['orb'] = principled('VioletOrb', (.25, .15, .9), .1, 0, (.32, .22, 1.0), 1.1, coat=.8)
    M['pod'] = principled('SeedPod', (.3, .22, .95), .12, 0, (.32, .3, 1.0), .7, coat=.8)
    if deep: M['crystal'] = deep_crystal()
    if HERO['on']:
        for k in ('crystal', 'orb', 'pod'):
            b = M[k].node_tree.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value *= 1.8
    M['channel'] = M['nebula']
    M['petal'] = principled('PetalIvory', (.8, .77, .74), .42, 0, coat=.35)
    return M


def gem(M, coll, x, y, z, a, size, mat='crystal'):
    """Flat diamond crystal set in a gold bezel (the Star Cannon point insets)."""
    add('primitive_cone_add', M, 'gold', (x, y, z), (0, 0, a), (1.5, .9, .35), bevel=.006, smooth=False, coll=coll, vertices=4, radius1=size * 1.25, radius2=size * .5, depth=size * .5)
    add('primitive_cone_add', M, mat, (x, y, z + size * .2), (0, 0, a), (1.5, .9, .45), smooth=False, coll=coll, vertices=4, radius1=size, radius2=0, depth=size * .9)


def rot(pts, a, ox=0.0, oy=0.0):
    c, s = math.cos(a), math.sin(a)
    return [(ox + x * c - y * s, oy + x * s + y * c) for x, y in pts]


def arrow(M, coll, a, r, length, width, z, height, mat='gold', notch=.06):
    """Flat ridged arrowhead plate pointing outward along angle a (Star Cannon compass point)."""
    ob = solid(M, coll, mat, rot([(r - notch, 0), (r, -width), (r + length, 0), (r, width)], a), None, z, z + height, .35, .01, 'Arrow')
    return pillow(ob, 2)


def shell(M, coll, mat, L, W, point, z0, thick, rise=.55, curl=.22, edge='gold'):
    """Curved petal surface: the sides rise into a cup and the tip curls up; given thickness and smoothed, so it reads
    as a real carved petal from any angle (top view and the shop hero shot)."""
    import bmesh
    nu, nv = 16, 10; bm = bmesh.new(); grid = []
    for i in range(nu + 1):
        u = i / nu; w = W * math.sin(math.pi * min(1, u / point)) ** .7 * (1 - max(0, u - .4) / .6 * .25) if u < 1 else 0.0
        row = []
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            row.append(bm.verts.new((L * u, w * v, z0 + rise * W * v * v * (w / W) + curl * L * u * u)))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            f.material_index = 1 if edge and (j in (0, nv - 1) or i >= nu - 2) else 0   # thin gold band along the edge
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new('Petal'); bm.to_mesh(me); bm.free(); me.materials.append(M[mat]); me.materials.append(M[edge or mat])
    ob = bpy.data.objects.new('Petal', me); coll.objects.link(ob)
    for f in me.polygons: f.use_smooth = True
    so = ob.modifiers.new('Thick', 'SOLIDIFY'); so.thickness = max(thick, .02); so.offset = -1; so.material_offset_rim = 1
    ss = ob.modifiers.new('Smooth', 'SUBSURF'); ss.levels = ss.render_levels = 1
    return ob


def leaf(M, coll, a, r0, length, width, z, height, mat='ivory', trim='gold', point=.85, cup=14, rib='gold'):
    """Pointed lotus petal cupped upward by `cup` degrees: rounded base at r0, widest near 40%, sharp tip; gold rim
    underneath and a raised midrib, so light rolls across it like the carved Solar Prism plates."""
    def outline(L, W):
        pts = []
        for i in range(13):
            k = i / 12; w = W * math.sin(math.pi * min(1, k / point)) ** .7 * (1 - max(0, k - .4) / .6 * .25)
            pts.append((L * k, w))
        return pts + [(x, -y) for x, y in reversed(pts[1:-1])]
    parts = []
    rise, curl = (.55, .22) if HERO['on'] else (.2, .08)        # shallow cups on the map, deep cups in the hero shot
    parts.append(shell(M, coll, 'petal' if mat == 'ivory' else mat, length, width, point, 0, height * .4, rise=rise, curl=curl, edge=trim))
    if rib:
        parts.append(add('primitive_cube_add', M, rib, (length * .45, 0, height + .004), (0, 0, 0), (length * .36, .012, .012), bevel=.006, coll=coll, size=2))
        parts.append(add('primitive_uv_sphere_add', M, rib, (length * .08, 0, height * .9), coll=coll, segments=12, ring_count=6, radius=.03))
    for ob in parts:                                     # cup the petal: tilt it up around its root, then place it
        v = ob.location.copy(); v.rotate(Euler((0, -math.radians(cup), 0))); v.rotate(Euler((0, 0, a)))
        ob.location = v + Vector((math.cos(a) * r0, math.sin(a) * r0, z))
        ob.rotation_euler = (Euler((0, 0, a)).to_matrix() @ Euler((0, -math.radians(cup), 0)).to_matrix() @ ob.rotation_euler.to_matrix()).to_euler()
    return parts


# ---------------------------------------------------------------- Star Cannon
def star_pedestal(M, coll, p1, p2):
    off = math.tau / 16
    solid(M, coll, 'nebula', poly(.98, 64), None, 0, .15, 1.0, .01, 'Underlay')
    add('primitive_torus_add', M, 'gold', (0, 0, .13), coll=coll, major_radius=.99, minor_radius=.04, major_segments=128, minor_segments=12)
    ring(M, coll, 'ivory', 8, .74, .97, .06, .2, .3, gap=.04, phase=off, n=8, soft=True)              # domed outer dial segments
    ring(M, coll, 'ivory_dark', 8, .85, .88, .2, .25, .26, gap=.11, phase=off, n=8, bevel=.005)       # engraved groove
    add('primitive_torus_add', M, 'gold', (0, 0, .3), coll=coll, major_radius=.74, minor_radius=.035, major_segments=128, minor_segments=12)
    ring(M, coll, 'ivory_dark', 8, .5, .72, .18, .3, .36, gap=.035, phase=0, n=6, soft=True)          # staggered inner plates
    for k in range(8):                                   # gold studs where the inner plates meet
        b = math.tau * k / 8 + off; add('primitive_uv_sphere_add', M, 'gold', (math.cos(b) * .61, math.sin(b) * .61, .33), coll=coll, segments=16, ring_count=8, radius=.03)
    add('primitive_torus_add', M, 'gold', (0, 0, .36), coll=coll, major_radius=.5, minor_radius=.03, major_segments=96, minor_segments=12)
    solid(M, coll, 'nebula', poly(.5, 64), None, .18, .32, 1.0, .006, 'Well')
    for k in range(4):                                   # big gold compass points on N/E/S/W
        a = C90 * k
        arrow(M, coll, a, .82, .46, .24, .2, .16)
        if k % 2 == 0: gem(M, coll, math.cos(a) * 1.02, math.sin(a) * 1.02, .35, a, .085)   # crystal diamonds on the side points
        else: add('primitive_uv_sphere_add', M, 'gold', (math.cos(a) * .99, math.sin(a) * .99, .37), coll=coll, segments=16, ring_count=8, radius=.035)
    for k in range(4):                                   # gold arrowheads on the diagonals
        arrow(M, coll, math.tau / 8 + C90 * k, .84, .34, .18, .2, .14)
    for k in range(8):                                   # oval gold setting + small crystal on each dial segment
        b = math.tau * k / 8 + off + math.tau / 32 * (1 if k % 2 else -1)
        p = (math.cos(b) * .86, math.sin(b) * .86)
        add('primitive_uv_sphere_add', M, 'gold', (*p, .28), (0, 0, b), (.06, .04, .02), coll=coll, segments=24, ring_count=12, radius=1)
        shard(M, coll, (*p, .3), b, .12, .035, tilt=math.radians(4))
    if max(p1, p2) >= 3:                                  # milestone: fine rays between the points
        for k in range(8):
            blade(M, coll, math.tau * k / 8 + math.tau / 16, 1.06, .12, .14, .035)


def star_head(M, coll, p1, p2):
    z = .36
    # central gold keel: long diamond from the rear point to under the barrel, ivory inlay on top
    pillow(solid(M, coll, 'gold', [(0, .55), (.26, .05), (0, -.88), (-.26, .05)], None, z, z + .14, .88, .015, 'Keel'), 3)
    pillow(solid(M, coll, 'ivory', [(0, .42), (.17, .02), (0, -.7), (-.17, .02)], None, z + .12, z + .2, .86, .012, 'Inlay'), 3)
    # wing plates either side, each holding a fan of blue crystal fins that flare outward
    for s in (-1, 1):
        petal(M, coll, C90 + s * math.radians(118), .34, z + .12, .34, .17, .085)    # glossy ivory wing arms (Solar Prism petals)
        petal(M, coll, C90 + s * math.radians(150), .4, z + .1, .26, .13, .07)
        fins = [(.5, .02, 16, .5), (.34, .14, 6, .36)]
        if p1 >= 3 or p2 >= 3: fins.append((.56, -.2, 26, .46))
        if p1 >= 5 or p2 >= 5: fins.append((.36, -.3, 20, .36))
        for fx, fy, ang, ln in fins:
            shard(M, coll, Vector((s * fx, fy, z + .24)), C90 - s * math.radians(ang), ln, .07, tilt=math.radians(5))
    # barrel: ivory sleeve, starry channel, gold bands, glowing muzzle lens
    ln = .74 + .08 * (p1 >= 2) + .1 * (p1 >= 5); r = .1 + .012 * min(p1, 4) + (.025 if p1 >= 5 else 0); y0 = .14; zb = z + .26
    head_coll = coll; coll = rc(coll, 'barrel0') if p2 < 3 else coll   # single barrel recoils; Path 2 fires from the twins
    add('primitive_cylinder_add', M, 'ivory', (0, y0 + ln / 2, zb), (C90, 0, 0), bevel=.014, coll=coll, vertices=40, radius=r, depth=ln)
    add('primitive_cube_add', M, 'channel', (0, y0 + ln * .52, zb + r * .86), (0, 0, 0), (r * .36, ln * .4, .012), coll=coll, size=2, smooth=False)
    bands = [.12, .48, .84] + ([.3, .66] if p1 >= 3 else [])
    for f in bands + [1.0]:
        bw = 1.0 if HERO['on'] else 1.45                  # top-down: thicker bands so the gold reads between the outlines
        add('primitive_torus_add', M, 'gold', (0, y0 + ln * f, zb), (C90, 0, 0), coll=coll, major_radius=r + .014,
            minor_radius=(.03 if f == 1.0 else .02) * bw, major_segments=48, minor_segments=8)
    add('primitive_cylinder_add', M, 'lens', (0, y0 + ln + .014, zb), (C90, 0, 0), coll=coll, vertices=32, radius=r * .7, depth=.02)
    if p1 >= 3:                                           # Nova crystals riding the barrel
        for s in (-1, 1): shard(M, coll, Vector((s * (r + .06), y0 + ln * .58, zb - .02)), C90, .26, .045, tilt=0)
    if p1 >= 4:
        for s in (-1, 1): shard(M, coll, Vector((s * (r + .05), y0 + ln * .86, zb - .02)), C90, .18, .04, tilt=0)
    barrel_coll = coll; coll = head_coll
    # violet core orb at the barrel root, in a gold cup, with a crystal behind it
    add('primitive_torus_add', M, 'gold', (0, -.14, z + .24), coll=coll, major_radius=.13, minor_radius=.03, major_segments=48, minor_segments=10)
    add('primitive_uv_sphere_add', M, 'orb', (0, -.14, z + .27), coll=coll, segments=24, ring_count=12, radius=.11)
    shard(M, coll, Vector((0, -.46, z + .22)), -C90, .26, .06, tilt=math.radians(8))
    # Path 2: twin side barrels, then a central crystal spike
    if p2 >= 3:
        for s in (-1, 1):
            bc = rc(coll, 'barrel0' if s < 0 else 'barrel1')   # left = muzzle 0, right = muzzle 1 (alternating shots)
            x = s * (.22 + .02 * (p2 >= 4)); l2 = .66 + .05 * (p2 >= 4) + .05 * (p2 >= 5)
            add('primitive_cylinder_add', M, 'ivory', (x, .12 + l2 / 2, zb - .02), (C90, 0, 0), bevel=.01, coll=bc, vertices=32, radius=.065, depth=l2)
            for f in (.2, .6, 1.0):
                add('primitive_torus_add', M, 'gold', (x, .12 + l2 * f, zb - .02), (C90, 0, 0), coll=bc, major_radius=.078, minor_radius=.016 * (1.0 if HERO['on'] else 1.45), major_segments=32, minor_segments=8)
            add('primitive_uv_sphere_add', M, 'lens', (x, .12 + l2 + .02, zb - .02), coll=bc, segments=16, ring_count=8, radius=.055)
    if p2 >= 5:
        shard(M, coll, Vector((0, .06, zb + .1)), C90, .38, .07, tilt=math.radians(-4))
    elif 1 <= p2 < 3:                                     # Barrage accent: small speed fins at the muzzle
        for s in (-1, 1):
            add('primitive_cone_add', M, 'gold', (s * (r + .06), y0 + ln * .9, zb), (0, C90, C90 * (1 - s)), (1.3, .5, 1), bevel=.005,
                coll=barrel_coll, vertices=8, radius1=.05, radius2=0, depth=.13)


# ---------------------------------------------------------------- Nebula Bloom
def nebula_pedestal(M, coll, p1, p2):
    solid(M, coll, 'nebula', poly(.5, 64), None, 0, .14, 1.0, .01, 'Plinth')
    add('primitive_torus_add', M, 'gold', (0, 0, .14), coll=coll, major_radius=.5, minor_radius=.03, major_segments=96, minor_segments=12)
    for k in range(8):                                    # outer pointed lotus petals with gold rims and crystal insets
        a = math.tau * k / 8 + math.tau / 16
        leaf(M, coll, a, .3, .64, .24, .1, .12, cup=30 if HERO['on'] else 9, rib='ivory_dark')
        tip = rot([(.84, 0)], a)[0]
        if p2 >= 1 and (p2 >= 3 or k % 2 == 0): gem(M, coll, *tip, .26, a, .065 + .015 * (p2 >= 5))
        else: gem(M, coll, *tip, .26, a, .04)
    base_coll = coll; coll = rc(coll, 'head')             # in-game rig: the inner flower turns and pulses as the head
    for k in range(8):                                    # inner petal ring, offset and raised
        leaf(M, coll, math.tau * k / 8, .2, .4, .19, .22, .12, cup=64 if HERO['on'] else 16, rib='ivory_dark')
    rim = .3 + .06 * (p2 >= 3)
    add('primitive_torus_add', M, 'gold', (0, 0, .4), coll=coll, major_radius=rim, minor_radius=.05 + .012 * (p2 >= 3), major_segments=96, minor_segments=12)
    add('primitive_torus_add', M, 'ivory_dark', (0, 0, .36), coll=coll, major_radius=rim - .04, minor_radius=.03, major_segments=96, minor_segments=12)
    solid(M, coll, 'nebula', poly(rim - .05, 64), None, .24, .3, .85, .006, 'Bowl')
    for k in range(8):                                    # gold studs on the bowl rim
        b = math.tau * k / 8 + math.tau / 16; add('primitive_uv_sphere_add', M, 'gold', (math.cos(b) * rim, math.sin(b) * rim, .45), coll=coll, segments=12, ring_count=6, radius=.028)
    if HERO['on']: add('primitive_uv_sphere_add', M, 'orb', (0, 0, .5), coll=coll, segments=32, ring_count=16, radius=.15)   # glowing nebula heart
    else: add('primitive_uv_sphere_add', M, 'orb', (0, 0, .36), coll=rc(coll, 'core'), segments=24, ring_count=12, radius=.13, scale=(1, 1, .45))
    if p2 >= 3:                                           # ornate gold spikes around the wide bowl
        for k in range(12):
            a = math.tau * k / 12
            arrow(M, coll, a, rim + .03, .09, .035, .4, .05)
    if p2 >= 5:                                           # crystal shards between the outer petals
        for k in range(8):
            a = math.tau * k / 8
            shard(M, base_coll, Vector((math.cos(a) * .76, math.sin(a) * .76, .24)), a, .3, .055, tilt=math.radians(30))
    pods = [0, 3, 5, 8, 10, 14][min(p1, 5)]
    for k in range(pods):                                 # Toxic Sporebloom seed pods
        a = math.tau * k / max(pods, 1) + .2; rr = .56 if k % 2 else .8
        add('primitive_uv_sphere_add', M, 'gold', (math.cos(a) * rr, math.sin(a) * rr, .36), coll=coll, segments=16, ring_count=8, radius=.065, scale=(1, 1, .5))
        add('primitive_uv_sphere_add', M, 'pod', (math.cos(a) * rr, math.sin(a) * rr, .41), coll=coll, segments=16, ring_count=8, radius=.055)
    if p1 >= 3:                                           # violet crystal lotus rising in the bowl
        n = 5 + 2 * (p1 >= 5)
        for k in range(n):
            a = math.tau * k / n
            shard(M, rc(coll, 'core'), Vector((math.cos(a) * .12, math.sin(a) * .12, .44)), a, .34 + .08 * (p1 >= 5), .075, tilt=math.radians(38))


def nebula_head(M, coll, p1, p2):
    return  # Nebula Bloom is a static mortar flower: everything lives on the pedestal.


def outlines(sc, view):
    """Part lines: Solar Prism's thin Freestyle set in game; bold black lines on the shop hero shots."""
    fs = sc.view_layers[0].freestyle_settings; ls = fs.linesets['Parts']
    if view in ('showcase', 'hero'):                      # shop art: bold black lines (approved)
        ls.select_material_boundary = True
        sc.render.line_thickness = 3.0; fs.crease_angle = math.radians(140)
        ls.linestyle.color = (.015, .01, .02); ls.linestyle.alpha = 1.0
    # in-game top-down sprites keep Solar Prism's own thin lines (solar_prism.setup: 1.6 px, plum, 85%)


TOWERS = {'star': ('SC', star_pedestal, star_head, 2.75, 1.22), 'nebula': ('NB', nebula_pedestal, nebula_head, 2.25, 1.0),
          'prism': ('SP', SP['pedestal'], SP['head'], 2.95, 1.3)}       # Solar Prism itself, for the matching shop hero shot
ACCENT = {'SC': (1.0, .72, .3), 'NB': (.72, .4, 1.0), 'SP': (.55, .8, 1.0)}   # hero rim light per tower


def hero_stage(M, coll, prefix, base_c, head_c):
    """Shop-card hero shot: give the flat map sprite some height. Turrets get an ivory and gold neck under the
    head; Nebula Bloom's flower is raised on a drum, like the original shop art."""
    lift = .3 if prefix == 'NB' else .42
    if prefix == 'NB':
        for ob in base_c.objects: ob.location.z += lift
        add('primitive_cylinder_add', M, 'ivory', (0, 0, lift / 2), coll=coll, vertices=64, radius=.58, depth=lift, bevel=.03)
        add('primitive_cylinder_add', M, 'nebula', (0, 0, lift * .5), coll=coll, vertices=64, radius=.6, depth=lift * .3)
        for z in (.01, lift):
            add('primitive_torus_add', M, 'gold', (0, 0, z), coll=coll, major_radius=.6, minor_radius=.035, major_segments=96, minor_segments=12)
        for k in range(8):
            a = math.tau * k / 8; add('primitive_uv_sphere_add', M, 'crystal', (math.cos(a) * .6, math.sin(a) * .6, lift * .5), coll=coll, segments=8, ring_count=4, radius=.04)
    else:
        for ob in head_c.objects: ob.location.z += lift
        add('primitive_cylinder_add', M, 'ivory', (0, 0, .36 + lift / 2), coll=coll, vertices=48, radius=.2, depth=lift, bevel=.02)
        for z in (.38, .36 + lift * .55, .36 + lift):
            add('primitive_torus_add', M, 'gold', (0, 0, z), coll=coll, major_radius=.21, minor_radius=.025, major_segments=64, minor_segments=10)


def hero_lights(sc, prefix):
    col = ACCENT[prefix]
    for name, loc, energy, size, c in (('HeroRim', (-1.5, 4.5, 3.2), 900, 2.5, col), ('HeroKick', (4, 2, 1.2), 260, 2, col)):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')); sc.collection.objects.link(L)
        L.data.energy = energy; L.data.size = size; L.data.color = c; L.location = loc
        L.rotation_euler = (Vector((0, 0, .4)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def camera(sc, view, ortho):
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    if view == 'hero':
        cam.data.lens = 72; cam.location = (2.4, -4.6, 2.5)
        cam.rotation_euler = (Vector((0, .05, .55)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.view_settings.exposure = -.15
        sc.render.resolution_x = sc.render.resolution_y = 1024
    elif view == 'showcase':
        cam.data.lens = 50; cam.location = (3.6, -5.4, 3.6)
        cam.rotation_euler = (Vector((0, .05, .45)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x = sc.render.resolution_y = 1024
    else:
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho; cam.location = (0, 0, 10)
        sc.render.resolution_x = sc.render.resolution_y = 352


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    prefix, pedestal, head, ortho, head_scale = TOWERS[arg('--tower', 'star')]
    out = Path(arg('--out', '')); out.mkdir(parents=True, exist_ok=True)
    views = arg('--views', 'top,showcase').split(','); samples = int(arg('--samples', '64')); size = int(arg('--size', '0'))
    for state, view in [(s, v) for s in arg('--state', '0_0').split(',') for v in views]:
        p1, p2 = map(int, state.split('_')); HERO['on'] = view == 'hero'
        sc = setup(samples); M = extra(materials(), deep=prefix != 'SP'); outlines(sc, view)
        base_c = bpy.data.collections.new('Pedestal'); head_c = bpy.data.collections.new('Head')
        sc.collection.children.link(base_c); sc.collection.children.link(head_c)
        ROLE.clear(); layers = {}
        if view == 'layers':                     # game rig parts, each rendered alone on the same top-down canvas
            roles = ('barrel0', 'barrel1') if prefix == 'SC' else ('head', 'core')
            for role in roles:
                ROLE[role] = bpy.data.collections.new(role); sc.collection.children.link(ROLE[role])
            layers = {'base': base_c, ('housing' if prefix == 'SC' else 'headbase'): head_c, **ROLE}
        if view in ('top', 'base', 'showcase', 'hero', 'layers'): pedestal(M, base_c, p1, p2)
        if view in ('top', 'head', 'showcase', 'hero', 'layers'): head(M, head_c, p1, p2)
        turret = [head_c] + ([ROLE['barrel0'], ROLE['barrel1']] if prefix == 'SC' and ROLE else [])
        for c in turret:
            for ob in c.objects: ob.location *= head_scale; ob.scale *= head_scale
        if view == 'layers':
            camera(sc, 'top', ortho); sc.render.resolution_x = sc.render.resolution_y = size or 352
            for name, c in layers.items():
                if not c.objects: continue
                for other in layers.values():          # the other parts stay in the scene for shadows, unseen by the camera
                    for ob in other.all_objects: ob.visible_camera = other is c
                ls = sc.view_layers[0].freestyle_settings.linesets['Parts']   # outlines only for this part's own edges
                ls.select_by_collection = True; ls.collection = c
                sc.render.filepath = str(out / f'{prefix}_{state}_{name}.png')
                bpy.ops.render.render(write_still=True)
                print('BT2_DONE', prefix, state, name, flush=True)
            continue
        if view == 'hero':
            hero_stage(M, base_c, prefix, base_c, head_c); hero_lights(sc, prefix)
            if prefix == 'SC':                   # heroic pose: the cannon raises its barrel a little
                pitch = Euler((math.radians(9), 0, 0)); pz = max(ob.location.z for ob in head_c.objects) * 0 + .8
                for ob in head_c.objects:
                    v = ob.location - Vector((0, 0, pz)); v.rotate(pitch); ob.location = v + Vector((0, 0, pz))
                    ob.rotation_euler = (pitch.to_matrix() @ ob.rotation_euler.to_matrix()).to_euler()
        if view in ('showcase', 'hero'):
            turn = Euler((0, 0, math.radians(-40)))
            for ob in head_c.objects: ob.location.rotate(turn); ob.rotation_euler = (turn.to_matrix() @ ob.rotation_euler.to_matrix()).to_euler()
        camera(sc, view, ortho)
        if size and view not in ('showcase', 'hero'): sc.render.resolution_x = sc.render.resolution_y = size
        sc.render.filepath = str(out / f'{prefix}_{state}_{view}.png')
        bpy.ops.render.render(write_still=True)
        print('BT2_DONE', prefix, state, view, flush=True)


if __name__ == '__main__':
    main()
