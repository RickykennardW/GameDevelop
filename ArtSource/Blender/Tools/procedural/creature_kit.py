"""Shared kit for the Chapter 2-5 creature rosters (user, 2026-12-11: "five genuinely different enemy ecosystems").

Geometry, materials, rig, gaits, camera and export used by creatures_{tidelands,aethergrove,frostvoid,nexus}.py.
Every creature is its own model (no Chapter 1 mesh or texture is reused); only these builders are shared.

    blender -b --factory-startup --python creatures_<chapter>.py -- --out DIR [--only Id,Id] [--sheet] [--save] [--portraits] [--dirs Left,Right]

Renders (transparent PNG, Cycles, orthographic gameplay camera 35 degrees above the ground, the same as the bosses):
    <out>/<Id>/<Dir>_<Mode>_<frame>.png   Dir = Down Up Left Right; frames per mode in FRAMES (Skill only for the elite)
    <out>/<Id>/portrait.png, icon.png     three-quarter view, separate cameras (never the gameplay view)
    <out>/<Id>/meta.json                  cell size, pivot, metres
The front of every creature faces -Y; the ground contact is the origin. PX pixels per metre is constant, so all creatures share
one pixel density. tools/build-creatures.py composes the sheets. --save writes ArtSource/Blender/Characters/C0x_MOB_<ID>_001.blend.
"""
import json, math, random, sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

HERE = Path(__file__).resolve().parent
_src = (HERE / 'jack_vanguard.py').read_text(encoding='utf-8')
_ns = {'__file__': str(HERE / 'jack_vanguard.py'), '__name__': 'jack_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'jack_vanguard.py'), 'exec'), _ns)   # helpers only
NB, torus, crystal, sphere, block, obj, place, star = (_ns[k] for k in ('NB', 'torus', 'crystal', 'sphere', 'block', 'obj', 'place', 'star'))
_lathe = _ns['lathe']
TAU = math.tau; PI = math.pi
BLENDER_ROOT = Path(__file__).resolve().parents[2]
DIRS = {'Down': 0.0, 'Right': PI / 2, 'Up': PI, 'Left': -PI / 2}
FRAMES = {'Idle': 4, 'Move': 6, 'Hit': 2, 'Death': 5, 'Skill': 4}
PX, ELEV, DROP = 92, 35.0, .24     # render pixels per metre; gameplay camera elevation; pivot below the cell centre
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def V(*a): return Vector(a)


# ---------------------------------------------------------------- materials
def hide(name, dark, light, scale=4.0, rough=.55, metal=0.0, bump=.35, cells=0.0, vein=None, vein_s=0.0, vein_w=.03, vein_scale=3.2, rim=None, rim_s=.6, coat=0.0):
    """Organic or mineral surface: two-tone noise, worn edges, optional scale cells, glowing veins and a faint rim glow."""
    nb = NB(name); n = nb.noise(scale, 8, .6).outputs['Fac']
    col = nb.mixc(nb.mrange(n, .32, .68), dark, light)
    col = nb.mixc(nb.math('MULTIPLY', nb.cavity(.47, .56), .55), col, tuple(min(1, c * 1.9 + .03) for c in light))
    h = nb.noise(scale * 5, 6, .6).outputs['Fac']
    if cells:
        v = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=cells); nb.link(nb.co, v.inputs['Vector'])
        edge = nb.mrange(v.outputs['Distance'], 0, .09, 1, 0); col = nb.mixc(nb.math('MULTIPLY', edge, .8), col, tuple(c * .25 for c in dark)); h = nb.math('SUBTRACT', h, edge)
    emit = es = None
    if vein:
        w = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=vein_scale); nb.link(nb.co, w.inputs['Vector'])
        mask = nb.mrange(nb.noise(1.7, 2).outputs['Fac'], .42, .56); line = nb.mrange(w.outputs['Distance'], 0, vein_w, 1, 0)
        es = nb.math('MULTIPLY', nb.math('MULTIPLY', line, mask), vein_s); emit = vein
    if rim:
        lw = nb.n('ShaderNodeLayerWeight', Blend=.28); f = nb.math('MULTIPLY', nb.math('POWER', lw.outputs['Facing'], 2.2), rim_s)
        if emit is None: emit, es = rim, f
        else: es = nb.math('ADD', es, f)
    return nb.bsdf(col, rough, metal, nb.bump(h, bump, .02), emit, 0.0 if es is None else es, coat=coat)


