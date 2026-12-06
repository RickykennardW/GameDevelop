"""Procedural source for the Astral Refinery map structures (restorable economic ruins).

    blender -b --factory-startup --python astral_refinery.py -- --chapter 1     (1..5)

Builds ArtSource/Blender/Environment/ChapterNN/C0N_ENV_ASTRAL_REFINERY_001.blend. The .blend is the editable
source afterwards; the exporter (ArtSource/Tools/BlenderPipeline) renders its states:

    ruin     abandoned facility: broken arch, toppled crucible, cold core, cracked plinth, rubble
    t1       Astral Refinery: restored plinth and arch, molten core crucible, two conduits, banners
    t2       Stellar Extractor: + two collection vessels, orbital collector arms, larger core
    t3       Celestial Foundry: + armillary rings, crowned pillars, ore tray, four banners
    cleared  dismantled site: low rubble only (used for the clearing effect, then removed)

All states share one origin (ground contact z = 0, footprint centred) and the same plinth radius, so the
pivot and footprint never change between tiers. Model units are metres; the structure512 profile frames
6.4 m at 80 px/m, the same density as the ore rocks. Nothing outside the .blend is written; no .blend1.
Chapter kits share the builder vocabulary and the round 2.0 m foundation (one gameplay footprint) but each
defines its own architecture (see KITS): 1 Emberfall arch + molten crucible, 2 Abyssal tidal basin under coral
rib arches, 3 Verdant standing stones + floating aether seed, 4 Frostvoid drill derrick over a borehole,
5 Eclipse gold collector dish + eclipse orb.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

TAU = math.tau
BLENDER_ROOT = Path(__file__).resolve().parents[2]   # ArtSource/Blender


# ============================================================================ materials
def _in(bsdf, *names):
    for n in names:
        if n in bsdf.inputs: return bsdf.inputs[n]
    raise KeyError(names)


class NB:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True
        self.t = self.m.node_tree; self.t.nodes.clear()
        self.out = self.n('ShaderNodeOutputMaterial')
        self.co = self.n('ShaderNodeTexCoord').outputs['Object']

    def n(self, kind, **kw):
        node = self.t.nodes.new(kind)
        for k, v in kw.items():
            if k.startswith('_'): setattr(node, k[1:], v)
            else: node.inputs[k].default_value = v
        return node

    def link(self, a, b): self.t.links.new(a, b)

    def noise(self, scale, detail=6, rough=.55):
        x = self.n('ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough); self.link(self.co, x.inputs['Vector']); return x

    def ramp(self, fac, stops):
        r = self.n('ShaderNodeValToRGB'); cr = r.color_ramp
        cr.elements[0].position, cr.elements[0].color = stops[0][0], (*stops[0][1], 1)
        cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
        for p, c in stops[1:-1]:
            e = cr.elements.new(p); e.color = (*c, 1)
        self.link(fac, r.inputs['Fac']); return r.outputs['Color']

    def mrange(self, v, a, b, c=0.0, d=1.0):
        m = self.n('ShaderNodeMapRange'); m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b
        m.inputs['To Min'].default_value = c; m.inputs['To Max'].default_value = d; self.link(v, m.inputs['Value']); return m.outputs['Result']

    def math(self, op, a, b):
        m = self.n('ShaderNodeMath', _operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: self.link(v, m.inputs[i])
        return m.outputs[0]

    def mixc(self, fac, a, b, blend='MIX'):
        m = self.n('ShaderNodeMix', _data_type='RGBA', _blend_type=blend)
        for sock, v in ((m.inputs['Factor'], fac), (m.inputs[6], a), (m.inputs[7], b)):
            if isinstance(v, (int, float)): sock.default_value = v
            elif isinstance(v, tuple): sock.default_value = (*v, 1) if len(v) == 3 else v
            else: self.link(v, sock)
        return m.outputs[2]

    def bump(self, h, strength, dist=.02):
        b = self.n('ShaderNodeBump', Strength=strength, Distance=dist); self.link(h, b.inputs['Height']); return b.outputs['Normal']

    def cavity(self, lo=.42, hi=.56):
        """Pointiness: darkens creases and lifts edges (cheap, convincing wear on hard surfaces)."""
        g = self.n('ShaderNodeNewGeometry'); return self.mrange(g.outputs['Pointiness'], lo, hi)

    def bsdf(self, color, rough, metal=0.0, normal=None, emit=None, emit_strength=0.0, coat=0.0, transmission=0.0, ior=1.5, sheen=0.0):
        b = self.n('ShaderNodeBsdfPrincipled')
        for sock, v in ((_in(b, 'Base Color'), color), (_in(b, 'Roughness'), rough), (_in(b, 'Metallic'), metal)):
            if isinstance(v, (int, float)): sock.default_value = v
            elif isinstance(v, tuple): sock.default_value = (*v, 1) if len(v) == 3 else v
            else: self.link(v, sock)
        if normal is not None: self.link(normal, _in(b, 'Normal'))
        if emit is not None:
            s = _in(b, 'Emission Color', 'Emission')
            if isinstance(emit, tuple): s.default_value = (*emit, 1)
            else: self.link(emit, s)
            es = _in(b, 'Emission Strength')
            if isinstance(emit_strength, (int, float)): es.default_value = emit_strength
            else: self.link(emit_strength, es)
        if coat: _in(b, 'Coat Weight', 'Clearcoat').default_value = coat
        if transmission: _in(b, 'Transmission Weight', 'Transmission').default_value = transmission; _in(b, 'IOR').default_value = ior
        if sheen: _in(b, 'Sheen Weight', 'Sheen').default_value = sheen
        self.link(b.outputs[0], self.out.inputs['Surface']); return self.m


def mat_stone(name, a, b, crack_glow=None, glow_strength=0.0, scale=2.2, crevice=.03, rough=.82):
    """Weathered stone: two-tone noise albedo, fracture network (Voronoi edges) and optional glowing cracks."""
    nb = NB(name)
    base = nb.ramp(nb.noise(scale, 10, .6).outputs['Fac'], [(.3, a), (.55, tuple(x * .6 + y * .4 for x, y in zip(a, b))), (.75, b)])
    v = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=scale * 2.2); nb.link(nb.co, v.inputs['Vector'])
    crack = nb.mrange(v.outputs['Distance'], 0, crevice, 1, 0)
    col = nb.mixc(nb.math('MULTIPLY', crack, .75), base, (0.004, 0.003, 0.003))
    col = nb.mixc(nb.math('MULTIPLY', nb.cavity(.44, .52), .2), col, tuple(x * .5 for x in a), 'MULTIPLY')
    h = nb.math('SUBTRACT', nb.noise(scale * 5, 8, .6).outputs['Fac'], nb.math('MULTIPLY', crack, .9))
    emit, es = None, 0.0
    if crack_glow:
        mask = nb.mrange(nb.noise(.9, 2).outputs['Fac'], .6, .66)   # only a few seams glow
        fine = nb.mrange(v.outputs['Distance'], 0, crevice * .3, 1, 0)
        es = nb.math('MULTIPLY', nb.math('MULTIPLY', fine, mask), glow_strength); emit = crack_glow
    return nb.bsdf(col, rough, 0.0, nb.bump(h, .45), emit, es)


def mat_metal(name, color, rough=.3, metal=1.0, wear=.25, tarnish=None):
    nb = NB(name)
    n = nb.noise(14, 8, .6).outputs['Fac']
    col = nb.mixc(nb.math('MULTIPLY', nb.mrange(n, .35, .7), wear), color, tuple(c * .55 for c in color))
    if tarnish: col = nb.mixc(nb.math('MULTIPLY', nb.mrange(nb.noise(3.5, 6).outputs['Fac'], .45, .62), tarnish[1]), col, tarnish[0])
    col = nb.mixc(nb.math('MULTIPLY', nb.math('SUBTRACT', 1.0, nb.cavity(.46, .52)), .45), col, tuple(c * .35 for c in color))
    r = nb.mrange(n, .3, .75, rough * .7, rough * 1.35)
    return nb.bsdf(col, r, metal, nb.bump(nb.noise(40, 4).outputs['Fac'], .06, .005))


def mat_ivory(name, color=(.58, .52, .43), rough=.42):
    """Astral ceramic-stone plating of the tower civilisation (Star Cannon / Nebula Bloom bodies)."""
    nb = NB(name)
    n = nb.noise(6, 8, .55).outputs['Fac']
    col = nb.mixc(nb.math('MULTIPLY', nb.mrange(n, .35, .75), .35), color, tuple(c * .7 for c in color))
    col = nb.mixc(nb.math('MULTIPLY', nb.math('SUBTRACT', 1.0, nb.cavity(.47, .52)), .55), col, tuple(c * .3 for c in color))
    return nb.bsdf(col, rough, 0.0, nb.bump(nb.noise(30, 6).outputs['Fac'], .08, .006), coat=.25)


def mat_magma(name, hot=(1.0, .42, .06), strength=9.0, crust=(.02, .012, .01)):
    nb = NB(name)
    v = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=5.0, Randomness=1.0); nb.link(nb.co, v.inputs['Vector'])
    flow = nb.mrange(v.outputs['Distance'], 0, .045, 1, 0)
    glow = nb.math('MAXIMUM', flow, nb.mrange(nb.noise(3, 4).outputs['Fac'], .52, .7, 0, .4))   # dark crust plates, bright seams
    col = nb.mixc(glow, crust, (.6, .12, .01))
    return nb.bsdf(col, .55, 0.0, nb.bump(nb.math('SUBTRACT', 1.0, glow), .5), hot, nb.math('MULTIPLY', glow, strength))


def mat_crystal(name, color, emit, strength):
    nb = NB(name)
    n = nb.mrange(nb.noise(5, 3).outputs['Fac'], .3, .7, .6, 1.4)
    return nb.bsdf(color, .12, 0.0, None, emit, nb.math('MULTIPLY', n, strength), transmission=.25, ior=1.6, coat=.6)


def mat_cloth(name, color, emblem=None):
    nb = NB(name)
    n = nb.noise(60, 3).outputs['Fac']
    col = nb.mixc(nb.math('MULTIPLY', nb.mrange(n, .3, .7), .3), color, tuple(c * .6 for c in color))
    return nb.bsdf(col, .85, 0.0, nb.bump(n, .15, .003), sheen=.6)


# ============================================================================ geometry
def obj(name, coll, bm, mat, smooth=False, mods=()):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    for kind, kw in mods:
        m = o.modifiers.new(kind.lower(), kind)
        for k, v in kw.items(): setattr(m, k, v)
    return o


def place(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    o.location = loc; o.rotation_euler = Euler(rot); o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return o


def lathe(name, coll, prof, mat, seg=56, arc=TAU, a0=0.0, cap=True, smooth=True):
    """Surface of revolution from (r, z) profile points; partial arcs make broken vessels."""
    bm = bmesh.new(); rings = []
    full = abs(arc - TAU) < 1e-6; steps = seg if full else max(3, int(seg * arc / TAU)) + 1
    for i in range(steps):
        a = a0 + arc * i / (seg if full else steps - 1)
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof])
    n = len(rings)
    for i in range(n if full else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for j in range(len(prof) - 1):
            bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    if not full and cap:
        closed = tuple(prof[0]) == tuple(prof[-1])
        for ring in (rings[0], rings[-1]):
            if closed: bm.faces.new(ring[:-1]); continue      # solid section (curb blocks)
            ctr = bm.verts.new((0, 0, sum(z for _, z in prof) / len(prof)))
            for j in range(len(prof) - 1): bm.faces.new((ctr, ring[j], ring[j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, coll, bm, mat, smooth, [('BEVEL', dict(width=.006, segments=1, limit_method='ANGLE'))])


def block(name, coll, size, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=.025, rough=.0, seed=0, sub=1):
    """Cut stone / machined block; rough > 0 chips and erodes it (weathered masonry)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if rough:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(size) * .14, segments=2, affect='EDGES')
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=sub, use_grid_fill=True)
        for v in bm.verts:
            p = v.co * 2.3 + Vector((seed * 3.1, seed * 1.7, seed * .9))
            v.co += v.normal * (noise.noise(p) * rough - abs(noise.noise(p * 2.7)) * rough * .6)
    o = obj(name, coll, bm, mat, smooth=bool(rough), mods=[] if rough else [('BEVEL', dict(width=bevel, segments=2, limit_method='ANGLE'))])
    return place(o, loc, rot)


