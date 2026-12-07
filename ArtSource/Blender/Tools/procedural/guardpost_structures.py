"""Procedural source for the Western Caldera Guard Post (Stage 1-1, Emberfall Expanse).

    blender -b --factory-startup --python guardpost_structures.py

Builds ArtSource/Blender/Environment/Chapter01/C01_ENV_GUARDPOST_001.blend holding these marked assets, rendered by
the BlenderPipeline exporter (60 degree orthographic camera, Emberfall lights, transparent film):

    C01_ENV_GUARDPOST_RELAY_001      Celestial Defense Relay, the Stage 1-1 finish: octagonal obsidian platform, gold
                                     rings, an ivory-banded spire holding a violet relay crystal in a gold halo, three
                                     small amber pylons. The road ends on its east step.
    C01_ENV_GUARDPOST_TOWER_001      Western Watchtower: obsidian footing, tapered basalt shaft with ivory/gold bands,
                                     crenellated lookout platform, indigo cap, gold star finial and a watch lantern.
    C01_ENV_GUARDPOST_BARRACKS_001   Guard Barracks: obsidian plinth, ivory walls, indigo hip roof, warm windows,
                                     a gold-trimmed door and supply crates (no interior).
    C01_ENV_GUARDPOST_BANNER_001     Celestial Defense Command standard: one tall banner with the star-in-ring emblem.
    C01_ENV_GUARDPOST_BANNER_002     Twin banners on a gold crossbar (a distinct model, never a repeat).
    C01_ENV_GUARDPOST_BARRICADE_001  Basalt barricade: dressed blocks, gold-capped iron posts and angled spikes.

Materials and helpers come from prologue_structures.py / astral_refinery.py, so the post reads as the same world.
Ground contact z = 0, footprint centred on the origin (pivot 0.5, 0.64). Nothing outside the .blend is written.
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
_src = (HERE / 'prologue_structures.py').read_text(encoding='utf-8')
P = {'__file__': str(HERE / 'prologue_structures.py'), '__name__': 'prologue_structures_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'prologue_structures.py'), 'exec'), P)   # helpers only
_ns = P['_ns']
NB, block, lathe, torus, star, crystal, cluster, scatter_rubble = (_ns[k] for k in ('NB', 'block', 'lathe', 'torus', 'star', 'crystal', 'cluster', 'scatter_rubble'))
mat_cloth, mat_crystal = _ns['mat_cloth'], _ns['mat_crystal']
marked, hip_roof, rock = P['marked'], P['hip_roof'], P['rock']
TAU = math.tau
BLENDER_ROOT = Path(__file__).resolve().parents[2]


def guard_materials():
    M = P['volcanic_materials'](P['materials']())
    M['relay'] = mat_crystal('C01_GP_RelayCrystal', (.32, .14, .62), (.62, .42, 1.0), 3.4)
    M['relaycyan'] = mat_crystal('C01_GP_RelayCyan', (.1, .36, .5), (.35, .85, 1.0), 2.4)
    M['command'] = mat_cloth('C01_GP_CommandBanner', (.05, .035, .16))
    M['commandred'] = mat_cloth('C01_GP_CommandEmber', (.32, .06, .04))
    M['iron'] = _ns['emberfall_materials']()['iron']
    return M


def emblem(prefix, coll, M, loc, size=.22, rot=(math.pi / 2, 0, 0)):
    """Celestial Defense Command emblem: a gold four-point star inside a gold ring, facing the camera (-Y)."""
    torus(prefix + 'Ring', coll, size, size * .1, M['gold'], loc=loc, rot=rot, seg=32, rseg=6)
    star(prefix + 'Star', coll, size * .82, size * .26, M['gold'], 4, .03, loc, rot)


def banner_cloth(name, coll, M, x0, z0, w, h, mat, wave=.1, seed=0):
    """A hanging banner in the XZ plane (faces -Y) with a gentle ripple and a swallow-tail hem."""
    import bmesh
    nx, nz = 6, 10; bm = bmesh.new(); grid = []
    for iz in range(nz + 1):
        row = []
        for ix in range(nx + 1):
            u, v = ix / nx, iz / nz
            tail = max(0.0, 1 - abs(u - .5) * 2) * .18 * h if iz == nz else 0
            row.append(bm.verts.new((x0 + (u - .5) * w, math.sin(v * 4.0 + seed) * wave * v, z0 - v * h + tail)))
        grid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _ns['obj'](name, coll, bm, mat, smooth=True)
    o.modifiers.new('thick', 'SOLIDIFY').thickness = .02
    return o


def relay(M):
    c = marked('C01_ENV_GUARDPOST_RELAY_001', 'structure1024', 'Stage 1-1: Celestial Defense Relay (finish structure of the Western Caldera Guard Post)', shadow=False)
    rng = random.Random(211)
    lathe('Platform', c, [(0, 0), (2.7, 0), (2.7, .22), (2.55, .3), (2.2, .3), (2.2, .42), (0, .42)], M['obsidian'], seg=8, smooth=False)
    torus('PlatformRing', c, 2.45, .05, M['gold'], loc=(0, 0, .31), seg=8, rseg=6)
    lathe('Dais', c, [(0, 0), (1.45, 0), (1.45, .18), (1.3, .24), (0, .24)], M['ruinstone'], seg=24).location = (0, 0, .42)
    torus('DaisRing', c, 1.38, .035, M['gold'], loc=(0, 0, .62), seg=32, rseg=6)
    for k in range(8):   # gold star studs on the octagon
        a = TAU * k / 8 + math.pi / 8
        star(f'Stud_{k}', c, .13, .045, M['gold'], 4, .02, (math.cos(a) * 1.85, math.sin(a) * 1.85, .43))
    # spire: obsidian core with ivory/gold bands, a gold cradle, the floating relay crystal in a tilted gold halo
    lathe('Spire', c, [(0, 0), (.55, 0), (.48, .3), (.36, 1.6), (.26, 2.6), (0, 2.75)], M['obsidian'], seg=8, smooth=False).location = (0, 0, .62)
    for z, r in ((.75, .52), (1.5, .43), (2.25, .33)):
        torus(f'Band_{z}', c, r, .045, M['gold'], loc=(0, 0, .62 + z - .6), seg=8, rseg=6)
        lathe(f'Ivory_{z}', c, [(0, 0), (r + .02, 0), (r + .02, .12), (0, .12)], M['ivory'], seg=8, smooth=False).location = (0, 0, .62 + z - .52)
    for k in range(4):   # cradle arms
        a = TAU * k / 4
        _ns['tube'](f'Arm_{k}', c, [(math.cos(a) * .2, math.sin(a) * .2, 3.25), (math.cos(a) * .55, math.sin(a) * .55, 3.7), (math.cos(a) * .35, math.sin(a) * .35, 4.15)], .035, M['gold'])
    crystal('RelayCrystal', c, Vector((0, 0, 3.55)), (0, 0, 1), 1.05, .32, M['relay'], 6, rng)
    crystal('RelayCrystalLow', c, Vector((0, 0, 3.62)), (0, 0, -1), .45, .3, M['relay'], 6, rng)
    torus('Halo', c, .78, .04, M['gold'], loc=(0, 0, 3.95), rot=(.35, .15, 0), seg=48, rseg=6)
    torus('HaloInner', c, .62, .018, M['relaycyan'], loc=(0, 0, 3.95), rot=(-.25, .3, 0), seg=48, rseg=6)
    # three small pylons on the dais rim (relay emitters), amber cores
    for k in range(3):
        a = TAU * k / 3 + math.pi / 2
        x, y = math.cos(a) * 1.95, math.sin(a) * 1.95
        lathe(f'Pylon_{k}', c, [(0, 0), (.24, 0), (.2, .25), (.14, 1.05), (0, 1.15)], M['ruinstone'], seg=6, smooth=False).location = (x, y, .42)
        torus(f'PylonBand_{k}', c, .18, .03, M['gold'], loc=(x, y, .9), seg=6, rseg=6)
        crystal(f'PylonCore_{k}', c, Vector((x, y, 1.5)), (0, 0, 1), .38, .1, M['relaycyan'], 5, rng)
    # console on the south step and the command emblem on its face
    block('Console', c, (.9, .4, .55), M['ruinstone'], (0, -1.75, .7), bevel=.03, rough=.02, seed=3)
    block('ConsoleTop', c, (.95, .45, .06), M['gold'], (0, -1.75, 1.0), bevel=.01)
    emblem('Console', c, M, (0, -1.97, .72), .16)
    scatter_rubble('Rubble', c, M['rubble'], rng, 10, 2.8, 3.6, (.05, .12))


def watchtower(M):
    c = marked('C01_ENV_GUARDPOST_TOWER_001', 'structure512', 'Stage 1-1: Western Watchtower of the Caldera Guard Post')
    rng = random.Random(223)
    block('Footing', c, (1.7, 1.7, .35), M['obsidian'], (0, 0, .175), bevel=.04)
    block('FootingTrim', c, (1.74, 1.74, .05), M['gold'], (0, 0, .36), bevel=.01)
    z = .38
    for i in range(6):   # tapered dressed-basalt shaft
        w = 1.25 - i * .06
        block(f'Course_{i}', c, (w, w, .44), M['ruinstone'], (0, 0, z + .22), (0, 0, rng.uniform(-.02, .02)), rough=.02, seed=i, sub=1)
        z += .44
        if i in (1, 4): block(f'IvoryBand_{i}', c, (w + .06, w + .06, .09), M['ivory'], (0, 0, z - .02), bevel=.01)
    block('Platform', c, (1.75, 1.75, .18), M['obsidian'], (0, 0, z + .09), bevel=.03)
    block('PlatformTrim', c, (1.8, 1.8, .04), M['gold'], (0, 0, z + .2), bevel=.01)
    zp = z + .2
    for k in range(12):   # crenellations, gold caps
        side, t = divmod(k, 3); off = (t - 1) * .55
        x, y = [(off, -.8), (.8, off), (-off, .8), (-.8, -off)][side]
        block(f'Merlon_{k}', c, (.3, .3, .34), M['ruinstone'], (x, y, zp + .17), bevel=.02, rough=.02, seed=30 + k, sub=1)
        block(f'MerlonCap_{k}', c, (.33, .33, .04), M['gold'], (x, y, zp + .36), bevel=.008)
    for k in range(4):   # cap posts and the indigo pyramid cap
        x, y = (-.62 if k % 2 else .62), (-.62 if k < 2 else .62)
        lathe(f'Post_{k}', c, [(0, 0), (.06, 0), (.05, .95), (0, .95)], M['obsidian'], seg=8).location = (x, y, zp)
    import bmesh
    bm = bmesh.new(); h = .8; b = .95; zc = zp + .95
    vs = [bm.verts.new(v) for v in ((-b, -b, zc), (b, -b, zc), (b, b, zc), (-b, b, zc), (0, 0, zc + h))]
    for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)): bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _ns['obj']('Cap', c, bm, M['roof'])
    crystal('Finial', c, Vector((0, 0, zc + h)), (0, 0, 1), .45, .08, M['gold'], 4)
    star('FinialStar', c, .18, .05, M['gold'], 4, .03, (0, -.02, zc + h + .25), (math.pi / 2, 0, 0))
    _ns['sphere']('Lantern', c, .14, M['lantern'], (0, -.62, zp + .55), seg=12, ring=8)
    banner_cloth('Banner', c, M, 0, z - .1, .62, 1.3, M['command'], .05, 1)
    for o in c.objects:
        if o.name.startswith('Banner'): o.location = (0, -.66, 0)
    emblem('Banner', c, M, (0, -.76, z - .55), .17)
    scatter_rubble('Rubble', c, M['rubble'], rng, 10, 1.2, 1.9, (.05, .12))


def barracks(M):
    c = marked('C01_ENV_GUARDPOST_BARRACKS_001', 'structure512', 'Stage 1-1: Guard Barracks of the Caldera Guard Post (exterior only)')
    rng = random.Random(227)
    W, D, H = 3.4, 1.8, 1.25
    block('Plinth', c, (W + .3, D + .3, .22), M['obsidian'], (0, 0, .11), bevel=.03)
    block('Walls', c, (W, D, H), M['ivory_dark'], (0, 0, .22 + H / 2), bevel=.03, rough=.01, seed=2)
    block('TrimTop', c, (W + .06, D + .06, .07), M['gold'], (0, 0, .22 + H), bevel=.01)
    for x in (-W / 2, W / 2):
        for y in (-D / 2, D / 2):
            block(f'Pier_{x}_{y}', c, (.2, .2, H + .05), M['ruinstone'], (x, y, .22 + H / 2), bevel=.02)
    hip_roof('Roof', c, W + .45, D + .5, .85, M['roof'], .22 + H + .02)
    block('Door', c, (.5, .06, .85), M['door'], (0, -D / 2 - .03, .22 + .43), bevel=.01)
    torus('DoorArch', c, .27, .035, M['gold'], arc=math.pi, loc=(0, -D / 2 - .05, .22 + .85), rot=(math.pi / 2, 0, 0), seg=16, rseg=6)
    for x in (-1.05, 1.05):
        block(f'Window_{x}', c, (.42, .05, .38), M['window'], (x, -D / 2 - .02, .22 + .72), bevel=.005)
        block(f'Sill_{x}', c, (.5, .1, .05), M['gold'], (x, -D / 2 - .05, .22 + .5), bevel=.005)
    emblem('Door', c, M, (0, -D / 2 - .06, .22 + 1.08), .13)
    for k, (x, y, s) in enumerate(((1.95, -.9, .38), (2.15, -.45, .3), (-2.0, -.95, .34))):   # supply crates
        block(f'Crate_{k}', c, (s, s, s), M['door'], (x, y, s / 2), (0, 0, rng.uniform(-.4, .4)), bevel=.02)
        block(f'CrateBand_{k}', c, (s + .02, s + .02, .04), M['gold'], (x, y, s * .62), (0, 0, 0), bevel=.005)
    _ns['sphere']('LanternL', c, .09, M['lantern'], (-.5, -D / 2 - .12, .22 + 1.0), seg=10, ring=6)
    _ns['sphere']('LanternR', c, .09, M['lantern'], (.5, -D / 2 - .12, .22 + 1.0), seg=10, ring=6)
    scatter_rubble('Rubble', c, M['rubble'], rng, 8, 2.0, 2.5, (.04, .1))


def banner(M, asset, twin=False, seed=0):
    c = marked(asset, 'structure512', 'Stage 1-1: Celestial Defense Command ' + ('twin standards on a crossbar' if twin else 'standard'))
    rng = random.Random(239 + seed)
    lathe('Foot', c, [(0, 0), (.55, 0), (.55, .14), (.42, .2), (0, .2)], M['basalt'], seg=8, smooth=False)
    torus('FootRing', c, .5, .025, M['gold'], loc=(0, 0, .15), seg=8, rseg=6)
    poles = [(-.55, 0), (.55, 0)] if twin else [(0, 0)]
    H = 2.6 if twin else 3.1
    for k, (x, y) in enumerate(poles):
        lathe(f'Pole_{k}', c, [(0, 0), (.055, 0), (.04, H), (0, H)], M['obsidian'], seg=10).location = (x, y, .2)
        crystal(f'Finial_{k}', c, Vector((x, y, .2 + H)), (0, 0, 1), .3, .06, M['gold'], 4)
        torus(f'PoleBand_{k}', c, .05, .016, M['gold'], loc=(x, y, .7), seg=10, rseg=6)
    if twin:
        block('Crossbar', c, (1.4, .06, .06), M['gold'], (0, 0, .2 + H - .2), bevel=.01)
        for k, (x, _) in enumerate(poles):
            banner_cloth(f'Cloth_{k}', c, M, x, .2 + H - .25, .55, 1.35, M['command'] if k == 0 else M['commandred'], .07, k + seed)
            for o in c.objects:
                if o.name.startswith(f'Cloth_{k}'): o.location = (0, -.08, 0)
            emblem(f'Cloth_{k}', c, M, (x, -.16, .2 + H - .8), .14)
    else:
        block('Arm', c, (.85, .05, .05), M['gold'], (.38, 0, .2 + H - .15), bevel=.01)
        banner_cloth('Cloth', c, M, .4, .2 + H - .18, .72, 1.75, M['command'], .09, seed)
        for o in c.objects:
            if o.name.startswith('Cloth'): o.location = (0, -.08, 0)
        emblem('Cloth', c, M, (.4, -.16, .2 + H - .8), .2)
    scatter_rubble('Rubble', c, M['rubble'], rng, 6, .7, 1.1, (.04, .09))


def barricade(M):
    c = marked('C01_ENV_GUARDPOST_BARRICADE_001', 'structure512', 'Stage 1-1: basalt barricade with gold-capped posts and spikes')
    rng = random.Random(251)
    for i, x in enumerate((-1.3, -.45, .45, 1.3)):
        h = .55 if i in (1, 2) else .42
        block(f'Block_{i}', c, (.8, .55, h), M['ruinstone'], (x, rng.uniform(-.05, .05), h / 2), (0, 0, rng.uniform(-.08, .08)), rough=.025, seed=i, sub=1)
    for i, x in enumerate((-1.75, -.88, 0, .88, 1.75)):
        lathe(f'Post_{i}', c, [(0, 0), (.08, 0), (.07, .95), (0, .95)], M['iron'], seg=8).location = (x, -.05, 0)
        crystal(f'PostCap_{i}', c, Vector((x, -.05, .95)), (0, 0, 1), .16, .07, M['gold'], 4)
    for i in range(7):   # angled spikes pointing outward (south, toward the road)
        x = -1.6 + i * .53
        crystal(f'Spike_{i}', c, Vector((x, -.25, .3)), (0, -1, .55), .75, .05, M['iron'], 4)
    block('Rail', c, (3.6, .08, .07), M['gold'], (0, -.05, .78), bevel=.01)
    rock('Fallen', c, M['ruinstone'], (1.9, .5, 0), (.32, .28, .22), 13, .35)
    scatter_rubble('Rubble', c, M['rubble'], rng, 10, 1.2, 2.2, (.04, .11))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    M = guard_materials()
    relay(M); watchtower(M); barracks(M)
    banner(M, 'C01_ENV_GUARDPOST_BANNER_001'); banner(M, 'C01_ENV_GUARDPOST_BANNER_002', twin=True, seed=5)
    barricade(M)
    out = BLENDER_ROOT / 'Environment' / 'Chapter01' / 'C01_ENV_GUARDPOST_001.blend'
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out)


main()
