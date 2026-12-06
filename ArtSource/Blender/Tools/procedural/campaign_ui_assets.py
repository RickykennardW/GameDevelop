"""Starfall Bastion: Galactic Campaign UI pieces as real metal, rendered top-down (Blender 5.x).

    blender -b --factory-startup --python campaign_ui_assets.py -- --out assets/ui/campaign/blender [--only medal_available,emblem_c1] [--samples 128]

Every piece is modelled from 2D outlines (extruded, bevelled curves), lit by the same studio rig
and rendered orthographically with a transparent background. Text is never baked in: numbers,
labels and button captions are drawn by the game so they stay sharp and translatable.
Nothing is saved (no .blend, no .blend1).
"""
import math, sys
from pathlib import Path

import bpy
from mathutils import Vector

TAU = math.tau


# ------------------------------------------------------------------------------------ materials
def principled(name, color, metal, rough, coat=0.0, emit=None, emit_strength=0.0, scratch=0.0, noise_scale=40.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_strength
    co = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = noise_scale; n.inputs['Detail'].default_value = 8
    nt.links.new(co.outputs['Object'], n.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .3; r.inputs['From Max'].default_value = .7
    r.inputs['To Min'].default_value = rough * .75; r.inputs['To Max'].default_value = rough * 1.25
    nt.links.new(n.outputs['Fac'], r.inputs['Value']); nt.links.new(r.outputs['Result'], b.inputs['Roughness'])
    if scratch:
        w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.inputs['Scale'].default_value = 140; w.inputs['Distortion'].default_value = 3
        nt.links.new(co.outputs['Object'], w.inputs['Vector'])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = scratch; bump.inputs['Distance'].default_value = .002
        nt.links.new(w.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def mats():
    return dict(
        gold=principled('Gold', (1.0, .68, .27), 1.0, .17, scratch=.03, noise_scale=12),
        gold_dark=principled('GoldDark', (.6, .38, .13), 1.0, .26, scratch=.03, noise_scale=12),
        steel=principled('Steel', (.34, .35, .4), 1.0, .3, scratch=.05),
        steel_dark=principled('SteelDark', (.1, .1, .13), 1.0, .38, scratch=.04),
        enamel=principled('Enamel', (.018, .016, .04), 0.0, .18, coat=1.0, noise_scale=8),
        enamel_red=principled('EnamelRed', (.12, .012, .01), 0.0, .2, coat=1.0, noise_scale=8),
        violet=principled('Violet', (.12, .04, .35), 0.0, .1, coat=1.0, emit=(.5, .2, 1.0), emit_strength=.9),
        ember=principled('Ember', (.4, .08, .01), 0.0, .2, coat=1.0, emit=(1.0, .35, .06), emit_strength=2.0),
        cloth=principled('Cloth', (.16, .018, .02), 0.0, .75, noise_scale=120),
    )


# ------------------------------------------------------------------------------------ shapes
def circle(r, n=96, cx=0.0, cy=0.0, a0=0.0):
    return [(cx + math.cos(a0 + TAU * k / n) * r, cy + math.sin(a0 + TAU * k / n) * r) for k in range(n)]


def star(points, r_out, r_in, a0=math.pi / 2):
    out = []
    for k in range(points * 2):
        r = r_out if k % 2 == 0 else r_in
        a = a0 + math.pi * k / points
        out.append((math.cos(a) * r, math.sin(a) * r))
    return out


def rot(poly, a):
    c, s = math.cos(a), math.sin(a)
    return [(x * c - y * s, x * s + y * c) for x, y in poly]


def move(poly, dx, dy):
    return [(x + dx, y + dy) for x, y in poly]


def solid(name, coll, loops, depth, bevel, mat, z=0.0, res=4):
    """Extrude closed 2D loops (nested loops become holes) into a bevelled solid."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = depth; cu.bevel_depth = bevel; cu.bevel_resolution = res
    for loop in loops:
        sp = cu.splines.new('POLY'); sp.points.add(len(loop) - 1)
        for p, (x, y) in zip(sp.points, loop): p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); ob.location.z = z + depth
    cu.materials.append(mat)
    return ob


def tube(name, coll, path, radius, mat, z=0.0, closed=True):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 4
    sp = cu.splines.new('POLY'); sp.points.add(len(path) - 1)
    for p, (x, y) in zip(sp.points, path): p.co = (x, y, z, 1)
    sp.use_cyclic_u = closed
    ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); cu.materials.append(mat)
    return ob


def rounded_rect(w, h, r, n=8):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, math.pi / 2), (-w / 2 + r, -h / 2 + r, math.pi), (w / 2 - r, -h / 2 + r, 3 * math.pi / 2)):
        for k in range(n + 1):
            a = a0 + math.pi / 2 * k / n
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


# ------------------------------------------------------------------------------------ pieces
def medal(coll, M, kind):
    """Celestial navigation marker: gold (available), steel (locked) or crowned boss medallion."""
    boss = kind == 'boss'; locked = kind == 'locked'
    ring = M['steel'] if locked else M['gold']; ring2 = M['steel_dark'] if locked else M['gold_dark']
    face = M['enamel_red'] if boss else M['enamel']
    R = .62 if not boss else .66
    # compass spikes behind the ring
    spikes = []
    for k in range(4):
        spikes.append(rot([(0, R + .32 + (.06 if boss else 0)), (.07, R - .05), (-.07, R - .05)], k * TAU / 4))
    for k in range(4):
        spikes.append(rot([(0, R + .14), (.045, R - .05), (-.045, R - .05)], TAU / 8 + k * TAU / 4))
    if boss:
        for k in range(8):
            spikes.append(rot([(0, R + .2), (.035, R - .05), (-.035, R - .05)], TAU / 16 + k * TAU / 8))
    for i, sp in enumerate(spikes):
        solid(f'spike{i}', coll, [sp], .03, .012, ring, 0)
    solid('ring_outer', coll, [circle(R), circle(R - .085)], .05, .016, ring, .02)
    solid('ring_inner', coll, [circle(R - .11), circle(R - .16)], .035, .01, ring2, .02)
    # small studs around the ring
    for k in range(16 if boss else 12):
        a = TAU * k / (16 if boss else 12)
        solid(f'stud{k}', coll, [circle(.018, 12, math.cos(a) * (R - .135), math.sin(a) * (R - .135))], .02, .008, ring, .04)
    solid('face', coll, [circle(R - .16)], .02, .004, face, .0)
    # faint engraved celestial rose on the face
    rose = star(8, R - .22, (R - .22) * .38, math.pi / 2)
    solid('rose', coll, [rose], .006, .002, ring2, .02)
    if boss:
        crown = [(-.3, R - .02), (-.34, R + .2), (-.17, R + .08), (0, R + .3), (.17, R + .08), (.34, R + .2), (.3, R - .02)]
        solid('crown', coll, [crown], .05, .015, M['gold'], .05)
        for x, y in ((-.34, R + .2), (0, R + .3), (.34, R + .2)):
            solid(f'gem{x}', coll, [circle(.035, 16, x, y)], .03, .015, M['ember'], .1)
    if not locked and not boss:
        solid('gem', coll, [circle(.03, 16, 0, R + .29)], .03, .014, M['violet'], .06)


def lock(coll, M):
    solid('body', coll, [rounded_rect(.7, .55, .08)], .14, .03, M['steel'], 0)
    solid('hole', coll, [circle(.07, 24, 0, .04), [(-.03, .0), (.03, .0), (.045, -.16), (-.045, -.16)]], .02, .005, M['steel_dark'], .14)
    arc = [(math.cos(a) * .24, .27 + math.sin(a) * .26) for a in [math.pi * k / 24 for k in range(25)]]
    tube('shackle', coll, arc, .055, M['steel'], .07, closed=False)


def emblem(coll, M, kind):
    G = M['gold']
    if kind == 'c1':  # flame
        def lobe(t, w, h, lean):
            return [(math.sin(math.pi * u) ** 1.2 * w * (1 if i == 0 else -1) + lean * u * u, -.7 + h * u)
                    for i, rng in ((0, range(0, 41)), (1, range(40, -1, -1))) for u in [k / 40 for k in rng]]
        outer = []
        for k in range(81):
            u = k / 80; a = math.pi * u
            r = .5 * math.sin(a) ** .8 * (1 - .55 * u) + .02
            outer.append((r + .12 * math.sin(u * 9) * u, -.72 + 1.75 * u ** 1.05))
        for k in range(80, -1, -1):
            u = k / 80; a = math.pi * u
            r = .5 * math.sin(a) ** .8 * (1 - .45 * u) + .02
            outer.append((-r + .1 * math.sin(u * 7 + 1) * u, -.72 + 1.55 * u ** 1.1))
        outer = [(x, y) for x, y in outer]
        inner = []
        for k in range(41):
            u = k / 40; inner.append((.2 * math.sin(math.pi * u) ** .9 * (1 - .5 * u), -.55 + .8 * u))
        for k in range(40, -1, -1):
            u = k / 40; inner.append((-.2 * math.sin(math.pi * u) ** .9 * (1 - .5 * u), -.55 + .7 * u))
        solid('flame', coll, [outer, inner], .08, .03, G)
        solid('core', coll, [inner], .04, .015, M['ember'])
    elif kind == 'c2':  # trident
        shaft = [(-.05, -.95), (.05, -.95), (.05, .2), (-.05, .2)]
        head = [(-.5, .2), (.5, .2), (.5, .78), (.42, .95), (.38, .32), (.11, .32), (.11, .82), (0, 1.0), (-.11, .82), (-.11, .32), (-.38, .32), (-.42, .95), (-.5, .78)]
        solid('shaft', coll, [shaft], .07, .025, G); solid('head', coll, [head], .08, .03, G)
        solid('guard', coll, [circle(.12, 32, 0, .1)], .1, .03, M['gold_dark'])
        solid('pearl', coll, [circle(.06, 24, 0, .1)], .12, .04, M['violet'])
    elif kind == 'c3':  # leaf
        L = []
        for k in range(40):
            t = k / 39; y = -.85 + 1.75 * t; w = .55 * math.sin(math.pi * t) ** .9
            L.append((w, y))
        R = [(-x, y) for x, y in reversed(L)]
        solid('leaf', coll, [L + R[1:-1]], .06, .03, G)
        solid('vein', coll, [[(-.025, -.85), (.025, -.85), (.012, .8), (-.012, .8)]], .09, .01, M['gold_dark'])
        for k in range(4):
            y = -.45 + k * .32
            solid(f'v{k}', coll, [[(0, y), (.36 - k * .06, y + .22), (.33 - k * .06, y + .25), (0, y + .05)]], .085, .008, M['gold_dark'])
            solid(f'w{k}', coll, [[(0, y), (-.36 + k * .06, y + .22), (-.33 + k * .06, y + .25), (0, y + .05)]], .085, .008, M['gold_dark'])
    elif kind == 'c4':  # snowflake
        for k in range(6):
            a = k * TAU / 6
            solid(f'arm{k}', coll, [rot([(-.045, 0), (.045, 0), (.03, .92), (0, 1.0), (-.03, .92)], a)], .07, .02, G)
            for d, s in ((.45, .28), (.7, .2)):
                for sgn in (-1, 1):
                    br = [(0, d - .03), (0, d + .03), (sgn * s * .9, d + s * .75), (sgn * s * .82, d + s * .82)]
                    solid(f'br{k}{d}{sgn}', coll, [rot(br, a)], .06, .015, G)
        solid('hub', coll, [star(6, .2, .12, 0)], .09, .02, M['gold_dark'])
    elif kind == 'c5':  # eclipse star
        solid('ring', coll, [circle(.78), circle(.66)], .06, .02, G)
        solid('star', coll, [star(4, 1.0, .16)], .08, .025, G)
        solid('star2', coll, [rot(star(4, .55, .12), math.pi / 4)], .07, .02, M['gold_dark'])
        solid('core', coll, [circle(.16, 32)], .1, .04, M['violet'])


def stat_icon(coll, M, kind):
    G = M['gold']
    if kind == 'waves':
        for i in range(3):
            y = .42 - i * .42
            top = [(x / 20 * 1.6 - .8, y + .12 * math.sin(x / 20 * TAU * 1.2)) for x in range(21)]
            bot = [(x, yy - .14) for x, yy in reversed(top)]
            solid(f'wave{i}', coll, [top + bot], .06, .025, G)
    elif kind == 'gold':
        for i, (x, y) in enumerate(((-.3, -.35), (.3, -.35), (0, -.05), (-.15, .25), (.22, .3))):
            solid(f'coin{i}', coll, [circle(.38, 48, x * .9, y * .9)], .07 + i * .03, .03, G, i * .02)
            solid(f'rim{i}', coll, [circle(.3, 48, x * .9, y * .9), circle(.26, 48, x * .9, y * .9)], .012, .004, M['gold_dark'], .07 + i * .05 + i * .02)
    elif kind == 'lives':
        heart = []
        for k in range(80):
            t = TAU * k / 80
            x = 16 * math.sin(t) ** 3; y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            heart.append((x / 17, y / 17 + .05))
        heart = [(x, y) for x, y in heart]
        solid('heart', coll, [heart], .12, .07, G)


def plate(coll, M, kind):
    if kind == 'launch':
        W, H, P = 3.0, .5, .3
        outer = [(-W / 2 - P, 0), (-W / 2, H / 2), (W / 2, H / 2), (W / 2 + P, 0), (W / 2, -H / 2), (-W / 2, -H / 2)]
        inner = [(-W / 2 - P + .09, 0), (-W / 2 + .04, H / 2 - .06), (W / 2 - .04, H / 2 - .06), (W / 2 + P - .09, 0), (W / 2 - .04, -H / 2 + .06), (-W / 2 + .04, -H / 2 + .06)]
        solid('rim', coll, [outer, inner], .06, .02, M['gold_dark'])
        solid('face', coll, [inner], .035, .03, M['gold'])
        for sgn in (-1, 1):
            chev = [(sgn * (W / 2 + P + .08), 0), (sgn * (W / 2 + P + .22), .2), (sgn * (W / 2 + P + .26), .2), (sgn * (W / 2 + P + .12), 0), (sgn * (W / 2 + P + .26), -.2), (sgn * (W / 2 + P + .22), -.2)]
            solid(f'chev{sgn}', coll, [chev], .04, .012, M['gold'])
    elif kind == 'back':
        W, H, P = 1.2, .42, .16
        outer = [(-W / 2 - P, 0), (-W / 2, H / 2), (W / 2 + P * .5, H / 2), (W / 2 + P * .5 + .12, 0), (W / 2 + P * .5, -H / 2), (-W / 2, -H / 2)]
        inner = [(x * .965, y * .8) for x, y in outer]
        solid('rim', coll, [outer, inner], .04, .012, M['gold_dark'])
        solid('face', coll, [inner], .02, .01, M['steel_dark'])


def frame(coll, M, kind):
    """Nine-slice frame: thin gold border tube with ornamented corners; centre left transparent."""
    S = 1.0 if kind == 'panel' else 1.0
    e = .92
    tube('border', coll, [(-e, -e), (e, -e), (e, e), (-e, e)], .012 if kind == 'card' else .016, M['gold'], .02)
    tube('inner', coll, [(-e + .05, -e + .05), (e - .05, -e + .05), (e - .05, e - .05), (-e + .05, e - .05)], .005, M['gold_dark'], .02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * e, sy * e)
            br = [(c[0], c[1]), (c[0] - sx * .3, c[1]), (c[0] - sx * .3, c[1] - sy * .035), (c[0] - sx * .035, c[1] - sy * .035), (c[0] - sx * .035, c[1] - sy * .3), (c[0], c[1] - sy * .3)]
            solid(f'br{sx}{sy}', coll, [br], .03, .01, M['gold'])
            solid(f'dia{sx}{sy}', coll, [move(rot([(0, .06), (.06, 0), (0, -.06), (-.06, 0)], 0), c[0] - sx * .12, c[1] - sy * .12)], .03, .01, M['gold'])
    if kind == 'panel':
        for sx, sy in ((0, 1), (0, -1)):
            solid(f'mid{sy}', coll, [move([(0, .06), (.09, 0), (0, -.06), (-.09, 0)], 0, sy * e)], .03, .01, M['gold'])


BANNER_DYES = {'c1': (.24, .04, .012), 'c2': (.006, .085, .1), 'c3': (.02, .09, .022), 'c4': (.03, .075, .2), 'c5': (.085, .025, .21)}


def banner(coll, M, dye=None):
    import bmesh
    from mathutils import noise
    bm = bmesh.new()
    W, H = .9, 2.0
    nx, ny = 18, 40
    verts = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = -W / 2 + W * i / nx; y = H / 2 - H * j / ny
            tip = max(0, (j / ny - .82) / .18)
            if abs(x) > W / 2 * (1 - tip) + 1e-6 and tip > 0:
                x = math.copysign(W / 2 * (1 - tip), x)
            z = .03 * math.sin(x * 9 + y * 2) + .02 * noise.noise(Vector((x * 3, y * 3, 0)))
            verts[i, j] = bm.verts.new((x, y, z))
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((verts[i, j], verts[i + 1, j], verts[i + 1, j + 1], verts[i, j + 1]))
    me = bpy.data.meshes.new('banner'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    cloth = M['cloth'] if dye is None else principled('Cloth_' + dye, BANNER_DYES[dye], 0.0, .75, noise_scale=120)
    ob = bpy.data.objects.new('banner', me); coll.objects.link(ob); me.materials.append(cloth)
    tube('rod', coll, [(-W / 2 - .12, H / 2 + .03), (W / 2 + .12, H / 2 + .03)], .035, M['gold'], .06, closed=False)
    edge = [(-W / 2 + .04, H / 2 - .02), (-W / 2 + .04, -H / 2 + H * .18 - .02), (0, -H / 2 + .05), (W / 2 - .04, -H / 2 + H * .18 - .02), (W / 2 - .04, H / 2 - .02)]
    tube('trim', coll, edge, .012, M['gold'], .05, closed=False)


PIECES = {
    'medal_available': (256, 1.05, lambda c, M: medal(c, M, 'available')),
    'medal_locked': (256, 1.05, lambda c, M: medal(c, M, 'locked')),
    'medal_boss': (256, 1.05, lambda c, M: medal(c, M, 'boss')),
    'lock': (96, .55, lock),
    'emblem_c1': (192, 1.05, lambda c, M: emblem(c, M, 'c1')),
    'emblem_c2': (192, 1.05, lambda c, M: emblem(c, M, 'c2')),
    'emblem_c3': (192, 1.05, lambda c, M: emblem(c, M, 'c3')),
    'emblem_c4': (192, 1.05, lambda c, M: emblem(c, M, 'c4')),
    'emblem_c5': (192, 1.05, lambda c, M: emblem(c, M, 'c5')),
    'icon_waves': (96, .95, lambda c, M: stat_icon(c, M, 'waves')),
    'icon_gold': (96, .95, lambda c, M: stat_icon(c, M, 'gold')),
    'icon_lives': (96, .95, lambda c, M: stat_icon(c, M, 'lives')),
    'plate_launch': ((640, 112), 2.45, lambda c, M: plate(c, M, 'launch')),
    'plate_back': ((256, 80), .86, lambda c, M: plate(c, M, 'back')),
    'frame_panel': (384, 1.0, lambda c, M: frame(c, M, 'panel')),
    'frame_card': (256, 1.0, lambda c, M: frame(c, M, 'card')),
    'banner': ((200, 400), 1.12, banner),
    'banner_c1': ((200, 400), 1.12, lambda c, M: banner(c, M, 'c1')),
    'banner_c2': ((200, 400), 1.12, lambda c, M: banner(c, M, 'c2')),
    'banner_c3': ((200, 400), 1.12, lambda c, M: banner(c, M, 'c3')),
    'banner_c4': ((200, 400), 1.12, lambda c, M: banner(c, M, 'c4')),
    'banner_c5': ((200, 400), 1.12, lambda c, M: banner(c, M, 'c5')),
}


def setup(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
        for d in prefs.devices: d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.film_transparent = True; sc.render.filter_size = 1.0
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.location = (0, 0, 10)
    world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
    nt = world.node_tree; bg = nt.nodes['Background']
    # Soft studio dome: bright above, dark below, so flat metal tops show a gradient sheen.
    tc = nt.nodes.new('ShaderNodeTexCoord'); grad = nt.nodes.new('ShaderNodeTexGradient')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (.02, .018, .03, 1); ramp.color_ramp.elements[1].color = (.07, .06, .085, 1)
    ramp.color_ramp.elements[0].position = .5
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
    for name, loc, size, energy, color in (('Key', (-5, 5, 6), 2.5, 260, (1, .93, .82)), ('Rim', (5, -4, 2.5), 2, 90, (.7, .55, 1.0)), ('Top', (1.5, 1.5, 9), 2.0, 70, (1, .97, .92))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')); sc.collection.objects.link(L)
        L.data.size = size; L.data.energy = energy; L.data.color = color; L.location = loc
        L.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return sc, cam


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = Path(argv[argv.index('--out') + 1]); only = set(argv[argv.index('--only') + 1].split(',')) if '--only' in argv else None
    samples = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 128
    bpy.context.preferences.filepaths.save_version = 0
    sc, cam = setup(samples)
    M = mats()
    out.mkdir(parents=True, exist_ok=True)
    for name, (res, scale, build) in PIECES.items():
        if only and name not in only: continue
        coll = bpy.data.collections.new(name); sc.collection.children.link(coll)
        build(coll, M)
        w, h = (res, res) if isinstance(res, int) else res
        sc.render.resolution_x, sc.render.resolution_y = w, h
        cam.data.ortho_scale = scale * 2
        sc.render.filepath = str(out / f'ui_{name}.png')
        bpy.ops.render.render(write_still=True)
        for ob in list(coll.objects):
            data = ob.data; bpy.data.objects.remove(ob)
            if data and data.users == 0:
                (bpy.data.curves if isinstance(data, bpy.types.Curve) else bpy.data.meshes).remove(data)
        bpy.data.collections.remove(coll)
        print('SB_UI_DONE', name, flush=True)


if __name__ == '__main__':
    main()
