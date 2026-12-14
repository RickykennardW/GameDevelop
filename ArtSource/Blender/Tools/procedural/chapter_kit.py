"""Shared geometry for the Chapter 2-5 map overhaul (2026-12-15): helpers only, no assets.

Loaded by tidelands_structures.py, aethergrove_structures.py, frostvoid_structures.py and nexus_structures.py with
    K = runpy.run_path('chapter_kit.py')
Every chapter file models its own buildings; only construction helpers are shared here. FX empties (fx) become the
runtime anchors of tools/map-ambience-runtime.js: finish() projects them to sprite fractions and writes
tools/ambience/<chapter>.json.
"""
import json
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

HERE = Path(__file__).resolve().parent
_src = (HERE / 'fallen_outpost_structures.py').read_text(encoding='utf-8')
O = {'__file__': str(HERE / 'fallen_outpost_structures.py'), '__name__': 'fallen_outpost_lib'}
exec(compile(_src.rsplit('\nmain()', 1)[0], str(HERE / 'fallen_outpost_structures.py'), 'exec'), O)   # helpers only
_ns = O['_ns']
NB, block, lathe, torus, tube, star, crystal, cluster, scatter_rubble = (O[k] for k in ('NB', 'block', 'lathe', 'torus', 'tube', 'star', 'crystal', 'cluster', 'scatter_rubble'))
mat_stone, mat_metal, mat_crystal, mat_cloth, mat_ivory = (O[k] for k in ('mat_stone', 'mat_metal', 'mat_crystal', 'mat_cloth', 'mat_ivory'))
rock, taper_tube, sphere, prism, plate, limb, hip_roof = (O[k] for k in ('rock', 'taper_tube', 'sphere', 'prism', 'plate', 'limb', 'hip_roof'))
marked, fx = O['marked'], O['fx']
mat_moss_stone, mat_water = _ns['mat_moss_stone'], _ns['mat_water']
TAU, PI = math.tau, math.pi
ORTHO = {'prop256': 3.2, 'prop512': 3.2, 'structure512': 6.4, 'structure1024': 12.8}
PROJECT = HERE.parents[3]
BLENDER_ROOT = HERE.parents[1]


def V(*a): return Vector(a)


def asset(aid, desc, profile='structure512', shadow=True):
    return marked(aid, profile, desc, shadow)


SOFT = ('Silt', 'Soil', 'Snow', 'Dust', 'Loam')   # loose ground: these patches thin out into the terrain instead of ending in a line


