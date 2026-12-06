"""Solar Prism (Tower 03) - procedural Blender source.

    blender -b --factory-startup --python solar_prism.py -- --out <abs dir> [--state 0_0] [--views top,base,head,showcase] [--samples 96]

Built to sit beside Star Cannon and Nebula Bloom: cool-shaded ivory plates, warm polished gold, faceted
blue-violet crystal shards with cyan cores, starry nebula enamel in the recesses, thin clean part lines
(Freestyle silhouettes only). The solid outer outline and the painted finish are added afterwards by
solar_prism_post.py. Silhouette: six-fold sun pedestal (static) + triangular prism head (rotates;
pivot = origin, forward = +Y). State "P1_P2" selects upgrade geometry (e.g. 3_0, 0_4).
"""
import bpy, bmesh, math, sys
from pathlib import Path
from mathutils import Vector, Euler


def setup(samples, transparent=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
        for d in prefs.devices: d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.film_transparent = transparent; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'Medium High Contrast'; sc.view_settings.exposure = -.5
    sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = 1.6
    ls = sc.view_layers[0].freestyle_settings.linesets.new('Parts')
    ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True; sc.view_layers[0].freestyle_settings.crease_angle = math.radians(128); ls.select_external_contour = True
    ls.linestyle.color = (.09, .06, .07); ls.linestyle.thickness = 1.0; ls.linestyle.alpha = .85
    w = bpy.data.worlds.new('Studio'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .42, .55, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .32
    for name, loc, energy, size, col in (('Key', (-5, 4.5, 3.6), 1500, 3, (1, .94, .84)), ('Rim', (5, -4, 3), 330, 2.5, (.62, .66, 1)), ('Fill', (3, 5, 6), 90, 5, (.85, .85, 1))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')); sc.collection.objects.link(L)
        L.data.energy = energy; L.data.size = size; L.data.color = col; L.location = loc
        L.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return sc


def principled(name, col, rough, metal=0.0, emit=None, strength=0.0, coat=0.0, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Specular IOR Level'].default_value = spec
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    if strength < 1:  # contact darkening in crevices and under overlaps, like the painted towers' recess shading
        nt = m.node_tree; ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .22; ao.samples = 16
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        mix.inputs['A'].default_value = (col[0] * .28, col[1] * .26, col[2] * .34, 1); mix.inputs['B'].default_value = (*col, 1)
        nt.links.new(ao.outputs['AO'], mix.inputs['Factor']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    return m


def crystal_mat():
    """Blue-violet shard, cyan toward the core (facing camera), bright facet edges via flat shading + coat."""
    m = principled('Crystal', (.03, .02, .45), .1, 0, None, 0, coat=.35, spec=.6); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .45
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (.14, .06, .8, 1); ramp.color_ramp.elements[1].color = (.3, .55, 1.0, 1)
    nt.links.new(lw.outputs['Facing'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.15
    return m


def nebula_mat():
    """Starry deep-blue enamel like the Star Cannon recesses."""
    m = principled('Nebula', (.02, .02, .2), .15, 0, None, 0, coat=1.0); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 6; noise.inputs['Detail'].default_value = 6
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (.004, .01, .14, 1); ramp.color_ramp.elements[1].color = (.09, .05, .48, 1)
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 90
    star = nt.nodes.new('ShaderNodeMath'); star.operation = 'LESS_THAN'; star.inputs[1].default_value = .06
    add = nt.nodes.new('ShaderNodeMixRGB'); add.blend_type = 'ADD'; add.inputs[0].default_value = 1
    nt.links.new(noise.outputs['Fac'], ramp.inputs[0]); nt.links.new(vor.outputs['Distance'], star.inputs[0])
    nt.links.new(ramp.outputs[0], add.inputs[1]); nt.links.new(star.outputs[0], add.inputs[2])
    nt.links.new(add.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .75
    return m


def materials():
    return dict(ivory=principled('Ivory', (.62, .6, .6), .32, .28, coat=.45), ivory_dark=principled('IvoryShade', (.45, .46, .55), .4, coat=.4),
                gold=principled('Gold', (.82, .5, .17), .3, .75, (1.0, .42, .08), .06, coat=.5), crystal=crystal_mat(), nebula=nebula_mat(),
                core=principled('Core', (1, .95, .85), .2, 0, (1.0, .85, .6), 14.0), lens=principled('Lens', (.7, .85, 1), .02, 0, (.45, .75, 1.0), 7.0))


def add(op, M, m, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), bevel=0.0, smooth=True, coll=None, **kw):
    getattr(bpy.ops.mesh, op)(location=loc, rotation=rot, **kw)
    ob = bpy.context.active_object; ob.scale = scale; ob.data.materials.append(M[m])
    if bevel:
        bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = bevel; bv.segments = 3; bv.limit_method = 'ANGLE'
    if smooth: bpy.ops.object.shade_auto_smooth(angle=math.radians(35)) if hasattr(bpy.ops.object, 'shade_auto_smooth') else bpy.ops.object.shade_smooth()
    if coll:
        for c in list(ob.users_collection): c.objects.unlink(ob)
        coll.objects.link(ob)
    return ob


def shard(M, coll, loc, yaw, length, width, tilt=0.0, mat='crystal'):
    """Elongated faceted crystal (6-facet bipyramid) lying along yaw, tip raised by tilt."""
    loc = Vector(loc); rot = Euler((math.radians(90) - tilt, 0, yaw - math.radians(90)))
    for depth, off, flip in ((length * .72, length * .36, False), (length * .28, -length * .14, True)):
        o = add('primitive_cone_add', M, mat, (0, 0, 0), smooth=False, coll=coll, vertices=6, radius1=width, radius2=0, depth=depth)
        o.rotation_euler = (math.pi if flip else 0, 0, 0); o.scale = (1, .55, 1)
        v = Vector((0, 0, off)); v.rotate(rot); o.location = loc + v
        o.rotation_euler = (rot.to_matrix() @ o.rotation_euler.to_matrix()).to_euler()


def solid(M, coll, mat, outer, inner, z0, top_out, top_in, bevel=.018, name='Part'):
    """Extruded plate. outer/inner: matching point lists along the two long edges (open strip).
    inner=None makes a closed polygon prism whose top is flat at top_out (scaled toward its centre by top_in)."""
    bm = bmesh.new()
    if inner is None:
        cx = sum(p[0] for p in outer) / len(outer); cy = sum(p[1] for p in outer) / len(outer)
        bot = [bm.verts.new((x, y, z0)) for x, y in outer]
        top = [bm.verts.new((cx + (x - cx) * top_in, cy + (y - cy) * top_in, top_out)) for x, y in outer]
        bm.faces.new(bot[::-1]); bm.faces.new(top)
        n = len(outer)
        for i in range(n): bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    else:
        ob_ = [bm.verts.new((x, y, z0)) for x, y in outer]; ot = [bm.verts.new((x, y, top_out)) for x, y in outer]
        it = [bm.verts.new((x, y, top_in)) for x, y in inner]; ib = [bm.verts.new((x, y, z0)) for x, y in inner]
        for i in range(len(outer) - 1):
            j = i + 1
            bm.faces.new((ot[i], ot[j], it[j], it[i])); bm.faces.new((ob_[i], ob_[j], ot[j], ot[i]))
            bm.faces.new((ib[j], ib[i], it[i], it[j])); bm.faces.new((ob_[j], ob_[i], ib[i], ib[j]))
        bm.faces.new((ob_[0], ot[0], it[0], ib[0])); bm.faces.new((ib[-1], it[-1], ot[-1], ob_[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(M[mat])
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    if bevel:
        bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.harden_normals = False
    return ob


def chord(r, a0, a1, n=1):
    return [(r * math.cos(a0 + (a1 - a0) * t / n), r * math.sin(a0 + (a1 - a0) * t / n)) for t in range(n + 1)]


def ring(M, coll, mat, corners, r0, r1, z0, top_out, top_in, gap=0.0, bevel=.018, phase=0.0, n=1, soft=False):
    """Ring split into one plate per side (n>1 makes each plate a curved arc), constant-width gap between plates."""
    for k in range(corners):
        a0 = phase + math.tau * k / corners; a1 = a0 + math.tau / corners
        ob = solid(M, coll, mat, chord(r1, a0 + gap / r1, a1 - gap / r1, n), chord(r0, a0 + gap / r0, a1 - gap / r0, n), z0, top_out, top_in, bevel)
        if soft: pillow(ob)


def pillow(ob, segments=4):
    """Rounded, softly shaded edges so plates read as carved/painted forms rather than flat CAD slabs."""
    for p in ob.data.polygons: p.use_smooth = True
    for m in ob.modifiers:
        if m.type == 'BEVEL': m.segments = segments; m.harden_normals = True; m.width = max(m.width, .035)
    return ob


def poly(r, corners, phase=0.0):
    return [(r * math.cos(phase + math.tau * k / corners), r * math.sin(phase + math.tau * k / corners)) for k in range(corners)]


def blade(M, coll, a, r, z, length, width, mat='gold'):
    """Gold sun ray: an eight-sided tapered spike with a rounded root, lying along angle a."""
    add('primitive_cone_add', M, mat, (math.cos(a) * r, math.sin(a) * r, z), (0, math.radians(90), a), (1.35, .75, 1), bevel=.012, smooth=True, coll=coll, vertices=8, radius1=width, radius2=0, depth=length)
    add('primitive_uv_sphere_add', M, mat, (math.cos(a) * (r - length * .48), math.sin(a) * (r - length * .48), z), coll=coll, segments=16, ring_count=8, radius=width * .7)


def petal(M, coll, a, r, z, length, width, height, trim=True):
    """Ivory petal arm with a gold rim showing around it (a slightly larger gold petal tucked underneath)."""
    c = (math.cos(a) * r, math.sin(a) * r)
    add('primitive_uv_sphere_add', M, 'ivory', (*c, z), (0, 0, a), (length, width, height), coll=coll, segments=32, ring_count=16, radius=1)
    if trim: add('primitive_uv_sphere_add', M, 'gold', (*c, z - height * .35), (0, 0, a), (length * 1.08, width * 1.22, height * .7), coll=coll, segments=32, ring_count=16, radius=1)


def pedestal(M, coll, p1, p2):
    """Static round sun-dial pedestal: eight domed ivory segments over starry enamel, gold rims and sun rays."""
    off = math.tau / 16
    solid(M, coll, 'nebula', poly(1.04, 64), None, 0, .15, 1.0, .01, 'Underlay')
    add('primitive_torus_add', M, 'gold', (0, 0, .13), coll=coll, major_radius=1.03, minor_radius=.035, major_segments=96, minor_segments=12)
    ring(M, coll, 'ivory', 8, .8, 1.01, .06, .19, .3, gap=.045, phase=off, n=8, soft=True)          # domed outer segments
    ring(M, coll, 'ivory_dark', 8, .88, .92, .2, .255, .262, gap=.12, phase=off, n=8, bevel=.006)    # engraved groove
    add('primitive_torus_add', M, 'gold', (0, 0, .31), coll=coll, major_radius=.79, minor_radius=.038, major_segments=96, minor_segments=12)
    ring(M, coll, 'ivory', 8, .5, .77, .2, .33, .4, gap=.04, phase=0, n=6, soft=True)             # staggered inner segments
    for k in range(8):                                  # small gold studs where the inner segments meet
        a = math.tau * k / 8; add('primitive_uv_sphere_add', M, 'gold', (math.cos(a) * .63, math.sin(a) * .63, .36), coll=coll, segments=16, ring_count=8, radius=.035)
    add('primitive_torus_add', M, 'gold', (0, 0, .4), coll=coll, major_radius=.5, minor_radius=.03, major_segments=96, minor_segments=12)
    solid(M, coll, 'nebula', poly(.5, 64), None, .2, .37, 1.0, .006, 'Well')
    for k in range(8):
        a = off + math.tau * k / 8                     # rays sit in the gaps: long on diagonals, short between
        big = k % 2 == 0
        blade(M, coll, a, 1.14 if big else 1.07, .17, .5 if big else .3, .14 if big else .1)
        b = math.tau * k / 8                            # oval gold setting + small crystal on each segment
        p = (math.cos(b) * .91, math.sin(b) * .91)
        add('primitive_uv_sphere_add', M, 'gold', (*p, .28), (0, 0, b), (.075, .05, .022), coll=coll, segments=24, ring_count=12, radius=1)
        shard(M, coll, (*p, .3), b, .16, .045, tilt=math.radians(4))
    if max(p1, p2) >= 3:  # milestone: a second, finer crown of rays outside the rim
        for k in range(8):
            a = math.tau * k / 8
            blade(M, coll, a, 1.08, .1, .2, .05)


def head(M, coll, p1, p2):
    """Compact rotating crown: three ivory petal arms around a faceted prism, ornate emitter on +Y."""
    z = .3; c90 = math.radians(90)
    add('primitive_cylinder_add', M, 'nebula', (0, 0, z + .04), coll=coll, vertices=48, radius=.42, depth=.08)
    for k in (1, 2):                                    # two rear petal arms
        petal(M, coll, c90 + math.tau * k / 3, .34, z + .12, .36, .16, .075)
    petal(M, coll, c90, .3, z + .12, .3, .2, .08)      # front arm carrying the emitter
    add('primitive_torus_add', M, 'gold', (0, 0, z + .17), coll=coll, major_radius=.27, minor_radius=.04, major_segments=64, minor_segments=12)
    disc = solid(M, coll, 'ivory', poly(.26, 48), None, z + .1, z + .22, .86, .03, 'Crown'); pillow(disc)
    # faceted prism: hex column with a pointed crown, held by three gold prongs
    solid(M, coll, 'crystal', poly(.13, 6), None, z + .2, z + .42, 1.0, .0, 'Column')
    add('primitive_cone_add', M, 'crystal', (0, 0, z + .5), smooth=False, coll=coll, vertices=6, radius1=.13, radius2=0, depth=.16)
    for k in range(3):
        a = c90 + math.radians(60) + math.tau * k / 3
        add('primitive_cone_add', M, 'gold', (math.cos(a) * .17, math.sin(a) * .17, z + .34), (0, math.radians(-16), a), (.8, 1.5, 1), bevel=.008, smooth=True, coll=coll, vertices=8, radius1=.045, radius2=.0, depth=.26)
    for r in range(1 + (p1 >= 2) + (p1 >= 5)):
        t = add('primitive_torus_add', M, 'gold', (0, 0, z + .3 + .05 * r), coll=coll, major_radius=.22 + .07 * r, minor_radius=.018 + .006 * (p1 >= 5), major_segments=64, minor_segments=10)
        t.rotation_euler = (math.radians(14 * r), math.radians(-8 * r), 0)
    add('primitive_uv_sphere_add', M, 'core', (0, .3, z + .26), coll=coll, segments=16, ring_count=8, radius=.045)
    # crystal sprays on the rear petal tips
    for k in (1, 2):
        a = c90 + math.tau * k / 3; p = Vector((math.cos(a) * .6, math.sin(a) * .6, z + .16))
        for d, ln in ((0, .32), (-30, .22), (30, .22)):
            shard(M, coll, p, a + math.radians(d), ln, .055, tilt=math.radians(14))
    # emitter: ivory collar, gold barrel with bands and fins, blue lens
    ln = .3 + .1 * (p1 >= 2); w = .085 + .015 * (p1 >= 1); y0 = .48
    add('primitive_uv_sphere_add', M, 'ivory', (0, y0 - .02, z + .17), coll=coll, segments=32, ring_count=16, radius=.13, scale=(1, 1, .7))
    add('primitive_cylinder_add', M, 'gold', (0, y0 + ln / 2, z + .17), (c90, 0, 0), bevel=.01, coll=coll, vertices=24, radius=w, depth=ln)
    for f in (.2, .62, 1.0):
        add('primitive_torus_add', M, 'gold', (0, y0 + ln * f, z + .17), (c90, 0, 0), coll=coll, major_radius=w + .012, minor_radius=.02, major_segments=32, minor_segments=8)
    add('primitive_cylinder_add', M, 'lens', (0, y0 + ln + .01, z + .17), (c90, 0, 0), coll=coll, vertices=24, radius=w - .018, depth=.02)
    for s in (-1, 1):
        add('primitive_cone_add', M, 'gold', (s * (w + .05), y0 + ln * .35, z + .17), (0, c90, c90 * (1 - s)), (1.4, .5, 1), bevel=.006, smooth=True, coll=coll, vertices=8, radius1=.055, radius2=0, depth=.13)
    if p1 >= 3:
        for s in (-1, 1): shard(M, coll, Vector((s * .16, y0 + .08, z + .2)), math.radians(90 - 14 * s), .32, .045, tilt=math.radians(6))
    # Prismatic Scatter refractor shards fanning from the rear
    for k in range([0, 1, 2, 2, 4, 6][min(p2, 5)]):
        side = 1 if k % 2 else -1; tier = k // 2
        a = math.radians(270 + side * (18 + 16 * tier))
        shard(M, coll, Vector((math.cos(a) * (.4 + .06 * tier), math.sin(a) * (.4 + .06 * tier), z + .2)), a, .34 + .05 * tier, .055, tilt=math.radians(10))


def camera(sc, view):
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    if view == 'showcase':
        cam.data.lens = 50; cam.location = (3.6, -5.4, 3.6)
        cam.rotation_euler = (Vector((0, .05, .45)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x = sc.render.resolution_y = 1254
    else:
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.95; cam.location = (0, 0, 10)
        sc.render.resolution_x = sc.render.resolution_y = 352


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = Path(argv[argv.index('--out') + 1]); out.mkdir(parents=True, exist_ok=True)
    state = argv[argv.index('--state') + 1] if '--state' in argv else '0_0'
    views = (argv[argv.index('--views') + 1] if '--views' in argv else 'top,base,head,showcase').split(',')
    samples = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 96
    size = int(argv[argv.index('--size') + 1]) if '--size' in argv else 0
    for state, view in [(st, vw) for st in state.split(',') for vw in views]:
        p1, p2 = map(int, state.split('_'))
        sc = setup(samples); M = materials()
        base_c = bpy.data.collections.new('Pedestal'); head_c = bpy.data.collections.new('Head')
        sc.collection.children.link(base_c); sc.collection.children.link(head_c)
        if view in ('top', 'base', 'showcase'): pedestal(M, base_c, p1, p2)
        if view in ('top', 'head', 'showcase'): head(M, head_c, p1, p2)
        for ob in head_c.objects: ob.location *= 1.3; ob.scale *= 1.3
        if view == 'showcase':  # aim the head toward camera-left for a 3/4 read
            turn = Euler((0, 0, math.radians(-40)))
            for ob in head_c.objects: ob.location.rotate(turn); ob.rotation_euler = (turn.to_matrix() @ ob.rotation_euler.to_matrix()).to_euler()
        camera(sc, view)
        if size and view != 'showcase': sc.render.resolution_x = sc.render.resolution_y = size
        sc.render.filepath = str(out / f'SP_{state}_{view}.png')
        bpy.ops.render.render(write_still=True)
        print('SB_PRISM_DONE', state, view, flush=True)


if __name__ == '__main__':
    main()
