"""Gravity Spire (Tower 04) - procedural Blender source. Reference: the user's sheet of 2026-12-16.

    blender -b --factory-startup --python gravity_spire.py -- --out <abs dir> [--state 0_0,5_2] [--views layers,hero] [--samples 64] [--size 352]

An ivory, gold and obsidian pedestal with six armour claws carries a cage of tilted gold containment rings around a miniature
black hole. The hole itself (dark void, accretion disc) is painted by tools/gravity-spire-vfx.py and drawn by the game, so it can
spin and breathe; here it is a holdout sphere that hides the far half of every ring. Because the game camera looks straight down,
a ring layer may be turned freely around the hole and still passes correctly in front of and behind it.

layers: base, ring0, ring1, ring2 (each tilted containment ring), crown (floating crystals and nodes).
hero / showcase: three-quarter beauty view with the hole modelled in 3D.
State "P1_P2": P1 Singularity Control (bigger hole, more and heavier rings, stabilisers, obsidian armour), P2 Orbital
Disruption (resonance emitters, orbiting nodes, fractured crystals, extra small cores). Pivot = origin.
"""
import math, runpy, sys
from pathlib import Path
import bpy
from mathutils import Euler, Vector

SP = runpy.run_path(str(Path(__file__).with_name('solar_prism.py')), run_name='solar_prism_lib')
setup, materials, principled, add, solid, ring, pillow, poly = (SP[k] for k in ('setup', 'materials', 'principled', 'add', 'solid', 'ring', 'pillow', 'poly'))
TAU = math.tau
ORTHO = 2.95
CORE_Z = .95                                   # height of the hole above the ground


def hole_radius(p1, p2):
    return [.23, .24, .25, .29, .32, .37][p1] + [0, 0, 0, .01, .015, .02][p2]