def soft_copy(mat):
    """The same loose ground with an irregular transparent rim (vertex value `rim`: 0 centre, 1 edge)."""
    name = mat.name + '_Soft'
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = mat.copy(); m.name = name; nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); shader = out.inputs['Surface'].links[0].from_socket
    rim = nt.nodes.new('ShaderNodeAttribute'); rim.attribute_name = 'rim'; co = nt.nodes.new('ShaderNodeTexCoord'); ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 2.6; ns.inputs['Detail'].default_value = 9; ns.inputs['Roughness'].default_value = .68
    nt.links.new(co.outputs['Object'], ns.inputs['Vector']); add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; nt.links.new(ns.outputs['Fac'], add.inputs[0]); add.inputs[1].default_value = -1.5; add.inputs[2].default_value = 1.62
    sub = nt.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; nt.links.new(add.outputs[0], sub.inputs[0]); nt.links.new(rim.outputs['Fac'], sub.inputs[1])
    r = nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value = 0; r.inputs['From Max'].default_value = .5; nt.links.new(sub.outputs[0], r.inputs['Value'])
    edge = nt.nodes.new('ShaderNodeMapRange'); edge.interpolation_type = 'SMOOTHSTEP'; edge.inputs['From Min'].default_value = 1.0; edge.inputs['From Max'].default_value = .78; nt.links.new(rim.outputs['Fac'], edge.inputs['Value'])
    k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; nt.links.new(r.outputs['Result'], k.inputs[0]); nt.links.new(edge.outputs['Result'], k.inputs[1])
    mix = nt.nodes.new('ShaderNodeMixShader'); clear = nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(k.outputs[0], mix.inputs[0]); nt.links.new(clear.outputs[0], mix.inputs[1]); nt.links.new(shader, mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface']); return m


def sheet(name, c, mat, rx, ry, seed, z=.03, wob=.16, loc=(0, 0), seg=72):
    """Flat irregular patch on the ground: water, silt, moss, snow, cracked glaze. Loose ground fades out at its rim."""
    soft = any(k in mat.name for k in SOFT); grow = 1.14 if soft else 1.0
    bm = bmesh.new(); lay = bm.verts.layers.float.new('rim'); rings = []
    for f in (.35, .6, .8, 1.0) if soft else (1.0,):
        ring = []
        for k in range(seg):
            a = TAU * k / seg; q = Vector((math.cos(a) * 1.3 + seed * 3.1, math.sin(a) * 1.3 + seed * 1.7, seed * .7))
            r = (1 + noise.noise(q) * wob * 1.6 + noise.noise(q * 2.7) * wob * .7) * f * grow
            v = bm.verts.new((math.cos(a) * rx * r, math.sin(a) * ry * r, 0)); v[lay] = f; ring.append(v)
        rings.append(ring)
    bm.faces.new(rings[0])
    for A, B in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((A[k], B[k], B[(k + 1) % seg], A[(k + 1) % seg]))
    o = _ns['obj'](name, c, bm, soft_copy(mat) if soft else mat); o.location = (loc[0], loc[1], z); return o


def flood(c, M, rx, ry, seed, loc=(0, 0), silt=True, ripples=2):
    """A building standing in water: wet silt rim, pale foam line, dark water, runtime ripple anchors."""
    if silt: sheet(f'Silt{seed}', c, M['silt'], rx * 1.1, ry * 1.12, seed, .012, loc=loc)
    sheet(f'Foam{seed}', c, M['foam'], rx * 1.02, ry * 1.03, seed, .022, loc=loc)
    sheet(f'Water{seed}', c, M['water'], rx * .985, ry * .98, seed, .034, loc=loc)
    rng = random.Random(seed)
    for k in range(ripples):
        a = rng.uniform(PI * 1.1, PI * 1.9); fx(c, 'ripple', (loc[0] + math.cos(a) * rx * .7, loc[1] + math.sin(a) * ry * .72, .04), rng.uniform(.7, 1.2))


def dome(name, c, mat, r, loc=(0, 0, 0), h=None, seg=32, arc=TAU, a0=0.0, thick=.07, smooth=True):
    h = h or r; n = 9
    out = [(r * math.cos(PI / 2 * k / n), h * math.sin(PI / 2 * k / n)) for k in range(n)] + [(.001, h)]
    inn = [(max(.001, (r - thick)) * math.cos(PI / 2 * k / n), (h - thick) * math.sin(PI / 2 * k / n)) for k in range(n)] + [(.001, h - thick)]
    o = lathe(name, c, out + inn[::-1] + [out[0]] if arc < TAU - .01 else out, mat, seg=seg, arc=arc, a0=a0, smooth=smooth, cap=arc < TAU - .01)
    o.location = loc; return o


def ribs(prefix, c, mat, r, h, loc, n=10, rad=.035, a0=0.0, arc=TAU, swell=1.02):
    """Meridian ribs over a dome."""
    for k in range(n):
        a = a0 + arc * k / n
        tube(f'{prefix}_{k}', c, [V(loc[0] + math.cos(a) * r * swell * math.cos(t), loc[1] + math.sin(a) * r * swell * math.cos(t), loc[2] + h * swell * math.sin(t)) for t in [PI / 2 * i / 6 for i in range(7)]], rad, mat, 6)


def arch(prefix, c, mat, w, h, loc=(0, 0, 0), rz=0.0, depth=.4, t=.3, n=11, missing=(), seed=0, piers=True):
    """Stone arch: piers and voussoirs, spanning local X; missing = indices of fallen voussoirs."""
    rng = random.Random(seed); R = w / 2; spring = h - R; co, si = math.cos(rz), math.sin(rz)
    def at(x, z): return (loc[0] + x * co, loc[1] + x * si, loc[2] + z)
    if piers:
        for s in (-1, 1):
            m = max(1, round(spring / .42))
            for j in range(m):
                block(f'{prefix}_P{s}{j}', c, (t * 1.15, depth * 1.1, spring / m * 1.02), mat, at(s * R, spring * (j + .5) / m), (0, 0, rz + rng.uniform(-.03, .03)), rough=.025, seed=seed + j + s)
    for k in range(n):
        if k in missing: continue
        a = PI * (k + .5) / n
        block(f'{prefix}_V{k}', c, (t, depth, PI * R / n * 1.08), mat, at(math.cos(a) * R, spring + math.sin(a) * R), (0, -a, rz), rough=.022, seed=seed + 40 + k)


def col(prefix, c, mat, x, y, h, r=.2, z=0.0, cap=True, broken=False, seed=0, seg=14):
    rng = random.Random(seed + 7)
    prof = [(0, 0), (r * 1.5, 0), (r * 1.5, .1), (r * 1.1, .18), (r, .26), (r * .86, h - .16)]
    prof += [(0, h - rng.uniform(.1, .3))] if broken else [(r * 1.35, h - .04), (r * 1.4, h), (0, h)] if cap else [(0, h)]
    o = lathe(prefix, c, prof, mat, seg=seg, smooth=False); o.location = (x, y, z)
    if broken: block(prefix + '_Chip', c, (r * 1.2, r, .14), mat, (x, y, z + h - .2), (.2, .15, rng.uniform(0, 3)), rough=.04, seed=seed)
    return o


def drum(name, c, mat, loc, r, L, rz, seg=14):
    """A fallen column drum lying on the ground."""
    o = lathe(name, c, [(0, -L / 2), (r, -L / 2), (r * .95, L / 2), (0, L / 2)], mat, seg=seg, smooth=False)
    o.location = (loc[0], loc[1], loc[2] + r * .85); o.rotation_euler = (PI / 2, 0, rz); return o


def steps(prefix, c, mat, w, d, n, y, rise=.14, run=.26, loc=(0, 0)):
    """Stairs descending toward -Y from y."""
    for k in range(n):
        block(f'{prefix}_{k}', c, (w + k * .12, run * 1.04, rise * (n - k)), mat, (loc[0], loc[1] + y - run * (k + .5), rise * (n - k) / 2), rough=.012, seed=k)


def courses(prefix, c, mats, x0, x1, y, rows, bw=.5, bh=.32, depth=.42, rz=0.0, seed=0, ruin=.35):
    """A masonry wall along X with a broken top."""
    rng = random.Random(seed); n = max(1, round((x1 - x0) / bw)); top = rows
    for i in range(n):
        top = max(1, min(rows, top + rng.choice((-1, 0, 0, 1)))) if rng.random() < ruin * 2 else top
        for j in range(top if rng.random() > ruin * .3 else max(1, top - 1)):
            off = (j % 2) * bw * .25
            block(f'{prefix}_{i}_{j}', c, (bw * 1.0, depth, bh), mats[(i + j) % len(mats)], (x0 + (i + .5) * bw + off, y, bh * (j + .5)), (0, 0, rz + rng.uniform(-.03, .03)), rough=.024, seed=seed + i * 7 + j)


def statue(prefix, c, M, x, y, h, stone, seed=0, staff=False, crown=False, gold='gold', arms=True, broken=False):
    """Robed figure: plinth, folded robe, torso, arms, hooded head."""
    s = h / 2.6; L = lambda n, prof, mat, seg=14: lathe(f'{prefix}_{n}', c, [(r * s, z * s) for r, z in prof], mat, seg=seg, smooth=True)
    block(prefix + '_Base', c, (1.1 * s, 1.0 * s, .34 * s), stone, (x, y, .17 * s), rough=.02, seed=seed)
    for n, prof in (('Robe', [(0, 0), (.46, 0), (.42, .2), (.3, .8), (.25, 1.1), (0, 1.12)]), ('Torso', [(0, 1.05), (.25, 1.08), (.33, 1.45), (.3, 1.62), (.1, 1.74), (0, 1.75)])):
        L(n, prof, stone).location = (x, y, .34 * s)
    for k in range(7):
        a = PI * 1.02 + PI * .96 * k / 6
        tube(f'{prefix}_Fold{k}', c, [V(x + math.cos(a) * .45 * s, y + math.sin(a) * .45 * s, .36 * s), V(x + math.cos(a) * .34 * s, y + math.sin(a) * .34 * s, .9 * s), V(x + math.cos(a) * .25 * s, y + math.sin(a) * .25 * s, 1.42 * s)], .035 * s, stone, 5)
    if arms:
        for q in (-1, 1):
            hand = V(x + q * (.36 if staff and q > 0 else .12) * s, y - .38 * s, (1.35 if staff and q > 0 else 1.25) * s)
            taper_tube(f'{prefix}_Arm{q}', c, [V(x + q * .3 * s, y, 1.85 * s), V(x + q * .43 * s, y - .16 * s, 1.5 * s), hand], [.11 * s, .1 * s, .075 * s], stone, 8, seed)
    if not broken:
        sphere(prefix + '_Head', c, .19 * s, stone, (x, y - .03 * s, 2.28 * s), 16, 12, 1.2)
        dome(prefix + '_Hood', c, stone, .26 * s, (x, y + .05 * s, 2.14 * s), .42 * s, 16)
    if staff: tube(prefix + '_Staff', c, [V(x + .38 * s, y - .4 * s, .2 * s), V(x + .38 * s, y - .4 * s, 2.7 * s)], .04 * s, M[gold])
    if crown and not broken:
        torus(prefix + '_Crown', c, .22 * s, .03 * s, M[gold], loc=(x, y - .02 * s, 2.46 * s), seg=20, rseg=6)
        for k in range(7):
            a = TAU * k / 7
            crystal(f'{prefix}_Point{k}', c, V(x + math.cos(a) * .22 * s, y + math.sin(a) * .22 * s, 2.45 * s), (math.cos(a) * .25, math.sin(a) * .25, 1), .3 * s, .035 * s, M[gold], 4)


def strand(name, c, mat, x, y, h, rng, w=.05, lean=.25, n=6):
    """One flat kelp/grass blade as a tapering ribbon."""
    a = rng.uniform(0, TAU); b = rng.uniform(0, TAU); bm = bmesh.new(); prev = None
    for i in range(n + 1):
        t = i / n; q = V(math.cos(a) * lean * t * t * h + math.sin(t * 5 + b) * .06 * h * t, math.sin(a) * lean * t * t * h, t * h)
        ww = w * (1 - t) ** .6 * (1 + .3 * math.sin(t * 14 + b)) + .006; d = V(math.cos(b), math.sin(b) * .5, 0) * ww
        pair = (bm.verts.new(q - d), bm.verts.new(q + d))
        if prev: bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
        prev = pair
    o = _ns['obj'](name, c, bm, mat, True); o.location = (x, y, 0); return o


def litter(prefix, c, mats, rng, n, r0, r1, size=(.06, .2), sy=.8):
    """Flat broken masonry on the ground."""
    for k in range(n):
        a = rng.uniform(0, TAU); r = rng.uniform(r0, r1); s = rng.uniform(*size)
        block(f'{prefix}_{k}', c, (s * rng.uniform(1.1, 2), s * rng.uniform(.8, 1.4), s * rng.uniform(.4, .8)), mats[k % len(mats)],
              (math.cos(a) * r, math.sin(a) * r * sy, s * .22), (rng.uniform(-.35, .35), rng.uniform(-.35, .35), rng.uniform(0, TAU)), rough=.035, seed=k)


def objects(c):
    out = list(c.objects)
    for ch in c.children: out += objects(ch)
    return out


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0


def fit(c, ortho):
    """Scale a model that would leave its picture (the cast shadow needs the margin) about its ground centre."""
    bpy.context.view_layer.update(); e = math.radians(60); k = 1.0; dg = bpy.context.evaluated_depsgraph_get()
    for o in objects(c):
        if o.get('fx_kind'): continue
        for v in o.bound_box:
            p = o.matrix_world @ Vector(v); sy = (p.y * math.sin(e) + p.z * math.cos(e)) / ortho
            for q, lim in ((abs(p.x) / ortho, .475), (sy, .615), (-sy, .335)):
                if q > lim: k = min(k, lim / q)
    if k < 1:
        for o in objects(c):
            if o.parent is None: o.location = o.location * k; o.scale = o.scale * k
            if o.get('fx_kind'): o['fx_size'] = float(o.get('fx_size', 1.0)) * k
        bpy.context.view_layer.update(); print('fit', c['sb_asset_id'], round(k, 3))


def finish(chapter, name, sway=None):
    """Save the blend and write the runtime anchors. sway = {asset: strength} for plants that lean in the current or wind."""
    bpy.context.view_layer.update(); out = {}; e = math.radians(60)
    for c in [c for c in bpy.data.collections if c.get('sb_asset_id')]:
        aid = c['sb_asset_id']; ortho = ORTHO[c['sb_profile']]; a = {}; fit(c, ortho)
        for o in objects(c):
            if not o.get('fx_kind'): continue
            p = o.matrix_world.translation
            a.setdefault(o['fx_kind'], []).append([round(.5 + p.x / ortho, 4), round(.64 - (p.y * math.sin(e) + p.z * math.cos(e)) / ortho, 4), round(float(o.get('fx_size', 1.0)), 3)])
        if sway and aid in sway: a['sway'] = sway[aid]
        if a: out[aid] = {'Ortho': ortho, **a}
    f = BLENDER_ROOT / 'Environment' / f'Chapter{chapter:02d}' / f'C{chapter:02d}_ENV_{name}_001.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(f), compress=True)
    j = PROJECT / 'tools' / 'ambience'; j.mkdir(exist_ok=True)
    (j / f'chapter{chapter}.json').write_text(json.dumps({'Note': 'Generated by ArtSource/Blender/Tools/procedural: effect anchors as fractions of each sprite [x, y, size].', 'Assets': out}, indent=1) + '\n', encoding='utf-8')
    print('SAVED', f, sum(1 for c in bpy.data.collections if c.get('sb_asset_id')), 'assets')