def torus(name, coll, R, r, mat, a0=0.0, arc=TAU, seg=64, rseg=12, loc=(0, 0, 0), rot=(0, 0, 0), flat=1.0):
    bm = bmesh.new(); full = abs(arc - TAU) < 1e-6; steps = seg if full else max(3, int(seg * arc / TAU)) + 1; rings = []
    for i in range(steps):
        a = a0 + arc * i / (seg if full else steps - 1)
        c = Vector((R * math.cos(a), R * math.sin(a), 0)); out = Vector((math.cos(a), math.sin(a), 0))
        rings.append([bm.verts.new(c + out * r * math.cos(b) + Vector((0, 0, r * flat * math.sin(b)))) for b in [TAU * k / rseg for k in range(rseg)]])
    for i in range(steps if full else steps - 1):
        A, B = rings[i], rings[(i + 1) % steps]
        for j in range(rseg): bm.faces.new((A[j], B[j], B[(j + 1) % rseg], A[(j + 1) % rseg]))
    if not full:
        for ring in (rings[0], rings[-1]): bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return place(obj(name, coll, bm, mat, True), loc, rot)


def tube(name, coll, pts, radius, mat, res=10):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.resolution_u = res; cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu); coll.objects.link(o); return o


def crystal(name, coll, base, axis, length, radius, mat, sides=6, rng=None):
    rng = rng or random.Random(1)
    axis = Vector(axis).normalized(); q = axis.to_track_quat('Z', 'Y')
    bm = bmesh.new(); ring0, ring1 = [], []
    for k in range(sides):
        a = TAU * k / sides + rng.uniform(-.12, .12); rr = radius * rng.uniform(.85, 1.1)
        ring0.append(bm.verts.new((math.cos(a) * rr * .8, math.sin(a) * rr * .8, 0)))
        ring1.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, length * .72)))
    tip = bm.verts.new((rng.uniform(-.2, .2) * radius, rng.uniform(-.2, .2) * radius, length))
    for k in range(sides):
        j = (k + 1) % sides
        bm.faces.new((ring0[k], ring0[j], ring1[j], ring1[k])); bm.faces.new((ring1[k], ring1[j], tip))
    bm.faces.new(list(reversed(ring0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj(name, coll, bm, mat)
    o.matrix_world = Matrix.Translation(base) @ q.to_matrix().to_4x4()
    return o


def cluster(prefix, coll, at, mat, rng, count, scale, spread=.35, up=1.0):
    for i in range(count):
        main = i == 0
        ax = Vector((rng.uniform(-spread, spread), rng.uniform(-spread, spread), up)) if not main else Vector((rng.uniform(-.05, .05), rng.uniform(-.05, .05), 1))
        L = scale * (1.0 if main else rng.uniform(.38, .7)); R = scale * (.17 if main else rng.uniform(.08, .13))
        off = Vector((rng.uniform(-.1, .1), rng.uniform(-.1, .1), 0)) * scale * (0 if main else 1.8)
        crystal(f'{prefix}_{i}', coll, Vector(at) + off, ax, L, R, mat, rng=rng)


def star(name, coll, r_out, r_in, mat, points=4, depth=.03, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Compass star emblem (raised, bevelled centre ridge)."""
    bm = bmesh.new(); ring = []
    for k in range(points * 2):
        a = math.pi / 2 + math.pi * k / points; r = r_out if k % 2 == 0 else r_in
        ring.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, 0)))
    top = bm.verts.new((0, 0, depth)); bot = bm.verts.new((0, 0, -depth * .2))
    for k in range(len(ring)):
        j = (k + 1) % len(ring); bm.faces.new((ring[k], ring[j], top)); bm.faces.new((ring[j], ring[k], bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return place(obj(name, coll, bm, mat), loc, rot)


def banner(prefix, coll, M, x, y, h=1.55, torn=0.0, tilt=(0, 0), seed=0):
    """Pole, crossbar, hanging cloth with a gold compass emblem facing the camera (-Y)."""
    rng = random.Random(seed)
    pole = lathe(prefix + '_Pole', coll, [(0, 0), (.035, 0), (.03, h), (0, h)], M['iron'], seg=12)
    fin = crystal(prefix + '_Finial', coll, Vector((0, 0, h)), (0, 0, 1), .16, .04, M['gold'], 4, rng)
    bar = tube(prefix + '_Bar', coll, [Vector((-.24, -.02, h - .1)), Vector((.24, -.02, h - .1))], .018, M['gold'])
    bm = bmesh.new(); W, H = .42, .78 * (1 - torn * .25); nx, nz = 6, 10; grid = []
    for iz in range(nz + 1):
        row = []
        for ix in range(nx + 1):
            u, v = ix / nx, iz / nz
            zz = -v * H
            if torn and iz == nz: zz += rng.uniform(0, .22) * torn
            row.append(bm.verts.new(((u - .5) * W, -.035 - .03 * math.sin(u * 5 + v * 3 + seed) * v, h - .12 + zz)))
        grid.append(row)
    for iz in range(nz):
        for ix in range(nx): bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
    # swallow-tail point
    tip = bm.verts.new((0, -.04, h - .12 - H - .14 * (1 - torn)))
    bm.faces.new((grid[nz][nx // 2], grid[nz][nx // 2 + 1], tip)); bm.faces.new((grid[nz][nx // 2 - 1], grid[nz][nx // 2], tip))
    cloth = obj(prefix + '_Cloth', coll, bm, M['cloth'], True, [('SOLIDIFY', dict(thickness=.008))])
    emb = star(prefix + '_Emblem', coll, .13, .035, M['gold'], 4, .012, (0, -.062, h - .12 - H * .45), (math.pi / 2, 0, 0))
    ring = torus(prefix + '_EmblemRing', coll, .1, .006, M['gold'], loc=(0, -.058, h - .12 - H * .45), rot=(math.pi / 2, 0, 0), rseg=6)
    parts = [pole, fin, bar, cloth, emb, ring]
    base = bpy.data.objects.new(prefix, None); coll.objects.link(base)
    for p in parts: p.parent = base
    base.location = (x, y, 0); base.rotation_euler = (tilt[0], tilt[1], 0)
    return base


def scatter_rubble(prefix, coll, mat, rng, n, r0, r1, size=(.06, .16), avoid=()):
    for i in range(n):
        for _ in range(20):
            a = rng.uniform(0, TAU); r = rng.uniform(r0, r1); x, y = math.cos(a) * r, math.sin(a) * r * .9
            if all(math.hypot(x - ax, y - ay) > ar for ax, ay, ar in avoid): break
        s = rng.uniform(*size)
        block(f'{prefix}_{i}', coll, (s * rng.uniform(1, 1.6), s, s * .7), mat, (x, y, s * .2), (rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.uniform(0, 6)),
              rough=s * .35, seed=i + rng.random() * 50, sub=1)


# ============================================================================ chapter 1: Thermal Astral Refinery
PLINTH_R, PLINTH_IN, PLINTH_H = 2.0, 1.68, .2
ARCH_Y, PILLAR_X, PILLAR_TOP = 1.2, 1.2, 1.3
ARCH_RISE = .55            # flattened arch keeps the cast shadow inside the frame


def emberfall_materials():
    return dict(
        basalt=mat_stone('C01_Ref_Basalt', (.04, .033, .032), (.19, .16, .15),   # dressed masonry reads lighter than raw basalt
                          (1.0, .32, .05), 3.5),
        basalt_cold=mat_stone('C01_Ref_Basalt_Cold', (.035, .03, .03), (.16, .14, .13), (1.0, .28, .05), 1.2),
        rubble=mat_stone('C01_Ref_Rubble', (.035, .03, .03), (.15, .13, .12), None, 0, scale=3.0),
        obsidian=NB('C01_Ref_Obsidian').bsdf((.006, .005, .008), .12, 0.0, None, coat=1.0),
        ivory=mat_metal('C01_Ref_Bronze', (.34, .21, .11), .42, 1.0, .45, ((.05, .035, .03), .4)),
        ivory_worn=mat_metal('C01_Ref_Bronze_Worn', (.16, .11, .07), .7, .9, .8, ((.03, .025, .02), .8)),
        gold=mat_metal('C01_Ref_Gold', (.95, .66, .28), .28),
        gold_tarnished=mat_metal('C01_Ref_Gold_Tarnished', (.5, .34, .15), .55, .9, .5, ((.06, .05, .04), .7)),
        iron=mat_metal('C01_Ref_Iron', (.07, .062, .07), .42, .85),
        magma=mat_magma('C01_Ref_Magma', (1.0, .3, .03), strength=1.8),
        magma_gold=mat_magma('C01_Ref_Magma_Gold', (1.0, .45, .06), 2.4, (.05, .03, .01)),
        crust=mat_magma('C01_Ref_Crust_Cold', (1.0, .3, .05), .35),
        amber=mat_crystal('C01_Ref_Amber', (.5, .16, .02), (1.0, .36, .04), .7),
        amber_hot=mat_crystal('C01_Ref_Amber_Hot', (.62, .24, .03), (1.0, .42, .06), 1.1),
        amber_dead=mat_crystal('C01_Ref_Amber_Dead', (.18, .09, .04), (1.0, .4, .1), .08),
        cloth=mat_cloth('C01_Ref_Banner', (.085, .03, .19)),
        cloth_faded=mat_cloth('C01_Ref_Banner_Faded', (.06, .035, .09)),
    )


def plinth(prefix, coll, M, broken=None, rng=None, inlay=True):
    """Ring of curved basalt curb blocks around the paved site (the paving itself is baked into the level)."""
    rng = rng or random.Random(3); n = 18; gap = .012
    for i in range(n):
        if broken and i in broken.get('missing', ()): continue
        a0 = TAU * i / n + gap; arc = TAU / n - gap * 2
        sink = broken.get('sink', {}).get(i, 0) if broken else 0
        o = lathe(f'{prefix}_Curb_{i}', coll, [(PLINTH_IN, 0), (PLINTH_R, 0), (PLINTH_R, PLINTH_H * .82), (PLINTH_R - .05, PLINTH_H), (PLINTH_IN + .03, PLINTH_H), (PLINTH_IN, PLINTH_H * .85), (PLINTH_IN, 0)],
                  M['basalt'] if not broken else M['basalt_cold'], seg=72, arc=arc, a0=a0, smooth=False)
        o.location.z = -sink
        if broken and i in broken.get('tilt', {}): o.rotation_euler = broken['tilt'][i]
        if inlay and not broken:
            torus(f'{prefix}_Inlay_{i}', coll, PLINTH_R - .1, .012, M['gold'], a0=a0 + .01, arc=arc - .02, seg=72, loc=(0, 0, PLINTH_H + .002), rseg=6, flat=.5)
    if not broken:
        for k in range(4):   # gold compass studs on the cardinal blocks
            a = TAU * k / 4 + math.pi / 4
            star(f'{prefix}_Stud_{k}', coll, .09, .03, M['gold'], 4, .02, (math.cos(a) * (PLINTH_R - .16), math.sin(a) * (PLINTH_R - .16), PLINTH_H + .005))


def pillar(prefix, coll, M, x, blocks=4, crown=False, cold=False, rng=None):
    rng = rng or random.Random(x * 10)
    z = 0.0; mat = M['basalt_cold'] if cold else M['basalt']
    block(prefix + '_Base', coll, (.5, .5, .16), M['obsidian'], (x, ARCH_Y, .08), bevel=.02)
    z = .16
    hs = [.3, .28, .3, .26][:blocks]
    for i, hgt in enumerate(hs):
        w = .4 - i * .012
        block(f'{prefix}_Stone_{i}', coll, (w, w, hgt - .015), mat, (x + rng.uniform(-.01, .01), ARCH_Y, z + hgt / 2), (0, 0, rng.uniform(-.05, .05)),
              rough=.018, seed=rng.random() * 90 + i, sub=2)
        z += hgt
    if blocks == 4:
        torus(prefix + '_Band', coll, .25, .02, M['gold'] if not cold else M['gold_tarnished'], loc=(x, ARCH_Y, z - .02), rseg=8, seg=4, rot=(0, 0, math.pi / 4))
        block(prefix + '_Cap', coll, (.46, .46, .09), M['obsidian'], (x, ARCH_Y, z + .045))
        if crown:
            block(prefix + '_CrownPlate', coll, (.3, .3, .06), M['gold'], (x, ARCH_Y, z + .12), (0, 0, math.pi / 4), bevel=.012)
            crystal(prefix + '_CrownCrystal', coll, Vector((x, ARCH_Y, z + .14)), (0, 0, 1), .42, .07, M['amber_hot'], 6, rng)
    return z


def arch(prefix, coll, M, keep=None, cold=False, keystone=True):
    """Semicircular voussoir arch springing from both pillar tops (XZ plane behind the core)."""
    R = PILLAR_X; zc = PILLAR_TOP + .09; n = 11; mat = M['basalt_cold'] if cold else M['basalt']
    for i in range(n):
        if keep is not None and i not in keep: continue
        a = math.pi * (i + .5) / n
        x, z = R * math.cos(a), zc + R * math.sin(a) * ARCH_RISE
        key = i == n // 2
        size = (.2, .36, .3) if not key else (.24, .4, .36)
        block(f'{prefix}_Voussoir_{i}', coll, size, M['obsidian'] if key else mat, (x, ARCH_Y, z), (0, -(a - math.pi / 2), 0), rough=.012, seed=i * 7 + 3, sub=1)
    if keystone and (keep is None or n // 2 in keep):
        star(prefix + '_KeyStar', coll, .22, .06, M['gold'], 4, .04, (0, ARCH_Y - .21, zc + R * ARCH_RISE), (math.pi / 2, 0, 0))
        torus(prefix + '_KeyRing', coll, .17, .012, M['gold'], loc=(0, ARCH_Y - .2, zc + R * ARCH_RISE), rot=(math.pi / 2, 0, 0), rseg=6)


CRUCIBLE = [(0, 0), (.5, 0), (.52, .08), (.36, .14), (.32, .32), (.4, .42), (.56, .62), (.64, .86), (.7, .92), (.7, .98), (.6, 1.0), (.57, .9), (.5, .62), (0, .56)]   # open bowl: inner wall drops below the melt


def crucible(prefix, coll, M, loc=(0, 0, 0), scale=1.0, molten='magma', cold=False, arc=TAU, a0=0.0, tilt=(0, 0, 0)):
    root = bpy.data.objects.new(prefix, None); coll.objects.link(root)
    body = lathe(prefix + '_Body', coll, CRUCIBLE, M['ivory_worn'] if cold else M['ivory'], seg=64, arc=arc, a0=a0)
    parts = [body]
    for z, r in ((.14, .37), (.42, .41), (.92, .71)):
        if arc == TAU or cold:
            parts.append(torus(f'{prefix}_Band_{z}', coll, r, .022, M['gold_tarnished'] if cold else M['gold'], a0=a0, arc=arc, rseg=8, loc=(0, 0, z)))
    # four ribs (machined struts) up the bowl
    for k in range(4):
        a = TAU * k / 4 + math.pi / 4
        if arc < TAU and not (a0 <= a <= a0 + arc): continue
        parts.append(block(f'{prefix}_Rib_{k}', coll, (.06, .05, .5), M['iron'], (math.cos(a) * .53, math.sin(a) * .53, .66), (0, -.38, a), bevel=.01))
    if molten:
        surface = lathe(prefix + '_Melt', coll, [(0, .84), (.562, .84)], M[molten], seg=48, cap=False)
        parts.append(surface)
    for p in parts: p.parent = root
    root.location = loc; root.scale = (scale,) * 3; root.rotation_euler = tilt
    return root


def conduit(prefix, coll, M, pts, hot=True, collars=True):
    tube(prefix + '_Pipe', coll, pts, .07, M['iron'])
    if hot:   # molten channel visible on the top of the pipe
        tube(prefix + '_Channel', coll, [p + Vector((0, -.01, .055)) for p in pts], .026, M['magma'])
    if collars:
        for i, p in enumerate(pts[1:-1]):
            torus(f'{prefix}_Collar_{i}', coll, .085, .018, M['gold'], loc=p, rseg=6, seg=24,
                  rot=Vector((0, 0, 1)).rotation_difference((pts[i + 2] - pts[i]).normalized()).to_euler())


def core(prefix, coll, M, tier):
    rng = random.Random(40 + tier)
    crucible(prefix + '_Crucible', coll, M, (0, .1, 0), .82 + .06 * (tier - 1), 'magma' if tier < 3 else 'magma_gold')
    s = .82 + .06 * (tier - 1)
    cluster(prefix + '_Core', coll, (0, .1, .86 * s), M['amber'] if tier == 1 else M['amber_hot'], rng, 5 + tier * 2, .7 + .22 * tier, .32)


def build_state(asset, name, state, fill):
    c = bpy.data.collections.new(name); asset.children.link(c); c['sb_state'] = state
    fill(c); return c


def emberfall(asset):
    M = emberfall_materials()

    def restored(c, tier):
        plinth('P', c, M)
        top = pillar('PL', c, M, -PILLAR_X, crown=tier == 3); pillar('PR', c, M, PILLAR_X, crown=tier == 3)
        arch('Arch', c, M)
        core('Core', c, M, tier)
        # conduits from the pillar feet into the crucible lip
        for sx in (-1, 1):
            conduit(f'Feed{sx}', c, M, [Vector((sx * PILLAR_X, ARCH_Y - .25, .3)), Vector((sx * .95, .72, .55)), Vector((sx * .5, .32, .8))])
        banner('BannerL', c, M, -1.62, -.95, seed=1); banner('BannerR', c, M, 1.62, -.95, seed=2)
        if tier >= 2:
            for sx in (-1, 1):
                crucible(f'Vessel{sx}', c, M, (sx * 1.3, -.35, 0), .5, 'magma_gold')
                cluster(f'VesselCore{sx}', c, (sx * 1.3, -.35, .44), M['amber_hot'], random.Random(70 + sx), 3, .32, .4)
                conduit(f'Collect{sx}', c, M, [Vector((sx * 1.3, -.35, .5)), Vector((sx * .95, -.12, .66)), Vector((sx * .5, -.02, .78))])
            for k, (a0, arc) in enumerate(((math.radians(200), math.radians(140)), (math.radians(20), math.radians(140)))):
                torus(f'Orbit_{k}', c, 1.0, .03, M['gold'], a0=a0, arc=arc, loc=(0, .1, 1.2 + .08 * (tier == 3)), rot=(math.radians(14), 0, 0), rseg=8, flat=1.0)
        if tier >= 3:
            for k, (rx, ry) in enumerate(((math.radians(64), 0), (math.radians(64), math.radians(90)))):
                torus(f'Armillary_{k}', c, .82, .024, M['gold'], loc=(0, .1, 1.3), rot=(rx, 0, ry), rseg=8)
            star('ArmillaryStar', c, .14, .04, M['gold'], 4, .05, (0, .1, 2.0), (math.pi / 2, 0, 0))
            tray = block('OreTray', c, (.62, .34, .14), M['iron'], (.95, -1.38, .1), (0, 0, .2), bevel=.02)
            block('OreTrayRim', c, (.66, .38, .03), M['gold'], (.95, -1.38, .17), (0, 0, .2), bevel=.01)
            cluster('OreTrayGold', c, (.95, -1.38, .16), M['amber_hot'], random.Random(91), 6, .28, .6, .6)
            banner('BannerBL', c, M, -1.75, .55, h=1.75, seed=3); banner('BannerBR', c, M, 1.75, .55, h=1.75, seed=4)

    def ruin(c):
        rng = random.Random(7)
        plinth('P', c, M, dict(missing={3, 4, 11}, sink={2: .06, 5: .08, 12: .05}, tilt={5: (.12, -.08, 0), 12: (-.1, .06, 0)}), rng)
        pillar('PL', c, M, -PILLAR_X, blocks=3, cold=True)
        pillar('PR', c, M, PILLAR_X, blocks=2, cold=True)
        arch('Arch', c, M, keep={0, 1}, cold=True, keystone=False)
        # fallen voussoirs and the keystone emblem, half buried in rubble
        for i, (x, y, rz) in enumerate(((.62, .85, .4), (.95, .45, 1.2), (-.35, 1.05, 2.1), (1.55, .95, .7))):
            block(f'Fallen_{i}', c, (.2, .36, .3), M['basalt_cold'], (x, y, .1), (rng.uniform(-.5, .5), 1.2, rz), rough=.015, seed=i * 9, sub=1)
        star('FallenStar', c, .22, .06, M['gold_tarnished'], 4, .04, (.25, .78, .05), (-.35, .2, .8))
        # the core vessel toppled and cracked open, its crystals dead
        crucible('Core_Crucible', c, M, (-.05, .05, .02), .85, 'crust', cold=True, arc=math.radians(285), a0=math.radians(-55), tilt=(math.radians(-16), math.radians(9), 0))
        for i, (base, ax, L) in enumerate((((-.05, .12, .68), (.15, .1, 1), .5), ((.1, .0, .6), (.6, -.2, .5), .3), ((-.2, .18, .6), (-.5, .3, .6), .26))):
            crystal(f'DeadCrystal_{i}', c, Vector(base), ax, L, .1 if i == 0 else .07, M['amber_dead'], rng=rng)
        crystal('Shard_Ground', c, Vector((-.75, -.65, .04)), (1, .3, .15), .42, .08, M['amber_dead'], rng=rng)
        # severed conduits
        tube('Pipe_Broken_0', c, [Vector((-PILLAR_X, ARCH_Y - .25, .3)), Vector((-.95, .75, .5)), Vector((-.82, .55, .42))], .07, M['iron'])
        tube('Pipe_Broken_1', c, [Vector((.35, -.7, .07)), Vector((.95, -.45, .07)), Vector((1.25, -.05, .1))], .07, M['iron'])
        torus('Pipe_Collar_Loose', c, .085, .018, M['gold_tarnished'], loc=(.6, -.62, .05), rot=(1.3, .2, .4), rseg=6, seg=24)
        # one torn banner still standing, the other fallen
        banner('BannerL', c, M | {'cloth': M['cloth_faded'], 'gold': M['gold_tarnished']}, -1.62, -.95, torn=1.0, tilt=(.05, .14), seed=5)
        fallen = banner('BannerR', c, M | {'cloth': M['cloth_faded'], 'gold': M['gold_tarnished']}, 1.55, -.6, h=1.4, torn=1.0, seed=6)
        fallen.rotation_euler = (0, math.radians(84), math.radians(-20)); fallen.location.z = .05
        scatter_rubble('Rubble', c, M['rubble'], rng, 34, .3, 2.25, (.05, .17), avoid=((-PILLAR_X, ARCH_Y, .35), (PILLAR_X, ARCH_Y, .35)))

    def cleared(c):
        rng = random.Random(11)
        scatter_rubble('Rubble', c, M['rubble'], rng, 26, .2, 2.0, (.04, .12))
        star('LostStar', c, .16, .045, M['gold_tarnished'], 4, .03, (.4, .2, .03), (-.2, .1, .5))

    build_state(asset, asset.name + '_ruin', 'ruin', ruin)
    for t in (1, 2, 3):
        build_state(asset, asset.name + f'_t{t}', f't{t}', lambda c, t=t: restored(c, t))
    build_state(asset, asset.name + '_cleared', 'cleared', cleared)


# ============================================================================ shared pieces for chapters 2-5
def mat_moss_stone(name, a, b, moss=(.05, .11, .02), cover=.5, glow=None, strength=0.0):
    """Weathered stone with a second material (moss, coral crust, snow) settling on up-facing surfaces."""
    nb = NB(name)
    base = nb.ramp(nb.noise(2.4, 10, .6).outputs['Fac'], [(.3, a), (.75, b)])
    g = nb.n('ShaderNodeNewGeometry'); sep = nb.n('ShaderNodeSeparateXYZ'); nb.link(g.outputs['Normal'], sep.inputs[0])
    up = nb.mrange(sep.outputs['Z'], .35, .8)
    m = nb.math('MULTIPLY', up, nb.mrange(nb.noise(5, 6, .7).outputs['Fac'], .55 - cover * .3, .62 - cover * .3))
    col = nb.mixc(m, base, moss)
    col = nb.mixc(nb.math('MULTIPLY', nb.cavity(.44, .52), .2), col, tuple(x * .5 for x in a), 'MULTIPLY')
    es = nb.math('MULTIPLY', nb.mrange(nb.noise(9, 3).outputs['Fac'], .66, .7), strength) if glow else 0.0
    return nb.bsdf(col, .85, 0.0, nb.bump(nb.noise(11, 8, .6).outputs['Fac'], .4), glow, es)


def mat_water(name, deep=(.004, .03, .04), glow=(.1, .85, 1.0), strength=.6):
    nb = NB(name)
    n = nb.mrange(nb.noise(6, 4).outputs['Fac'], .4, .65)
    return nb.bsdf(deep, .05, 0.0, nb.bump(nb.noise(18, 3).outputs['Fac'], .15), glow, nb.math('MULTIPLY', n, strength), coat=1.0)


def mat_orb(name, rim=(.62, .22, 1.0), strength=6.0):
    """Eclipse orb: black core with a glowing violet limb (facing ratio)."""
    nb = NB(name)
    lw = nb.n('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .35
    edge = nb.mrange(lw.outputs['Facing'], .45, 1.0)
    return nb.bsdf((.004, .002, .008), .08, 0.0, None, rim, nb.math('MULTIPLY', edge, strength), coat=1.0)


def sphere(name, coll, r, mat, loc=(0, 0, 0), seg=24, ring=12, squash=1.0):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    for v in bm.verts: v.co.z *= squash
    return place(obj(name, coll, bm, mat, True), loc)


def arc_pts(a, b, h, n=9):
    """Points of a vertical arch from a to b rising h above the chord."""
    A, B = Vector(a), Vector(b); return [A.lerp(B, i / (n - 1)) + Vector((0, 0, h * math.sin(math.pi * i / (n - 1)))) for i in range(n)]


def round_plinth(prefix, coll, M, broken=None, sides=18, inlay=True):
    """The shared foundation ring (R 2.0 m): every family stands on the same footprint. sides=8 gives an octagon."""
    gap = .012
    for i in range(sides):
        if broken and i in broken.get('missing', ()): continue
        a0 = TAU * i / sides + gap; arc = TAU / sides - gap * 2
        o = lathe(f'{prefix}_Curb_{i}', coll, [(PLINTH_IN, 0), (PLINTH_R, 0), (PLINTH_R, PLINTH_H * .82), (PLINTH_R - .05, PLINTH_H), (PLINTH_IN + .03, PLINTH_H), (PLINTH_IN, PLINTH_H * .85), (PLINTH_IN, 0)],
                  M['basalt_cold' if broken else 'basalt'], seg=72 if sides > 10 else sides, arc=arc, a0=a0, smooth=False)
        if broken:
            o.location.z = -broken.get('sink', {}).get(i, 0)
            if i in broken.get('tilt', {}): o.rotation_euler = broken['tilt'][i]
        elif inlay:
            torus(f'{prefix}_Inlay_{i}', coll, PLINTH_R - .1, .012, M['gold'], a0=a0 + .01, arc=arc - .02, seg=72, loc=(0, 0, PLINTH_H + .002), rseg=6, flat=.5)


def broken_plinth(c, M, sides=18, seed=7):
    big = sides > 10
    round_plinth('P', c, M, dict(missing={2, 9, 13} if big else {3}, sink={4: .06, 11: .05} if big else {5: .06},
                                 tilt={4: (.1, -.06, 0)} if big else {5: (.1, -.06, 0)}), sides)
    return random.Random(seed)


def faded(M):
    return M | {'cloth': M['cloth_faded'], 'gold': M['gold_tarnished']}


def build_family(asset, parts):
    ruin, restored, cleared = parts
    build_state(asset, asset.name + '_ruin', 'ruin', ruin)
    for t in (1, 2, 3):
        build_state(asset, asset.name + f'_t{t}', f't{t}', lambda c, t=t: restored(c, t))
    build_state(asset, asset.name + '_cleared', 'cleared', cleared)


# ============================================================================ chapter 2: Abyssal Extraction Chamber
def tidelands(asset):
    """Tidal basin under verdigris rib arches crusted with mineral coral; a cyan crystal core rises from the water."""
    M = dict(
        basalt=mat_stone('C02_Ref_TideStone', (.05, .065, .066), (.28, .29, .27), (.1, .9, 1.0), 1.6, scale=2.0),
        basalt_cold=mat_stone('C02_Ref_TideStone_Cold', (.045, .058, .06), (.24, .25, .235), (.1, .9, 1.0), .15, scale=2.0),
        rubble=mat_stone('C02_Ref_TideRubble', (.05, .06, .06), (.22, .23, .21), None, 0, scale=3.0),
        coral=mat_moss_stone('C02_Ref_Coral', (.32, .14, .1), (.62, .36, .26), (.85, .6, .45), .4),
        coral_glow=mat_moss_stone('C02_Ref_CoralGlow', (.05, .2, .2), (.15, .42, .4), (.3, .8, .7), .5, (.1, .9, 1.0), 1.4),
        bronze=mat_metal('C02_Ref_Verdigris', (.32, .27, .16), .45, 1.0, .5, ((.12, .36, .3), .75)),
        bronze_cold=mat_metal('C02_Ref_Verdigris_Cold', (.2, .18, .12), .7, .9, .8, ((.1, .26, .22), .95)),
        gold=mat_metal('C02_Ref_Gold', (.95, .66, .28), .28),
        gold_tarnished=mat_metal('C02_Ref_Gold_Tarnished', (.5, .34, .15), .55, .9, .5, ((.06, .08, .07), .7)),
        iron=mat_metal('C02_Ref_Iron', (.06, .07, .075), .42, .85),
        water=mat_water('C02_Ref_Water'),
        silt=mat_stone('C02_Ref_Silt', (.03, .035, .032), (.1, .1, .09), None, 0, scale=5.0, rough=.95),
        cyan=mat_crystal('C02_Ref_Cyan', (.03, .32, .4), (.1, .85, 1.0), 1.1),
        cyan_hot=mat_crystal('C02_Ref_Cyan_Hot', (.05, .4, .5), (.2, .95, 1.0), 2.0),
        cyan_dead=mat_crystal('C02_Ref_Cyan_Dead', (.04, .07, .08), (.1, .6, .7), .05),
        glass=mat_crystal('C02_Ref_PortGlass', (.04, .3, .35), (.1, .85, 1.0), 1.6),
        cloth=mat_cloth('C02_Ref_Banner', (.01, .07, .09)),
        cloth_faded=mat_cloth('C02_Ref_Banner_Faded', (.03, .05, .055)),
    )
    BASIN = [(0, .02), (.95, .02), (1.0, .06), (1.18, .08), (1.22, .3), (1.12, .34), (1.04, .3), (.98, .1), (0, .1)]

    def basin(c, cold=False):
        lathe('Basin', c, BASIN, M['basalt_cold' if cold else 'basalt'], seg=64, arc=math.radians(300) if cold else TAU, a0=math.radians(-60))
        torus('BasinBand', c, 1.17, .02, M['bronze_cold' if cold else 'gold'], loc=(0, 0, .31), rseg=8,
              a0=math.radians(-60), arc=math.radians(300) if cold else TAU)
        lathe('BasinSilt' if cold else 'BasinWater', c, [(0, .14 if cold else .2), (1.0 if cold else 1.03, .14 if cold else .2)], M['silt' if cold else 'water'], seg=64, cap=False)

    def ribs(c, count, cold=False, keep=None, h=1.35):
        for k in range(count):
            if keep is not None and k not in keep: continue
            a = math.pi * k / count + math.pi / 2 / count
            p0 = Vector((math.cos(a) * 1.32, math.sin(a) * 1.32, .3)); p1 = Vector((-p0.x, -p0.y, .3))
            pts = arc_pts(p0, p1, h - .3, 11)
            tube(f'Rib_{k}', c, pts, .065, M['bronze_cold' if cold else 'bronze'])
            for j, q in enumerate((pts[1], pts[-2])):   # coral crust at the rib feet
                for m in range(4):
                    r = random.Random(k * 10 + j * 3 + m)
                    sphere(f'RibCoral_{k}_{j}_{m}', c, r.uniform(.06, .11), M['coral'], q + Vector((r.uniform(-.1, .1), r.uniform(-.1, .1), r.uniform(-.12, .05))), 10, 6, .8)

    def pumps(c, cold=False, toppled=False):
        for sx in (-1, 1):
            body = lathe(f'Pump{sx}', c, [(0, 0), (.26, 0), (.28, .1), (.24, .14), (.24, .62), (.28, .66), (.2, .76), (.08, .8), (0, .8)], M['bronze_cold' if cold else 'bronze'], seg=32)
            body.location = (sx * 1.38, .78, 0)
            if toppled and sx == 1: body.rotation_euler = (math.radians(70), 0, math.radians(30)); body.location.z = .2
            if not cold:
                torus(f'PumpPort{sx}', c, .245, .03, M['glass'], loc=(sx * 1.38, .78, .42), rseg=8)
                tube(f'PumpPipe{sx}', c, [Vector((sx * 1.2, .7, .55)), Vector((sx * .95, .55, .55)), Vector((sx * .8, .4, .38))], .05, M['iron'])

    def restored(c, tier):
        round_plinth('P', c, M); basin(c); ribs(c, 3 if tier < 3 else 4); pumps(c)
        rng = random.Random(60 + tier)
        torus('CoreCollar', c, .3, .04, M['gold'], loc=(0, 0, .22), rseg=8)
        cluster('Core', c, (0, 0, .18), M['cyan'] if tier == 1 else M['cyan_hot'], rng, 5 + 2 * tier, .62 + .18 * tier, .3)
        for k in range(6):
            r = random.Random(k); a = TAU * k / 6 + .3
            sphere(f'GlowCoral_{k}', c, r.uniform(.07, .12), M['coral_glow'], (math.cos(a) * 1.5, math.sin(a) * 1.4, .22), 10, 6, .7)
        banner('BannerL', c, M, -1.62, -.95, seed=1); banner('BannerR', c, M, 1.62, -.95, seed=2)
        if tier >= 2:
            for sx in (-1, 1):
                x, y = sx * 1.28, -.42
                lathe(f'Tank{sx}', c, [(0, 0), (.22, 0), (.24, .08), (.2, .1), (.2, .78), (.15, .88), (0, .9)], M['bronze'], seg=28).location = (x, y, 0)
                for z in (.3, .55): torus(f'TankPort{sx}_{z}', c, .205, .022, M['glass'], loc=(x, y, z), rseg=6)
                tube(f'TankPipe{sx}', c, [Vector((x, y + .1, .7)), Vector((x * .8, y + .25, .75)), Vector((x * .6, y + .4, .4))], .045, M['iron'])
                sphere(f'TankCap{sx}', c, .07, M['gold'], (x, y, .93), 12, 8)
        if tier >= 3:
            # nautilus beacon: a tapering shell spire at the back, spiral-wrapped, crowned with a cyan lens
            lathe('Spire', c, [(0, 0), (.32, 0), (.3, .2), (.2, 1.0), (.12, 1.6), (.06, 1.95), (0, 2.0)], M['basalt'], seg=32).location = (0, 1.25, 0)
            tube('SpireSpiral', c, [Vector((math.cos(u * 1.3) * (.33 - u * .045), 1.25 + math.sin(u * 1.3) * (.33 - u * .045), u * .3)) for u in range(7)], .03, M['gold'])
            cluster('SpireLens', c, (0, 1.25, 1.95), M['cyan_hot'], random.Random(9), 4, .32, .25)
            banner('BannerBL', c, M, -1.75, .55, h=1.75, seed=3); banner('BannerBR', c, M, 1.75, .55, h=1.75, seed=4)

    def ruin(c):
        rng = broken_plinth(c, M)
        basin(c, cold=True); ribs(c, 3, cold=True, keep={0}); pumps(c, cold=True, toppled=True)
        tube('RibFallen', c, [Vector((-.4, -1.2, .07)), Vector((.4, -.8, .1)), Vector((1.3, -.2, .07))], .065, M['bronze_cold'])
        for i, (base, ax, L) in enumerate((((0, 0, .12), (.2, .1, 1), .48), ((.15, .05, .12), (.7, -.2, .4), .3), ((-.2, .1, .12), (-.5, .3, .5), .26))):
            crystal(f'DeadCrystal_{i}', c, Vector(base), ax, L, .09 if i == 0 else .06, M['cyan_dead'], rng=rng)
        for k in range(14):
            r = random.Random(100 + k); a = r.uniform(0, TAU); d = r.uniform(.6, 1.8)
            sphere(f'Barnacle_{k}', c, r.uniform(.05, .13), M['coral'], (math.cos(a) * d, math.sin(a) * d * .9, .05), 10, 6, .7)
        banner('BannerL', c, faded(M), -1.62, -.95, torn=1.0, tilt=(.05, .14), seed=5)
        scatter_rubble('Rubble', c, M['rubble'], rng, 28, .3, 2.2, (.05, .15))

    def cleared(c):
        scatter_rubble('Rubble', c, M['rubble'], random.Random(11), 24, .2, 2.0, (.04, .12))
        for k in range(6):
            r = random.Random(200 + k); a = r.uniform(0, TAU); d = r.uniform(.3, 1.6)
            sphere(f'CoralBit_{k}', c, r.uniform(.04, .08), M['coral'], (math.cos(a) * d, math.sin(a) * d, .03), 8, 5, .6)

    build_family(asset, (ruin, restored, cleared))


# ============================================================================ chapter 3: Aether Harvesting Shrine
def verdant(asset):
    """Ring of root-bound standing stones around a stone lotus holding a floating aether seed."""
    M = dict(
        basalt=mat_moss_stone('C03_Ref_MossStone', (.05, .05, .038), (.24, .22, .16), (.05, .12, .02), .18),
        basalt_cold=mat_moss_stone('C03_Ref_MossStone_Over', (.045, .045, .034), (.2, .19, .14), (.04, .1, .015), .5),
        rubble=mat_moss_stone('C03_Ref_MossRubble', (.045, .045, .034), (.18, .17, .12), (.04, .1, .015), .45),
        bark=mat_stone('C03_Ref_Root', (.025, .016, .01), (.09, .06, .035), None, 0, scale=6.0, rough=.9),
        leaf=NB('C03_Ref_Leaf').bsdf((.06, .2, .03), .6, 0.0, None, (.35, .9, .2), .35, sheen=.5),
        aether=mat_crystal('C03_Ref_Aether', (.12, .45, .06), (.35, .95, .15), .55),
        aether_hot=mat_crystal('C03_Ref_Aether_Hot', (.15, .52, .07), (.4, 1.0, .18), 1.0),
        aether_dead=mat_crystal('C03_Ref_Aether_Dead', (.06, .07, .04), (.4, .8, .3), .04),
        canopy=mat_moss_stone('C03_Ref_Canopy', (.012, .035, .01), (.045, .1, .025), (.09, .16, .03), .35, (.35, .95, .15), .35),
        bloom=NB('C03_Ref_Bloom').bsdf((.45, .22, .8), .4, 0.0, None, (.55, .2, 1.0), .9),
        gold=mat_metal('C03_Ref_Gold', (.95, .66, .28), .3),
        gold_tarnished=mat_metal('C03_Ref_Gold_Tarnished', (.42, .32, .14), .6, .9, .6, ((.05, .1, .03), .8)),
        iron=mat_metal('C03_Ref_Bronze', (.3, .2, .1), .45, 1.0, .5),
        cloth=mat_cloth('C03_Ref_Banner', (.04, .09, .02)),
        cloth_faded=mat_cloth('C03_Ref_Banner_Faded', (.04, .05, .03)),
    )
    STONES = [(TAU * k / 6 + math.pi / 6, 1.0 + .25 * (k % 2)) for k in range(6)]

    def menhirs(c, cold=False, fallen=()):
        for k, (a, h) in enumerate(STONES):
            x, y = math.cos(a) * 1.45, math.sin(a) * 1.3
            if k in fallen:
                block(f'Menhir_{k}', c, (.3, .24, h), M['basalt_cold'], (x * 1.1, y * 1.1, .14), (math.radians(84), 0, a + .4), rough=.05, seed=k * 3, sub=2); continue
            block(f'Menhir_{k}', c, (.32, .26, h), M['basalt_cold' if cold else 'basalt'], (x, y, h / 2 + .1), (0, math.radians(4) * (k % 3 - 1), a + math.pi / 2), rough=.05, seed=k * 3, sub=2)
            if not cold: star(f'MenhirRune_{k}', c, .08, .022, M['gold'], 4, .012, (x * .9, y * .9, h * .62 + .1), (math.pi / 2, 0, a + math.pi / 2))

    def roots(c, n, rng, thick=.05):
        for k in range(n):
            a = rng.uniform(0, TAU); r0 = rng.uniform(1.0, 1.75)
            pts = [Vector((math.cos(a + t * .6) * (r0 - t * .7), math.sin(a + t * .6) * (r0 - t * .7) * .9, .1 + .08 * math.sin(t * 6) + (.25 * t if k % 3 == 0 else 0))) for t in [i / 6 for i in range(7)]]
            tube(f'Root_{k}', c, pts, thick * rng.uniform(.6, 1.2), M['bark'])

    def lotus(c, cold=False):
        lathe('LotusStem', c, [(0, 0), (.36, 0), (.3, .12), (.18, .2), (.16, .45), (0, .45)], M['basalt_cold' if cold else 'basalt'], seg=24)
        for k in range(8):
            if cold and k in (1, 2, 5): continue
            a = TAU * k / 8
            block(f'Petal_{k}', c, (.36, .16, .05), M['basalt_cold' if cold else 'basalt'], (math.cos(a) * .3, math.sin(a) * .3, .54), (0, -math.radians(35), a), bevel=.02)
        torus('LotusRing', c, .22, .02, M['gold_tarnished' if cold else 'gold'], loc=(0, 0, .47), rseg=6)

    def plants(c, n, rng):
        for k in range(n):
            a = rng.uniform(0, TAU); d = rng.uniform(.95, 1.8); x, y = math.cos(a) * d, math.sin(a) * d * .9
            h = rng.uniform(.18, .38)
            tube(f'Stalk_{k}', c, [Vector((x, y, 0)), Vector((x + .03, y, h * .6)), Vector((x + .05, y - .02, h))], .012, M['leaf'])
            sphere(f'Bulb_{k}', c, rng.uniform(.04, .06), M['bloom'], (x + .05, y - .02, h + .03), 10, 6)

    def restored(c, tier):
        rng = random.Random(30 + tier)
        round_plinth('P', c, M); menhirs(c); lotus(c); roots(c, 6, random.Random(5)); plants(c, 6 + 3 * tier, rng)
        seed_z = .95 + .08 * tier; mat = M['aether'] if tier == 1 else M['aether_hot']
        crystal('Seed_Up', c, Vector((0, 0, seed_z)), (0, 0, 1), .38 + .08 * tier, .11, mat, 6, rng)
        crystal('Seed_Down', c, Vector((0, 0, seed_z)), (0, 0, -1), .26 + .05 * tier, .11, mat, 6, rng)
        for k in range(3 + tier):
            a = TAU * k / (3 + tier)
            block(f'OrbitLeaf_{k}', c, (.14, .05, .01), M['leaf'], (math.cos(a) * .42, math.sin(a) * .42, seed_z + .05 * math.sin(a * 2)), (0, .3, a), bevel=.004)
        banner('BannerL', c, M, -1.62, -1.05, seed=1); banner('BannerR', c, M, 1.62, -1.05, seed=2)
        if tier >= 2:
            for sx in (-1, 1):
                x = sx * 1.15; A, B = Vector((x, .95, 0)), Vector((x * .35, .45, .9))
                tube(f'LanternArc{sx}', c, arc_pts(A, B, .45, 9), .035, M['bark'])
                for j, t in enumerate((.45, .7)):
                    p = A.lerp(B, t) + Vector((0, 0, .45 * math.sin(math.pi * t)))
                    sphere(f'Lantern{sx}_{j}', c, .07, M['aether_hot'], p - Vector((0, 0, .12)), 12, 8, 1.3)
                    tube(f'LanternCord{sx}_{j}', c, [p, p - Vector((0, 0, .06))], .006, M['gold'])
        if tier >= 3:
            # the Shrine tree: twisted root trunk behind the lotus, canopy of glowing aether leaves
            for k in range(3):
                pts = [Vector((math.cos(k * 2.1 + z * 2.4) * .14 * (1 - z * .3), 1.05 + math.sin(k * 2.1 + z * 2.4) * .14, z * 1.9)) for z in [i / 7 for i in range(8)]]
                tube(f'Trunk_{k}', c, pts, .07, M['bark'])
            for k in range(5):   # spreading boughs
                a = TAU * k / 5 + .4
                tube(f'Bough_{k}', c, [Vector((0, 1.05, 1.55)), Vector((math.cos(a) * .35, 1.05 + math.sin(a) * .25, 1.8)), Vector((math.cos(a) * .62, 1.05 + math.sin(a) * .42, 1.78))], .035, M['bark'])
            for k in range(30):  # leaf masses: many small, uneven clumps so the crown reads as foliage, not a blob
                r = random.Random(300 + k); a = r.uniform(0, TAU); d = r.uniform(.05, .72) ** .8
                o = sphere(f'Foliage_{k}', c, r.uniform(.09, .16), M['canopy'], (math.cos(a) * d, 1.05 + math.sin(a) * d * .7, 1.8 + r.uniform(-.1, .18) - d * .15), 8, 6, .65)
                o.rotation_euler = (r.uniform(-.6, .6), r.uniform(-.6, .6), r.uniform(0, TAU)); o.scale = (1.0, r.uniform(.7, 1.0), 1.0)
                o.modifiers.new('Rough', 'DISPLACE').strength = .04
            for k in range(9):   # aether fruit glowing among the leaves
                r = random.Random(500 + k); a = r.uniform(0, TAU); d = r.uniform(.2, .7)
                sphere(f'AetherFruit_{k}', c, .05, M['aether_hot'], (math.cos(a) * d, 1.05 + math.sin(a) * d * .7 - .1, 1.72 + r.uniform(-.05, .12)), 10, 6)
            banner('BannerBL', c, M, -1.78, .4, h=1.7, seed=3); banner('BannerBR', c, M, 1.78, .4, h=1.7, seed=4)

    def ruin(c):
        rng = broken_plinth(c, M)
        menhirs(c, cold=True, fallen={1, 4}); lotus(c, cold=True); roots(c, 12, random.Random(6), .07)
        crystal('SeedFallen', c, Vector((.35, -.25, .06)), (1, .4, .15), .45, .1, M['aether_dead'], 6, rng)
        for k in range(16):
            r = random.Random(400 + k); a = r.uniform(0, TAU); d = r.uniform(.5, 1.9)
            block(f'Overgrowth_{k}', c, (.2, .08, .012), M['leaf'], (math.cos(a) * d, math.sin(a) * d * .9, .03), (r.uniform(-.3, .3), r.uniform(-.3, .3), a), bevel=.003)
        banner('BannerL', c, faded(M), -1.62, -1.05, torn=1.0, tilt=(.05, .14), seed=5)
        scatter_rubble('Rubble', c, M['rubble'], rng, 22, .3, 2.2, (.05, .15))

    def cleared(c):
        scatter_rubble('Rubble', c, M['rubble'], random.Random(11), 22, .2, 2.0, (.04, .12)); roots(c, 4, random.Random(8), .04)

    build_family(asset, (ruin, restored, cleared))


# ============================================================================ chapter 4: Glacial Mineral Extractor
def frostvoid(asset):
    """Octagonal glacial platform with a steel drill derrick over a borehole; blue crystal core below."""
    M = dict(
        basalt=mat_moss_stone('C04_Ref_GlacialRock', (.06, .07, .09), (.27, .3, .36), (.75, .8, .88), .45),
        basalt_cold=mat_moss_stone('C04_Ref_GlacialRock_Snow', (.06, .07, .09), (.25, .28, .34), (.8, .85, .92), .85),
        rubble=mat_moss_stone('C04_Ref_GlacialRubble', (.06, .07, .09), (.24, .27, .32), (.78, .82, .9), .7),
        ice=NB('C04_Ref_Ice').bsdf((.55, .75, .95), .06, 0.0, None, (.3, .6, 1.0), .25, coat=1.0, transmission=.6, ior=1.31),
        steel=mat_metal('C04_Ref_Steel', (.32, .34, .38), .35, 1.0, .35),
        steel_cold=mat_metal('C04_Ref_Steel_Frosted', (.3, .32, .36), .6, .8, .6, ((.7, .75, .82), .6)),
        gold=mat_metal('C04_Ref_Gold', (.95, .66, .28), .28),
        gold_tarnished=mat_metal('C04_Ref_Gold_Tarnished', (.5, .36, .18), .55, .9, .5, ((.6, .65, .72), .5)),
        iron=mat_metal('C04_Ref_Iron', (.07, .075, .085), .42, .85),
        blue=mat_crystal('C04_Ref_Blue', (.05, .2, .55), (.2, .55, 1.0), 1.1),
        blue_hot=mat_crystal('C04_Ref_Blue_Hot', (.08, .26, .62), (.3, .65, 1.0), 2.0),
        blue_dead=mat_crystal('C04_Ref_Blue_Dead', (.06, .07, .1), (.2, .5, 1.0), .04),
        cloth=mat_cloth('C04_Ref_Banner', (.02, .04, .12)),
        cloth_faded=mat_cloth('C04_Ref_Banner_Faded', (.05, .06, .09)),
    )
    APEX = Vector((0, .05, 1.95))

    def borehole(c, cold=False):
        lathe('Collar', c, [(.32, 0), (.6, 0), (.62, .16), (.54, .22), (.4, .22), (.34, .12), (.32, 0)], M['basalt_cold' if cold else 'steel'], seg=8, smooth=False)
        if cold: lathe('IceCap', c, [(0, .2), (.42, .17), (.44, .12)], M['ice'], seg=24)

    def derrick(c, tier):
        legs = [math.radians(90 + 120 * k) for k in range(3)] + ([math.radians(-90)] if tier >= 3 else [])
        feet = [Vector((math.cos(a) * 1.22, math.sin(a) * 1.22, .18)) for a in legs]
        for k, foot in enumerate(feet):
            tube(f'Leg_{k}', c, [foot, foot.lerp(APEX, .5), APEX], .06, M['steel'])
            block(f'Foot_{k}', c, (.26, .26, .2), M['basalt'], (foot.x, foot.y, .1), (0, 0, legs[k]), bevel=.02)
            torus(f'LegCollar_{k}', c, .075, .018, M['gold'], loc=foot.lerp(APEX, .55), rseg=6, seg=16, rot=Vector((0, 0, 1)).rotation_difference((APEX - foot).normalized()).to_euler())
            nxt = feet[(k + 1) % len(feet)]
            for t in (.3, .62): tube(f'Brace_{k}_{t}', c, [foot.lerp(APEX, t), nxt.lerp(APEX, t)], .022, M['iron'])
        lathe('Head', c, [(0, -.12), (.2, -.12), (.22, 0), (.16, .12), (0, .14)], M['gold'], seg=16).location = APEX
        tube('Shaft', c, [APEX, Vector((0, .05, .3))], .045, M['iron'])
        lathe('DrillBit', c, [(0, 0), (.1, .14), (.12, .3), (0, .32)], M['steel'], seg=12).location = (0, .05, .12)

    def restored(c, tier):
        rng = random.Random(80 + tier)
        round_plinth('P', c, M, sides=8); borehole(c); derrick(c, tier)
        cluster('Core', c, (0, 0, .1), M['blue'] if tier == 1 else M['blue_hot'], rng, 4 + 2 * tier, .5 + .16 * tier, .45)
        for k in range(5):   # ice outcrops at the platform edge
            a = TAU * k / 5 + .5; cluster(f'Ice_{k}', c, (math.cos(a) * 1.82, math.sin(a) * 1.65, .05), M['ice'], random.Random(k), 3, .32, .5)
        banner('BannerL', c, M, -1.5, -1.2, seed=1); banner('BannerR', c, M, 1.5, -1.2, seed=2)
        if tier >= 2:
            for sx in (-1, 1):
                x = sx * 1.32
                torus(f'Gear{sx}', c, .3, .04, M['gold'], loc=(x, -.1, .55), rot=(0, math.pi / 2, 0), rseg=8, seg=32)
                for s in range(6):
                    a = TAU * s / 6; tube(f'Spoke{sx}_{s}', c, [Vector((x, -.1, .55)), Vector((x, -.1 + math.cos(a) * .3, .55 + math.sin(a) * .3))], .018, M['steel'])
                block(f'GearMount{sx}', c, (.16, .3, .5), M['steel'], (x, -.1, .25), bevel=.02)
                lathe(f'FrostTank{sx}', c, [(0, 0), (.2, 0), (.22, .1), (.22, .55), (.16, .66), (0, .68)], M['steel_cold'], seg=24).location = (x * 1.02, .75, 0)
                torus(f'FrostTankBand{sx}', c, .225, .02, M['blue_hot'], loc=(x * 1.02, .75, .35), rseg=6)
        if tier >= 3:
            cluster('Crown', c, APEX + Vector((0, 0, .12)), M['blue_hot'], random.Random(3), 6, .38, .55, .7)
            for k in range(4):
                a = TAU * k / 4 + .8; lathe(f'Vent_{k}', c, [(0, .2), (.09, .2), (.1, .23), (0, .24)], M['blue_hot'], seg=12).location = (math.cos(a) * 1.05, math.sin(a) * .95, 0)
            banner('BannerBL', c, M, -1.75, .6, h=1.7, seed=3); banner('BannerBR', c, M, 1.75, .6, h=1.7, seed=4)

    def ruin(c):
        rng = broken_plinth(c, M, sides=8)
        borehole(c, cold=True)
        tube('LegStanding', c, [Vector((0, 1.22, .18)), Vector((.15, .95, .9)), Vector((.3, .7, 1.25))], .06, M['steel_cold'])
        for k, (p0, p1) in enumerate((((-1.3, -.3, .08), (.6, -1.1, .1)), ((1.25, -.5, .07), (.3, .6, .25)))):
            tube(f'LegFallen_{k}', c, [Vector(p0), Vector(p1)], .06, M['steel_cold'])
        lathe('HeadFallen', c, [(0, -.12), (.2, -.12), (.22, 0), (.16, .12), (0, .14)], M['gold_tarnished'], seg=16).location = (.75, -.75, .12)
        crystal('DeadCrystal', c, Vector((-.1, .2, .15)), (.3, .2, 1), .4, .09, M['blue_dead'], 6, rng)
        for k in range(6):
            a = TAU * k / 6 + .2; cluster(f'Ice_{k}', c, (math.cos(a) * 1.5, math.sin(a) * 1.35, .03), M['ice'], random.Random(k + 9), 3, .3, .6)
        banner('BannerL', c, faded(M), -1.5, -1.2, torn=1.0, tilt=(.05, .14), seed=5)
        scatter_rubble('Rubble', c, M['rubble'], rng, 26, .3, 2.2, (.05, .15))

    def cleared(c):
        scatter_rubble('Rubble', c, M['rubble'], random.Random(11), 22, .2, 2.0, (.04, .12))
        for k in range(3): cluster(f'IceBit_{k}', c, (math.cos(k * 2) * 1.1, math.sin(k * 2) * .9, .02), M['ice'], random.Random(k), 2, .16, .6)

    build_family(asset, (ruin, restored, cleared))


# ============================================================================ chapter 5: Celestial Energy Collector
def nexus(asset):
    """Gold parabolic collector on an obsidian column, focusing on a hovering eclipse orb; astral-stone obelisks."""
    M = dict(
        basalt=mat_stone('C05_Ref_AstralStone', (.03, .026, .045), (.15, .13, .19), (.55, .18, 1.0), 2.4, scale=2.4),
        basalt_cold=mat_stone('C05_Ref_AstralStone_Cold', (.028, .024, .04), (.13, .11, .16), (.55, .18, 1.0), .25, scale=2.4),
        rubble=mat_stone('C05_Ref_AstralRubble', (.03, .026, .04), (.12, .1, .15), None, 0, scale=3.0),
        obsidian=NB('C05_Ref_Obsidian').bsdf((.006, .005, .01), .12, 0.0, None, coat=1.0),
        gold=mat_metal('C05_Ref_Gold', (.97, .7, .3), .22),
        gold_tarnished=mat_metal('C05_Ref_Gold_Tarnished', (.48, .34, .16), .55, .9, .5, ((.08, .05, .1), .7)),
        iron=mat_metal('C05_Ref_DarkSteel', (.05, .045, .065), .38, .9),
        orb=mat_orb('C05_Ref_EclipseOrb'),
        orb_hot=mat_orb('C05_Ref_EclipseOrb_Hot', (.75, .3, 1.0), 9.0),
        violet=mat_crystal('C05_Ref_Violet', (.25, .06, .45), (.6, .22, 1.0), 1.3),
        violet_dead=mat_crystal('C05_Ref_Violet_Dead', (.05, .03, .07), (.5, .2, 1.0), .04),
        cloth=mat_cloth('C05_Ref_Banner', (.07, .02, .14)),
        cloth_faded=mat_cloth('C05_Ref_Banner_Faded', (.05, .03, .07)),
    )
    DISH = [(0, 0), (.25, .02), (.55, .1), (.82, .24), (.95, .34), (.92, .36), (.8, .28), (.53, .15), (.24, .07), (0, .05)]

    def obelisks(c, cold=False, broken=()):
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2; x, y = math.cos(a) * 1.5, math.sin(a) * 1.38
            h = .55 if k in broken else 1.05
            lathe(f'Obelisk_{k}', c, [(0, 0), (.18, 0), (.15, h * .9), (0, h)], M['basalt_cold' if cold else 'basalt'], seg=4, smooth=False).location = (x, y, 0)
            if k not in broken: lathe(f'ObeliskCap_{k}', c, [(0, 0), (.08, 0), (0, .16)], M['gold_tarnished' if cold else 'gold'], seg=4, smooth=False).location = (x, y, h * .9)

    def collector(c, tier):
        lathe('Column', c, [(0, 0), (.34, 0), (.3, .12), (.14, .2), (.12, .7), (.2, .78), (0, .8)], M['obsidian'], seg=24)
        torus('ColumnBand', c, .135, .025, M['gold'], loc=(0, 0, .5), rseg=6)
        lathe('Dish', c, DISH, M['gold'], seg=48).location = (0, 0, .78)
        for k in range(8):
            a = TAU * k / 8; tube(f'DishRib_{k}', c, [Vector((math.cos(a) * .25, math.sin(a) * .25, .86)), Vector((math.cos(a) * .92, math.sin(a) * .92, 1.13))], .015, M['iron'])
        oz = 1.55 + .05 * tier
        for k in range(3):   # three arms cradle the orb above the dish focus
            a = TAU * k / 3 + math.pi / 2
            tube(f'Arm_{k}', c, [Vector((math.cos(a) * .85, math.sin(a) * .85, 1.1)), Vector((math.cos(a) * .55, math.sin(a) * .55, oz + .1)), Vector((math.cos(a) * .26, math.sin(a) * .26, oz))], .03, M['gold'])
        sphere('Orb', c, .2 + .03 * tier, M['orb'] if tier < 3 else M['orb_hot'], (0, 0, oz), 32, 16)
        torus('Corona', c, .3 + .04 * tier, .012, M['violet'], loc=(0, 0, oz), rot=(math.radians(70), 0, 0), rseg=6)

    def restored(c, tier):
        round_plinth('P', c, M); torus('InnerInlay', c, 1.45, .012, M['gold'], loc=(0, 0, .01), rseg=6, flat=.5)
        obelisks(c); collector(c, tier)
        for k in range(4):   # violet conduits from the obelisks to the column
            a = math.pi / 4 + k * math.pi / 2
            tube(f'Conduit_{k}', c, [Vector((math.cos(a) * 1.35, math.sin(a) * 1.25, .05)), Vector((math.cos(a) * .7, math.sin(a) * .65, .05)), Vector((math.cos(a) * .3, math.sin(a) * .3, .08))], .03, M['violet'])
        banner('BannerL', c, M, -1.0, -1.45, seed=1); banner('BannerR', c, M, 1.0, -1.45, seed=2)
        if tier >= 2:
            for sx in (-1, 1):
                x, y = sx * 1.3, -.3
                lathe(f'Pylon{sx}', c, [(0, 0), (.14, 0), (.08, .6), (0, .62)], M['obsidian'], seg=12).location = (x, y, 0)
                d = lathe(f'SatDish{sx}', c, [(0, 0), (.15, .04), (.3, .12), (.28, .14), (.14, .07), (0, .03)], M['gold'], seg=24)
                d.location = (x, y, .62); d.rotation_euler = (math.radians(35), -sx * math.radians(25), 0)
                tube(f'SatBeam{sx}', c, [Vector((x, y, .75)), Vector((x * .5, y * .4, 1.3)), Vector((0, 0, 1.55))], .01, M['violet'])
        if tier >= 3:
            torus('Halo', c, 1.0, .035, M['gold'], loc=(0, .35, 1.65), rot=(math.radians(90), 0, 0), rseg=8)
            for k in range(12):
                a = TAU * k / 12
                block(f'HaloRay_{k}', c, (.035, .035, .18), M['gold'], (math.cos(a) * 1.1, .35, 1.65 + math.sin(a) * 1.1), (0, math.pi / 2 - a, 0), bevel=.008)
            torus('Armillary', c, .55, .015, M['gold'], loc=(0, 0, 1.65), rot=(math.radians(20), math.radians(60), 0), rseg=6)
            banner('BannerBL', c, M, -1.78, .35, h=1.7, seed=3); banner('BannerBR', c, M, 1.78, .35, h=1.7, seed=4)

    def ruin(c):
        rng = broken_plinth(c, M)
        obelisks(c, cold=True, broken={0, 2})
        lathe('Column', c, [(0, 0), (.34, 0), (.3, .12), (.14, .2), (.12, .45), (0, .45)], M['obsidian'], seg=24)
        dish = lathe('DishFallen', c, DISH, M['gold_tarnished'], seg=48, arc=math.radians(250), a0=math.radians(20))
        dish.location = (.45, -.55, .22); dish.rotation_euler = (math.radians(-50), math.radians(20), 0)
        for i in range(5):
            r = random.Random(500 + i)
            crystal(f'OrbShard_{i}', c, Vector((r.uniform(-.6, .4), r.uniform(-.3, .5), .04)), (r.uniform(-1, 1), r.uniform(-1, 1), .3), r.uniform(.15, .28), .06, M['violet_dead'], 5, r)
        tube('ArmFallen', c, [Vector((-1.2, .4, .05)), Vector((-.6, .75, .1)), Vector((-.2, .9, .05))], .03, M['gold_tarnished'])
        banner('BannerL', c, faded(M), -1.0, -1.45, torn=1.0, tilt=(.05, .14), seed=5)
        scatter_rubble('Rubble', c, M['rubble'], rng, 26, .3, 2.2, (.05, .15))

    def cleared(c):
        scatter_rubble('Rubble', c, M['rubble'], random.Random(11), 24, .2, 2.0, (.04, .12))
        star('LostStar', c, .14, .04, M['gold_tarnished'], 4, .03, (.3, .2, .03), (-.2, .1, .5))

    build_family(asset, (ruin, restored, cleared))


STATES = 'ruin / T1 Astral Refinery / T2 Stellar Extractor / T3 Celestial Foundry / cleared'
KITS = {1: ('Chapter01', 'C01_ENV_ASTRAL_REFINERY_001', 'Emberfall Expanse Thermal Astral Refinery: ' + STATES, emberfall),
        2: ('Chapter02', 'C02_ENV_ASTRAL_REFINERY_001', 'Abyssal Tidelands Abyssal Extraction Chamber: ' + STATES, tidelands),
        3: ('Chapter03', 'C03_ENV_ASTRAL_REFINERY_001', 'Verdant Aethergrove Aether Harvesting Shrine: ' + STATES, verdant),
        4: ('Chapter04', 'C04_ENV_ASTRAL_REFINERY_001', 'Frostvoid Wastes Glacial Mineral Extractor: ' + STATES, frostvoid),
        5: ('Chapter05', 'C05_ENV_ASTRAL_REFINERY_001', 'Eclipse Dominion Celestial Energy Collector: ' + STATES, nexus)}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    chapter = int(argv[argv.index('--chapter') + 1]) if '--chapter' in argv else 1
    folder, asset_id, desc, fill = KITS[chapter]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    asset = bpy.data.collections.new(asset_id); bpy.context.scene.collection.children.link(asset)
    asset['sb_asset_id'] = asset_id; asset['sb_export'] = True; asset['sb_profile'] = 'structure512'; asset['sb_shadow'] = True
    asset['sb_category'] = 'ENV'; asset['sb_description'] = desc
    fill(asset)
    for lc in bpy.context.view_layer.layer_collection.children[asset_id].children:
        lc.hide_viewport = not lc.name.endswith('_t1')
    out = BLENDER_ROOT / 'Environment' / folder / f'{asset_id}.blend'
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out)


main()