def glow(name, color, strength, base=None):
    """Emitter with a hotter core facing the camera."""
    nb = NB(name); lw = nb.n('ShaderNodeLayerWeight', Blend=.5); s = nb.mrange(lw.outputs['Facing'], 0, 1, strength * 1.25, strength * .5)
    return nb.bsdf(base or color, .35, 0.0, None, color, s)


def glass(name, color, emit, strength, rough=.08, trans=.6):
    nb = NB(name); n = nb.mrange(nb.noise(5, 3).outputs['Fac'], .3, .7, .4, 1.5); lw = nb.n('ShaderNodeLayerWeight', Blend=.35)
    e = nb.math('MULTIPLY', nb.math('MULTIPLY', n, nb.mrange(lw.outputs['Facing'], 0, 1, .25, 1.4)), strength)
    return nb.bsdf(color, rough, 0.0, nb.bump(nb.noise(9, 4).outputs['Fac'], .12, .01), emit, e, transmission=trans, ior=1.35, coat=.5)


def metal(name, color, rough=.32): return _ns['mat_metal'](name, color, rough, 1.0, .35)


# ---------------------------------------------------------------- geometry
def spline(pts, n):
    """Catmull-Rom resampling of points (any number of channels)."""
    P = [tuple(p) for p in pts]; P = [tuple(2 * a - b for a, b in zip(P[0], P[1]))] + P + [tuple(2 * a - b for a, b in zip(P[-1], P[-2]))]; out = []
    segs = len(P) - 3
    for i in range(n + 1):
        u = i / n * segs; k = min(int(u), segs - 1); t = u - k; a, b, c, d = P[k:k + 4]
        out.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out


def sweep(name, coll, pts, radii, mat, seg=12, n=None, flat=1.0, rough=0.0, freq=5.0, up=(0, 0, 1), smooth=True, ribs=0, rib=0.0, seed=0):
    """Limb, neck, tail, horn: a tube through pts whose radius follows radii. flat squashes the section along 'up'; ribs adds rings."""
    n = n or max(8, (len(pts) - 1) * 6); rr = radii if len(radii) == len(pts) else [radii[0] + (radii[-1] - radii[0]) * i / (len(pts) - 1) for i in range(len(pts))]
    S = spline([(*p, r) for p, r in zip(pts, rr)], n); bm = bmesh.new(); rings = []; up = Vector(up).normalized()
    for i, (x, y, z, r) in enumerate(S):
        c = V(x, y, z); a, b = S[max(0, i - 1)], S[min(n, i + 1)]; t = (V(*b[:3]) - V(*a[:3])).normalized(); side = t.cross(up)
        if side.length < 1e-3: side = t.cross(V(1, 0, 0))
        side.normalize(); nn = side.cross(t).normalized(); r = max(r, .0015); ring = []
        if ribs: r *= 1 + rib * max(0, math.sin(i / n * ribs * TAU)) ** .6
        for k in range(seg):
            q = TAU * k / seg; d = side * math.cos(q) + nn * math.sin(q) * flat; p = c + d * r
            if rough: p += d.normalized() * noise.noise(p * freq + V(seed, seed * 2.3, 0)) * rough * min(1, r * 12)
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, coll, bm, mat, smooth)