def violet_crystal(name, dark, light, strength):
    m = principled(name, dark, .08, 0, None, 0, coat=.6, spec=.7); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .4
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*[c * .5 for c in light], 1); r.color_ramp.elements[1].color = (*light, 1)
    nt.links.new(lw.outputs['Facing'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = strength
    return m


def mats():
    M = materials()
    M['obsidian'] = principled('Obsidian', (.028, .02, .05), .22, .25, coat=.9, spec=.7)
    M['silver'] = principled('DarkSilver', (.2, .19, .25), .3, .85, coat=.3)
    M['enamel'] = principled('VioletEnamel', (.13, .045, .34), .25, .15, (.2, .04, .55), .22, coat=.9)
    M['crystal'] = violet_crystal('VioletCrystal', (.09, .02, .3), (.46, .12, 1.0), .95)
    M['pale'] = violet_crystal('PaleCrystal', (.3, .2, .6), (.8, .6, 1.0), 1.0)
    M['glow'] = principled('Conduit', (.5, .2, 1), .3, 0, (.56, .2, 1.0), 5.0)
    M['void'] = principled('Void', (0, 0, 0), 1, 0, spec=0)
    return M


def place(ob, yaw, r=0.0, z=0.0):
    """Turn an object built along +X around the tower axis."""
    v = ob.location + Vector((r, 0, z)); q = Euler((0, 0, yaw)); v.rotate(q); ob.location = v
    ob.rotation_euler = (q.to_matrix() @ ob.rotation_euler.to_matrix()).to_euler(); return ob


def spike(M, coll, pos, direction, length, width, mat='crystal', collar=True):
    """Four-sided crystal spike pointing along `direction`, seated in a gold collar."""
    d = Vector(direction).normalized(); e = d.to_track_quat('Z', 'Y').to_euler(); p = Vector(pos)
    add('primitive_cone_add', M, mat, p + d * length * .42, e, smooth=False, coll=coll, vertices=4, radius1=width, radius2=0, depth=length * .84)
    add('primitive_cone_add', M, mat, p - d * length * .08, e, smooth=False, coll=coll, vertices=4, radius1=0.0, radius2=width, depth=length * .16)
    if collar: add('primitive_cylinder_add', M, 'gold', p - d * length * .05, e, bevel=.006, coll=coll, vertices=4, radius=width * 1.15, depth=length * .12)


def claw(M, coll, yaw, scale, p1, p2):
    """Armour claw: an obsidian foot, an ivory wedge with gold edges, and a violet gem on its crest."""
    s = scale
    foot = solid(M, coll, 'obsidian', [(.62, -.27 * s), (1.0, -.2 * s), (1.16 * s, 0), (1.0, .2 * s), (.62, .27 * s)], None, .0, .2, .9, .02, 'Foot'); place(foot, yaw)
    rim = solid(M, coll, 'gold', [(.6, -.215 * s), (.95, -.17 * s), (1.13 * s, 0), (.95, .17 * s), (.6, .215 * s)], None, .18, .27, .94, .015, 'ClawRim'); place(rim, yaw)
    for side in (-1, 1):                          # two ivory cheeks with a violet seam between them
        ob = solid(M, coll, 'ivory', [(.6, side * .035), (1.07 * s, side * .018), (.93, side * .145 * s), (.6, side * .185 * s)], None, .26, .4, .84, .03, 'Cheek'); place(pillow(ob), yaw)
    seam = solid(M, coll, 'glow' if p1 >= 1 else 'enamel', [(.62, -.02), (1.0, -.008), (1.0, .008), (.62, .02)], None, .26, .345, 1.0, .0, 'Seam'); place(seam, yaw)
    a = Euler((0, 0, yaw)); v = Vector((.79, 0, .41)); v.rotate(a)
    add('primitive_cone_add', M, 'gold', v, (0, 0, yaw), (1.6, .85, .4), bevel=.006, smooth=False, coll=coll, vertices=4, radius1=.105, radius2=.05, depth=.06)
    add('primitive_cone_add', M, 'crystal', v + Vector((0, 0, .035)), (0, 0, yaw), (1.6, .85, .6), smooth=False, coll=coll, vertices=4, radius1=.078, radius2=0, depth=.08)


def pedestal(M, coll, p1, p2):
    tier = max(p1, p2); claws = 6
    solid(M, coll, 'obsidian', poly(.92, 72), None, 0, .16, 1.0, .015, 'Underlay')
    add('primitive_torus_add', M, 'gold', (0, 0, .15), coll=coll, major_radius=.91, minor_radius=.032, major_segments=96, minor_segments=10)
    ring(M, coll, 'ivory', claws, .66, .88, .1, .24, .3, gap=.05, phase=TAU / 12, n=10, soft=True)
    ring(M, coll, 'enamel', claws, .7, .78, .27, .31, .315, gap=.12, phase=TAU / 12, n=10, bevel=.004)       # engraved violet inlay
    add('primitive_torus_add', M, 'gold', (0, 0, .33), coll=coll, major_radius=.64, minor_radius=.034, major_segments=96, minor_segments=10)
    ring(M, coll, 'obsidian', 12, .4, .62, .2, .4, .45, gap=.02, phase=0, n=4, soft=True)
    for k in range(12):                                                                                          # rivets of old machinery
        a = TAU * (k + .5) / 12; add('primitive_uv_sphere_add', M, 'gold', (math.cos(a) * .52, math.sin(a) * .52, .45), coll=coll, segments=12, ring_count=6, radius=.024)
    add('primitive_torus_add', M, 'gold', (0, 0, .46), coll=coll, major_radius=.4, minor_radius=.028, major_segments=72, minor_segments=10)
    solid(M, coll, 'enamel', poly(.39, 48), None, .25, .42, 1.0, .006, 'Well')
    for k in range(6 + 6 * (p1 >= 1)):                                                                          # conduits running into the well
        a = TAU * k / (6 + 6 * (p1 >= 1)) + TAU / 24
        add('primitive_cube_add', M, 'glow', (math.cos(a) * .3, math.sin(a) * .3, .425), (0, 0, a), (.06, .009, .008), coll=coll, size=2)
    for k in range(claws): claw(M, coll, TAU * k / claws + TAU / 4, 1 + .035 * (tier >= 2) + .05 * (tier >= 4), p1, p2)
    if tier >= 3:                                                                                               # gold fangs between the claws
        for k in range(claws):
            a = TAU * (k + .5) / claws + TAU / 4; d = Vector((math.cos(a), math.sin(a), .12))
            add('primitive_cone_add', M, 'gold', d * .98 + Vector((0, 0, .1)), d.to_track_quat('Z', 'Y').to_euler(), (1, .6, 1), bevel=.008, coll=coll, vertices=6, radius1=.085, radius2=0, depth=.34)
    if p1 >= 4:                                                                                                 # second skin of obsidian and gold plates
        for k in range(claws):
            a = TAU * (k + .5) / claws + TAU / 4
            for mat, w, z, l in (('gold', .13, .3, .0), ('obsidian', .1, .34, -.012)):
                place(pillow(solid(M, coll, mat, [(.62, -w), (.9 + l, -w * .7), (1.0 + l, 0), (.9 + l, w * .7), (.62, w)], None, z - .08, z, .88, .015, 'Plate')), a)
    for k in range([0, 2, 3, 6, 6, 6][p2]):                                                                     # resonance emitters on the claws' shoulders
        a = TAU * k / [1, 2, 3, 6, 6, 6][p2] + TAU / 4 + TAU / 12; c, s = math.cos(a), math.sin(a)
        add('primitive_cylinder_add', M, 'silver', (c * .77, s * .77, .34), coll=coll, bevel=.01, vertices=8, radius=.075, depth=.1)
        spike(M, coll, (c * .77, s * .77, .42), (c * .75, s * .75, 1), .26 + .05 * p2, .055 + .006 * p2)
    if p2 >= 4:                                                                                                 # crystal petals bursting out of the frame
        for k in range(12 if p2 >= 5 else 6):
            a = TAU * (k + .5) / (12 if p2 >= 5 else 6) + TAU / 4 + (.12 if k % 2 else -.04); c, s = math.cos(a), math.sin(a)
            spike(M, coll, (c * .84, s * .84, .2), (c, s, .35), .42 if k % 2 == 0 else .32, .07, 'crystal' if k % 3 else 'pale', collar=False)


def cage(M, coll, radius, tube, tilt, yaw, studs, spikes, width=.0, mat='gold', inlay=True, fins=0):
    """One containment ring: a flat gold band with an obsidian inlay, studs and crystal spikes, tilted by `tilt`."""
    parts = []; first = set(coll.objects)
    n = 16
    solid_r = ring(M, coll, mat, 1, radius - tube, radius + tube, -tube * .7, tube * .7, tube * .7, gap=0, n=96, bevel=.01)
    if inlay: ring(M, coll, 'obsidian', n, radius - tube * .3, radius + tube * .3, tube * .5, tube * .86, tube * .86, gap=.02, n=6, bevel=.004)
    if inlay: ring(M, coll, 'obsidian', n, radius - tube * .3, radius + tube * .3, -tube * .86, -tube * .5, -tube * .5, gap=.02, n=6, bevel=.004)
    for k in range(studs):
        a = TAU * k / studs; c, s = math.cos(a), math.sin(a)
        add('primitive_cube_add', M, 'ivory', (c * radius, s * radius, 0), (0, 0, a), (tube * 1.5, tube * .95, tube * 1.15), bevel=.012, coll=coll, size=2)
        add('primitive_cone_add', M, 'crystal', (c * radius, s * radius, tube * 1.35), (0, 0, a), (1, .7, 1), smooth=False, coll=coll, vertices=4, radius1=tube * .85, radius2=0, depth=tube)
    for k in range(spikes):
        a = TAU * (k + .5) / spikes; c, s = math.cos(a), math.sin(a)
        spike(M, coll, (c * (radius + tube), s * (radius + tube), 0), (c, s, 0), .24 if k % 2 == 0 else .17, .048)
    for k in range(fins):
        a = TAU * (k + .25) / fins; c, s = math.cos(a), math.sin(a)
        ob = add('primitive_cone_add', M, 'gold', (c * (radius + tube * .4), s * (radius + tube * .4), 0), (0, 0, a), (.5, 1.5, 1), bevel=.006, coll=coll, vertices=4, radius1=tube * 1.3, radius2=0, depth=.2)
    tiltm = Euler((0, 0, yaw)).to_matrix() @ Euler((tilt, 0, 0)).to_matrix()
    for ob in [o for o in coll.objects if o not in first]:
        ob.location = tiltm @ ob.location + Vector((0, 0, CORE_Z)); ob.rotation_euler = (tiltm @ ob.rotation_euler.to_matrix()).to_euler()


def rings(M, colls, p1, p2, hero=False):
    rad = lambda d: math.radians(d * (.52 if hero else 1))        # beauty shots lay the rings flatter, like an orrery
    r0 = [.66, .67, .68, .7, .73, .77][p1]
    cage(M, colls[0], r0, .058 + .008 * (p1 >= 1) + .008 * (p1 >= 4), rad(56), math.radians(20), 4, 4 if p1 >= 5 else 0)
    if p1 >= 2 or p2 >= 3: cage(M, colls[1], r0 + .13, .04 + .01 * (p1 >= 4), rad(-64), math.radians(-35), 4, 0, fins=4 if p1 >= 3 else 0)
    if p1 >= 4 or p2 >= 5: cage(M, colls[2], r0 + .25, .038, rad(38) if p1 >= 4 else rad(68), math.radians(80), 4, 6 if p1 >= 4 else 4)


def crown(M, coll, p1, p2):
    """Parts that float free around the hole."""
    R = .72
    if p1 >= 3:                                                       # containment stabilisers
        n = [0, 0, 0, 3, 3, 6][p1]
        for k in range(n):
            a = TAU * k / n + .5
            ob = solid(M, coll, 'ivory', [(R - .06, -.04), (R + .08, -.07), (R + .15, 0), (R + .08, .07), (R - .06, .04)], None, CORE_Z - .05, CORE_Z + .05, .8, .02, 'Stabiliser'); place(pillow(ob), a)
            ob = solid(M, coll, 'gold', [(R - .13, 0), (R - .02, -.045), (R + .03, 0), (R - .02, .045)], None, CORE_Z + .03, CORE_Z + .085, .8, .01, 'StabiliserKey'); place(ob, a)
    n = [0, 0, 3, 3, 3, 4][p2]
    for k in range(n):                                                # orbiting energy nodes
        a = TAU * k / n + .9 + .25 * (p1 >= 3); r = .8; c, s = math.cos(a) * r, math.sin(a) * r
        add('primitive_cone_add', M, 'pale', (c, s, CORE_Z + .04), (0, 0, a), smooth=False, coll=coll, vertices=4, radius1=.06, radius2=0, depth=.1)
        add('primitive_torus_add', M, 'gold', (c, s, CORE_Z), coll=coll, major_radius=.08, minor_radius=.017, major_segments=32, minor_segments=8)
    n = [0, 0, 0, 3, 4, 4][p2]
    for k in range(n):                                                # fractured crystal emitters
        a = TAU * k / n + 2.1 + (.2 if k % 2 else 0); c, s = math.cos(a), math.sin(a)
        spike(M, coll, (c * .78, s * .78, CORE_Z + .02), (c, s, .25), .26 if k % 2 else .36, .065, collar=p2 >= 4)
    if p2 >= 4:                                                       # suspended minor cores, deliberately lopsided
        for a, r, q in ((.2, .86, .1), (2.95, .9, .08), (4.75, .84, .11))[:2 if p2 == 4 else 3]:
            c, s = math.cos(a) * r, math.sin(a) * r
            add('primitive_uv_sphere_add', M, 'void', (c, s, CORE_Z + .05), coll=coll, segments=24, ring_count=12, radius=q)
            add('primitive_torus_add', M, 'glow', (c, s, CORE_Z + .05), (.3, .2, 0), coll=coll, major_radius=q * 1.2, minor_radius=.018, major_segments=40, minor_segments=8)
            add('primitive_torus_add', M, 'gold', (c, s, CORE_Z + .05), (-.6, .4, 0), coll=coll, major_radius=q * 1.62, minor_radius=.02, major_segments=40, minor_segments=8)


def hole_3d(M, coll, radius):
    """The hole for beauty shots: black sphere, photon ring and a swirling tilted accretion disc."""
    add('primitive_uv_sphere_add', M, 'void', (0, 0, CORE_Z), coll=coll, segments=48, ring_count=24, radius=radius)
    tilt = Euler((math.radians(16), math.radians(-12), 0))
    m = bpy.data.materials.new('Disc'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N = lambda t, **kw: [setattr(x := nt.nodes.new(t), k, v) for k, v in kw.items()] and x or nt.nodes[-1]
    out = nt.nodes.new('ShaderNodeOutputMaterial'); mixs = nt.nodes.new('ShaderNodeMixShader'); clear = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    geo = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Object'], sep.inputs[0])
    polar = nt.nodes.new('ShaderNodeTexGradient'); polar.gradient_type = 'RADIAL'; nt.links.new(geo.outputs['Object'], polar.inputs['Vector'])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(geo.outputs['Object'], ln.inputs[0])
    def math_(op, a, b): n = nt.nodes.new('ShaderNodeMath'); n.operation = op; [nt.links.new(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return n.outputs[0]
    rr = math_('DIVIDE', ln.outputs['Value'], radius)                                       # 1 = edge of the hole
    swirl = math_('ADD', math_('MULTIPLY', polar.outputs['Fac'], TAU * 3), math_('MULTIPLY', rr, 3.4))
    streak = math_('ADD', math_('MULTIPLY', math_('SINE', swirl, 0), .3), .62)
    ramp = nt.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements; e[0].position = .0; e[0].color = (.85, .6, 1, 1); e[1].position = 1; e[1].color = (.1, .02, .5, 1); k = e.new(.28); k.color = (.4, .07, .95, 1)
    t = math_('DIVIDE', math_('SUBTRACT', rr, 1.15), 1.35); nt.links.new(t, ramp.inputs[0])
    fade = math_('MULTIPLY', streak, math_('MINIMUM', math_('MAXIMUM', math_('MULTIPLY', math_('SUBTRACT', 1.0, t), 1.5), 0), 1))
    nt.links.new(ramp.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1.5
    nt.links.new(fade, mixs.inputs[0]); nt.links.new(clear.outputs[0], mixs.inputs[1]); nt.links.new(em.outputs[0], mixs.inputs[2]); nt.links.new(mixs.outputs[0], out.inputs[0])
    M['disc'] = m
    ring(M, coll, 'disc', 1, radius * 1.15, radius * 2.5, -.002, .002, .002, n=96, bevel=0)
    d = coll.objects[-1]; d.location = (0, 0, CORE_Z); d.rotation_euler = tilt
    add('primitive_torus_add', M, 'glow', (0, 0, CORE_Z), tilt, coll=coll, major_radius=radius * 1.13, minor_radius=.014, major_segments=72, minor_segments=8)


def camera(sc, view):
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    if view == 'layers':
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = ORTHO; cam.location = (0, 0, 10); return
    cam.data.lens = 72; cam.location = (2.6, -5.6, 3.0); cam.rotation_euler = (Vector((0, 0, .68)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.view_settings.exposure = -.15; sc.render.resolution_x = sc.render.resolution_y = 1024


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(arg('--out', '')); out.mkdir(parents=True, exist_ok=True); size = int(arg('--size', '352')); samples = int(arg('--samples', '64'))
    for state, view in [(s, v) for s in arg('--state', '0_0').split(',') for v in arg('--views', 'layers').split(',')]:
        p1, p2 = map(int, state.split('_')); sc = setup(samples); M = mats(); C = {}
        for n in ('base', 'ring0', 'ring1', 'ring2', 'crown'): C[n] = bpy.data.collections.new(n); sc.collection.children.link(C[n])
        pedestal(M, C['base'], p1, p2); rings(M, [C['ring0'], C['ring1'], C['ring2']], p1, p2, view != 'layers'); crown(M, C['crown'], p1, p2); R = hole_radius(p1, p2)
        camera(sc, view)
        if view != 'layers':
            hole_3d(M, C['base'], R); sc.render.filepath = str(out / f'GS_{state}_{view}.png'); bpy.ops.render.render(write_still=True); print('GS_DONE', state, view, flush=True); continue
        sc.render.resolution_x = sc.render.resolution_y = size
        hold = bpy.data.collections.new('hold'); sc.collection.children.link(hold)
        h = add('primitive_uv_sphere_add', M, 'void', (0, 0, CORE_Z), coll=hold, segments=48, ring_count=24, radius=R); h.is_holdout = True; h.visible_shadow = False
        for n, c in C.items():
            if not c.objects: continue
            for other in C.values():
                for ob in other.objects:
                    ob.hide_render = other is not c            # parts move in the game, so no baked shadows between them
            h.hide_render = n in ('base', 'crown')
            ls = sc.view_layers[0].freestyle_settings.linesets['Parts']; ls.select_by_collection = True; ls.collection = c
            sc.render.filepath = str(out / f'GS_{state}_{n}.png'); bpy.ops.render.render(write_still=True); print('GS_DONE', state, n, flush=True)


if __name__ == '__main__':
    main()