def blob(name, coll, loc, size, mat, rough=.0, freq=2.5, seed=0, sub=4, rot=(0, 0, 0), shape=None, smooth=True):
    """Organic mass: an ellipsoid (half sizes) displaced by noise; shape(v) edits the unit sphere first."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0); s = Vector(size)
    for v in bm.verts:
        d = v.co.normalized(); p = shape(v.co.copy()) if shape else v.co.copy(); q = d * freq + V(seed * 3.1, seed * 1.7, seed)
        k = 1 + (noise.noise(q) + .5 * noise.noise(q * 2.1)) * rough if rough else 1
        v.co = V(p.x * s.x, p.y * s.y, p.z * s.z) * k
    return place(obj(name, coll, bm, mat, smooth), loc, rot)


def shell(name, coll, loc, size, mat, th=(0.0, 1.5), ph=(0.0, TAU), thick=.04, ridges=0, ridge=.06, spikes=0.0, rot=(0, 0, 0), nt=12, np=28, lip=0.0, rough=0.0, seed=0, smooth=True):
    """Carapace plate: a patch of an ellipsoid (polar angle th from +Z, azimuth ph), thick, with radial ridges and an optional spiked rim."""
    bm = bmesh.new(); G = []; s = Vector(size); full = abs(ph[1] - ph[0] - TAU) < 1e-6
    for i in range(nt + 1):
        a = th[0] + (th[1] - th[0]) * i / nt; row = []
        for j in range(np if full else np + 1):
            b = ph[0] + (ph[1] - ph[0]) * j / np; u = i / nt
            k = 1 + (ridge * math.cos(b * ridges) * u if ridges else 0) + (spikes * max(0, math.cos(b * (ridges or 8))) ** 3 * u ** 4) + lip * u ** 6
            d = V(math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)); p = V(d.x * s.x, d.y * s.y, d.z * s.z) * k
            if rough: p += d * noise.noise(p * 6 + V(seed, 0, 0)) * rough
            row.append(bm.verts.new(p))
        G.append(row)
    m = len(G[0])
    for i in range(nt):
        for j in range(m if full else m - 1): bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][(j + 1) % m], G[i][(j + 1) % m]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return place(obj(name, coll, bm, mat, smooth, [('SOLIDIFY', dict(thickness=thick, offset=0))]), loc, rot)


def web(name, coll, a, b, mat, thick=.012, sag=.0, rows=6, n=14, ragged=0.0, seed=1, smooth=True, normal=(0, 0, 1)):
    """Membrane (fin, wing, robe) between two polylines a and b; sag bows it along normal, ragged tears the b edge."""
    A, B = spline(a, n), spline(b, n); bm = bmesh.new(); rng = random.Random(seed); nv = Vector(normal); G = []
    for p, q in zip(A, B):
        cut = 1 - ragged * rng.random()
        G.append([bm.verts.new(V(*p).lerp(V(*q), k / rows * cut) + nv * sag * math.sin(PI * k / rows)) for k in range(rows + 1)])
    for r, s in zip(G, G[1:]):
        for k in range(rows): bm.faces.new((r[k], s[k], s[k + 1], r[k + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, coll, bm, mat, smooth, [('SOLIDIFY', dict(thickness=thick, offset=0))])


def prism(name, coll, pts, depth, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=.01):
    """Flat cut plate: polygon pts in the local XZ plane, extruded along Y."""
    bm = bmesh.new(); f = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]; b = [bm.verts.new((x, depth / 2, z)) for x, z in pts]
    bm.faces.new(f); bm.faces.new(list(reversed(b)))
    for i in range(len(pts)): j = (i + 1) % len(pts); bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return place(obj(name, coll, bm, mat, False, [('BEVEL', dict(width=bevel, segments=2, limit_method='ANGLE'))]), loc, rot)


def gem(name, coll, loc, size, mat, sides=6, rot=(0, 0, 0), waist=.35):
    """Double-pointed crystal; size = (radius x, radius y, half height)."""
    bm = bmesh.new(); t = bm.verts.new((0, 0, size[2])); b = bm.verts.new((0, 0, -size[2]))
    R = [[bm.verts.new((math.cos(TAU * k / sides) * size[0], math.sin(TAU * k / sides) * size[1], z * size[2])) for k in range(sides)] for z in (waist, -waist)]
    for k in range(sides):
        j = (k + 1) % sides; bm.faces.new((R[0][k], R[0][j], t)); bm.faces.new((R[1][j], R[1][k], b)); bm.faces.new((R[0][k], R[1][k], R[1][j], R[0][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return place(obj(name, coll, bm, mat), loc, rot)


# ---------------------------------------------------------------- rig
class Creature:
    """Joints are empties; parts are authored in rest-pose world space and attached to one joint."""
    def __init__(self, cid, coll):
        self.id, self.coll, self.J, self.W, self.n = cid, coll, {}, {}, 0
        self.legs, self.sways, self.spins, self.shards = [], [], [], []    # (hip, knee, phase, swing, lift) (joint, axis, amp, phase, speed) (joint, axis, turns) joint
        self.bob, self.float, self.lean, self.stride_roll, self.death, self.fall = .03, 0.0, .06, .0, 'crumple', 1.0
        self.side = PI / 2                         # yaw of the Left/Right views; flat, wide bodies use a three-quarter turn
        self.ortho, self.portrait, self.icon, self.skill = 2.2, None, None, None
        self.rest = {}; self.joint('root', (0, 0, 0))

    def joint(self, name, loc, parent='root', rot=None):
        e = bpy.data.objects.new(f'{self.id}_J_{name}', None); self.coll.objects.link(e); e.empty_display_size = .05; e.location = loc
        if name != 'root': e.parent = self.J[parent]; e.location = Vector(loc) - self.W[parent]
        self.J[name], self.W[name] = e, Vector(loc); self.rest[name] = (e.location.copy(), tuple(rot or (0, 0, 0))); return name

    def add(self, o, j='root'):
        o.location = Vector(o.location) - self.W[j]; o.parent = self.J[j]; return o

    def name(self, base): self.n += 1; return f'{self.id}_{base}_{self.n}'

    # thin wrappers: build in world space and attach to joint j
    def sweep(self, j, pts, radii, mat, **k): return self.add(sweep(self.name('limb'), self.coll, pts, radii, mat, **k), j)
    def blob(self, j, loc, size, mat, **k): return self.add(blob(self.name('mass'), self.coll, loc, size, mat, **k), j)
    def shell(self, j, loc, size, mat, **k): return self.add(shell(self.name('plate'), self.coll, loc, size, mat, **k), j)
    def web(self, j, a, b, mat, **k): return self.add(web(self.name('web'), self.coll, a, b, mat, **k), j)
    def prism(self, j, pts, depth, mat, **k): return self.add(prism(self.name('cut'), self.coll, pts, depth, mat, **k), j)
    def gem(self, j, loc, size, mat, **k): return self.add(gem(self.name('gem'), self.coll, loc, size, mat, **k), j)
    def spike(self, j, base, axis, length, radius, mat, sides=6, seed=1): return self.add(crystal(self.name('spike'), self.coll, base, axis, length, radius, mat, sides, random.Random(seed)), j)
    def horn(self, j, pts, r, mat, **k): return self.sweep(j, pts, [r] + [r * (1 - (i + 1) / (len(pts) - 1)) ** .8 for i in range(len(pts) - 1)], mat, seg=k.pop('seg', 8), **k)
    def ball(self, j, loc, r, mat, squash=1.0): return self.add(sphere(self.name('ball'), self.coll, r, mat, loc, 18, 12, squash), j)
    def ring(self, j, loc, R, r, mat, rot=(0, 0, 0), flat=1.0, **k): return self.add(torus(self.name('ring'), self.coll, R, r, mat, loc=loc, rot=rot, flat=flat, rseg=8, **k), j)
    def lathe(self, j, prof, mat, loc=(0, 0, 0), rot=(0, 0, 0), seg=24, smooth=True, scale=(1, 1, 1), **k): return self.add(place(_lathe(self.name('turn'), self.coll, prof, mat, seg=seg, smooth=smooth, **k), loc, rot, scale), j)
    def block(self, j, size, mat, loc, rot=(0, 0, 0), rough=0.0, seed=0, bevel=.02): return self.add(block(self.name('block'), self.coll, size, mat, loc, rot, bevel, rough, seed), j)
    def star(self, j, loc, r_out, r_in, mat, points=4, depth=.03, rot=(PI / 2, 0, 0)): return self.add(star(self.name('sigil'), self.coll, r_out, r_in, mat, points, depth, loc, rot), j)

    def eye(self, j, loc, r, mat, dark, yaw=0.0, slant=.4):
        """Recessed predator eye: a dark socket and a slanted glowing slit facing -Y, turned by yaw around Z."""
        s = -1 if loc[0] < 0 else 1 if loc[0] > 0 else 0; f = Matrix.Rotation(yaw, 3, 'Z') @ V(0, -1, 0)
        self.blob(j, loc, (r * 1.5, r * .9, r * 1.15), dark, sub=2, rot=(0, -slant * s, yaw)); self.blob(j, V(*loc) + f * r * .55, (r * 1.15, r * .6, r * .5), mat, sub=2, rot=(0, -slant * s, yaw))

    # ------------------------------------------------------------ animation
    def pose(self, mode, f):
        n = FRAMES[mode]; p = f / n; loc, rot, scale = {}, {}, {}
        for k, (l, r) in self.rest.items(): loc[k] = l.copy(); rot[k] = list(r); scale[k] = 1.0
        s = math.sin(TAU * p); R = loc['root']; moving = mode == 'Move'
        amp = 1.0 if moving else .45 if mode == 'Idle' else .25
        for j, ax, a, ph, sp in self.sways: rot[j][ax] += a * amp * math.sin(TAU * (p * sp + ph))
        for j, ax, turns in self.spins: rot[j][ax] += TAU * turns * p
        if self.float: R.z += self.bob * s * (1.2 if moving else 1)
        elif moving: R.z += self.bob * abs(s); rot['root'][1] += self.stride_roll * s
        elif mode == 'Idle': scale['root'] = 1 + .012 * s
        if moving:
            rot['root'][0] += self.lean
            for hip, knee, ph, swing, lift in self.legs:
                q = TAU * (p + ph); rot[hip][0] += swing * math.sin(q)
                if knee: rot[knee][0] += lift * max(0.0, math.cos(q))
                else: loc[hip].z += lift * .2 * max(0.0, math.cos(q))
        if mode == 'Hit':
            k = [1.0, .45][f]; rot['root'][0] -= .2 * k; R.y += .07 * k; R.z += .03 * k; rot['root'][1] += .1 * k
            for i, (j, ax, a, ph, sp) in enumerate(self.sways): rot[j][ax] += a * 1.4 * k * (1 if i % 2 else -1)
        if mode == 'Skill' and self.skill: self.skill(f, p, loc, rot, scale)
        if mode == 'Death': self._death(f, loc, rot, scale)
        for k, e in self.J.items(): e.location = loc[k]; e.rotation_euler = rot[k]; e.scale = (scale[k],) * 3 if isinstance(scale[k], (int, float)) else scale[k]

    def _death(self, f, loc, rot, scale):
        k = [.12, .4, .72, .92, 1.0][f]; rng = random.Random(len(self.id)); R = loc['root']
        for hip, knee, ph, swing, lift in self.legs:
            rot[hip][1] += (.7 if self.W[hip].x > 0 else -.7) * k; rot[hip][0] += .5 * k * (1 if ph else -1)
            if knee: rot[knee][0] += lift * .9 * k
        if self.death == 'topple': rot['root'][1] += 1.35 * k * self.fall; R.z += .16 * math.sin(PI * k) + .12 * k; R.x -= .18 * k
        elif self.death == 'crumple': scale['root'] = (1 + .12 * k, 1 + .12 * k, 1 - .52 * k); rot['root'][0] += .3 * k
        elif self.death == 'drop': R.z -= self.float * k * k; rot['root'][0] += .75 * k; rot['root'][1] += .5 * k; scale['root'] = 1 - .14 * k
        elif self.death == 'kneel': R.z -= .3 * k * self.fall; rot['root'][0] += .75 * k
        for j in self.shards:
            d = self.W[j] - V(0, 0, self.W[j].z * .6); d = d.normalized() if d.length > 1e-3 else V(0, 0, 1)
            d = V(d.x + rng.uniform(-.5, .5), d.y + rng.uniform(-.5, .5), d.z); t = .55 * k * rng.uniform(.6, 1.2)
            loc[j] += V(d.x, d.y, d.z * .6) * t; loc[j].z -= self.W[j].z * .75 * k * k
            for ax in range(3): rot[j][ax] += rng.uniform(-1.6, 1.6) * k


# ---------------------------------------------------------------- scene and export
def rig_scene(look):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.device = 'CPU'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices: d.use = d.type == 'OPTIX'
        if any(d.use for d in pr.devices): sc.cycles.device = 'GPU'; sc.cycles.denoiser = 'OPTIX'
        else: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception as e: print('CPU render:', e)
    sc.render.film_transparent = True; sc.render.use_persistent_data = True; sc.render.resolution_percentage = 100
    st = sc.render.image_settings; st.file_format = 'PNG'; st.color_mode = 'RGBA'; st.color_depth = '8'
    sc.view_settings.view_transform = 'Standard'     # keeps the glow colours saturated; AgX washed them to white
    sc.render.use_compositing = False; sc.render.use_sequencer = False
    rig = bpy.data.collections.new('CreatureRenderRig'); sc.collection.children.link(rig)
    cd = bpy.data.cameras.new('CreatureCam'); cd.type = 'ORTHO'; cd.clip_start = .1; cd.clip_end = 90
    cam = bpy.data.objects.new('CreatureCam', cd); rig.objects.link(cam); sc.camera = cam; rim = look.get('rim_e', 2.2)
    for name, col, e, ang, d in (('Key', look['key'], look.get('key_e', 2.6), 4, (.45, .5, -.8)), ('RimL', look['rim'], rim, 8, (.75, -.62, -.3)),
                                 ('RimR', look['rim2'], rim * .8, 8, (-.8, -.5, -.25)), ('Fill', look['fill'], look.get('fill_e', .45), 25, (-.35, .85, -.25))):
        L = bpy.data.lights.new('Creature' + name, 'SUN'); L.color = col; L.energy = e; L.angle = math.radians(ang)
        try: L.use_shadow = name == 'Key'
        except Exception: pass
        o = bpy.data.objects.new('Creature' + name, L); rig.objects.link(o); o.rotation_euler = Vector(d).normalized().to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('CreatureWorld'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*look['sky'], 1); bg.inputs['Strength'].default_value = 1.0; sc.world = w
    return cam


def aim(cam, target, elev, ortho, res):
    sc = bpy.context.scene; e = math.radians(elev); cam.data.ortho_scale = ortho
    cam.location = Vector(target) + V(0, -30 * math.cos(e), 30 * math.sin(e)); cam.rotation_euler = (PI / 2 - e, 0, 0); sc.render.resolution_x = sc.render.resolution_y = res


def shoot(path): bpy.context.scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)


def turn(c, yaw):
    """Turn the posed creature to a travel direction (the pose itself is authored facing the camera)."""
    r = c.J['root']; M = Matrix.Rotation(yaw, 3, 'Z'); r.location = M @ r.location; r.rotation_euler = (M @ r.rotation_euler.to_matrix()).to_euler()


def run(chapter, look, roster):
    """Build every creature of a chapter in its own collection and render it alone."""
    only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
    out = Path(argv[argv.index('--out') + 1]) if '--out' in argv else BLENDER_ROOT / 'Renders' / 'Creatures'; sheet = '--sheet' in argv
    for cid, fn in roster.items():
        if only and cid not in only: continue
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        for coll in list(bpy.data.collections): bpy.data.collections.remove(coll)
        for m in list(bpy.data.materials): bpy.data.materials.remove(m)
        coll = bpy.data.collections.new(f'C0{chapter}_MOB_{cid.upper()}_001'); bpy.context.scene.collection.children.link(coll)
        c = Creature(cid, coll); fn(c); cam = rig_scene(look); d0 = out / cid; d0.mkdir(parents=True, exist_ok=True)
        res = round(c.ortho * PX / 2) * 2; target = V(0, 0, c.ortho * DROP / math.cos(math.radians(ELEV)))
        for d, yaw in DIRS.items():
            if '--dirs' in argv and d not in argv[argv.index('--dirs') + 1].split(','): continue
            for m, n in FRAMES.items():
                if m == 'Skill' and not c.skill or '--portraits' in argv: continue
                for f in range(n):
                    if sheet and not (m == 'Move' and f == 1 and d != 'Left' or d == 'Down' and (m, f) in (('Death', 2), ('Skill', 2))): continue
                    c.pose(m, f); turn(c, yaw if d in ('Down', 'Up') else math.copysign(c.side, yaw)); aim(cam, target, ELEV, c.ortho, res); shoot(d0 / f'{d}_{m}_{f}.png')
        if '--dirs' in argv: print('CREATURE DONE', cid, flush=True); continue
        for kind, (t, elev, ortho, yaw), px in (('portrait', c.portrait, 480), ('icon', c.icon, 240)):
            c.pose('Idle', 1); turn(c, yaw); aim(cam, t, elev, ortho, px); shoot(d0 / f'{kind}.png')
        (d0 / 'meta.json').write_text(json.dumps({'cell': res, 'pivot': [.5, .5 + DROP], 'ortho': c.ortho, 'frames': {m: n for m, n in FRAMES.items() if m != 'Skill' or c.skill}}))
        if '--save' in argv:
            c.pose('Idle', 0); path = BLENDER_ROOT / 'Characters' / f'C0{chapter}_MOB_{cid.upper()}_001.blend'
            bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
        print('CREATURE DONE', cid, flush=True)
    print('ROSTER RENDER DONE', chapter)
