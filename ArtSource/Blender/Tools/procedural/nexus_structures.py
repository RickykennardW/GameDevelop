"""Chapter 5 Celestial Nexus environment library (2026-12-15): the seat of the star builders, coming apart in the void.

    blender -b --factory-startup --python nexus_structures.py
    python ArtSource/Tools/BlenderPipeline/run_export.py --blend ArtSource/Blender/Environment/Chapter05/C05_ENV_NEX_001.blend

Architecture: black astral marble with gold veins, engraved gold trim, ivory plating, violet eclipse light held in metal.
PART* assets face the camera squarely and are drawn as moving sprites (tools/map-ambience-runtime.js part_ anchors).
  Parts       PARTRING PARTGEAR PARTSHARD PARTISLET PARTCARD
  Shared      CRYSTAL COLUMN LAMP CONDUIT STATUE SEAL RUBBLE FISSURE
  5-1 gateway GATEWAY PORTAL PYLON STAIRS                  finish C05_ENV_BASE_101 the last standing gate
  5-2 city    HOUSE TOWER LIGHTWELL ROADWRECK              finish C05_ENV_BASE_102 the star forum
  5-3 rings   ORBITAL MECHANISM STARLENS MOONS             finish C05_ENV_BASE_103 the fractured observatory
  5-4 heart   REACTOR COIL TURBINE REGULATOR               finish C05_ENV_BASE_104 the heart vessel
  5-5 throne  THRONE CROWN CARDS ARCHON ENGINE STANDARD    finish C05_ENV_BASE_105 the Joker's final court
"""
import math
import random
import runpy
from pathlib import Path

globals().update({k: v for k, v in runpy.run_path(str(Path(__file__).resolve().parent / 'chapter_kit.py')).items() if not k.startswith('__')})
FACE = PI / 6   # tilt that turns a flat ring (normal +Z) squarely to the 60 degree camera


def mat_marble(name, a, b, vein, amount=.8, rough=.25, emit=None, strength=0.0, scale=1.5):
    """Polished astral marble: dark clouded body and thin wandering veins."""
    nb = NB(name); base = nb.ramp(nb.noise(scale * 1.4, 10, .6).outputs['Fac'], [(.35, a), (.7, b)])
    n = nb.noise(scale, 8, .62).outputs['Fac']; d = nb.math('ABSOLUTE', nb.math('SUBTRACT', n, .5), 0); v = nb.math('MULTIPLY', nb.mrange(d, 0, .012, 1, 0), amount)
    col = nb.mixc(v, base, vein); col = nb.mixc(nb.math('MULTIPLY', nb.cavity(.44, .52), .3), col, tuple(x * .4 for x in a), 'MULTIPLY')
    return nb.bsdf(col, rough, 0.0, nb.bump(nb.noise(scale * 9, 6).outputs['Fac'], .08), emit, nb.math('MULTIPLY', v, strength) if emit else 0.0, coat=.4)


def materials():
    return dict(
        black=mat_marble('C05_NX_BlackMarble', (.014, .012, .022), (.06, .05, .085), (.55, .38, .16)), dark=mat_marble('C05_NX_VoidMarble', (.02, .015, .035), (.085, .06, .13), (.3, .1, .6), .7, .3, (.35, .08, .9), .7),
        stone=mat_stone('C05_NX_AstralStone', (.05, .045, .07), (.18, .16, .22), None, 0, scale=2.6, crevice=.02, rough=.6), ivory=mat_ivory('C05_NX_Ivory', (.5, .45, .4)),
        gold=mat_metal('C05_NX_Gold', (.72, .5, .2), .28, .95, .4, ((.22, .13, .06), .4)), gold_old=mat_metal('C05_NX_GoldOld', (.4, .28, .12), .45, .95, .5, ((.09, .07, .1), .6)), iron=mat_metal('C05_NX_Iron', (.07, .065, .09), .42, .95, .4),
        violet=mat_crystal('C05_NX_Violet', (.22, .06, .45), (.42, .1, .95), .8), glow=NB('C05_NX_Glow').bsdf((.4, .15, .8), .3, 0.0, None, (.42, .1, 1.0), 1.25), glow_dim=NB('C05_NX_GlowDim').bsdf((.16, .06, .32), .35, 0.0, None, (.4, .1, .95), .4),
        sun=NB('C05_NX_Sun').bsdf((.9, .6, .2), .3, 0.0, None, (1.0, .52, .1), 1.2), red=NB('C05_NX_Red').bsdf((.6, .04, .1), .35, 0.0, None, (1.0, .04, .14), .7), void=NB('C05_NX_Void').bsdf((.004, .002, .01), .1, 0.0, None, (.2, .04, .5), .1, coat=1.0),
        glass=NB('C05_NX_Glass').bsdf((.3, .22, .5), .05, 0.0, None, (.3, .12, .8), .2, coat=1.0, transmission=.55, ior=1.3), cloth=mat_cloth('C05_NX_RoyalCloth', (.11, .025, .2)), card=mat_ivory('C05_NX_Card', (.62, .57, .48), .35),
        soil=mat_stone('C05_NX_Dust', (.02, .017, .03), (.075, .063, .095), None, 0, scale=5, crevice=.01, rough=.7), silver=mat_metal('C05_NX_Silver', (.5, .5, .62), .3, .95, .4),
    )


def base(c, M, rx, ry, seed): sheet(f'Gd{seed}', c, M['soil'], rx, ry, seed, .01)


def lean_back(c, start, z, deg):
    """Tilt everything added since `start` away from the camera about its foot line, so a standing ring reads as a ring."""
    from mathutils import Matrix
    bpy.context.view_layer.update(); m = Matrix.Translation((0, 0, z)) @ Matrix.Rotation(-math.radians(deg), 4, 'X') @ Matrix.Translation((0, 0, -z))
    for o in list(c.objects)[start:]: o.matrix_world = m @ o.matrix_world


def dais(prefix, c, M, radii, h=.18, seg=8, sy=1.0, mats=('black', 'dark'), z=0.0, trim=True):
    for j, r in enumerate(radii):
        lathe(f'{prefix}{j}', c, [(0, 0), (r, 0), (r, h), (0, h)], M[mats[j % len(mats)]], seg=seg, smooth=False).location = (0, 0, z + j * h); c.objects[-1].scale = (1, sy, 1)
        if trim: torus(f'{prefix}T{j}', c, r * .985, .03, M['gold'], loc=(0, 0, z + (j + 1) * h), seg=seg, rseg=5); c.objects[-1].scale = (1, sy, 1)
    return z + len(radii) * h


def suit(name, c, mat, kind, s, loc, rot=(PI / 2, 0, 0), depth=.06):
    """Card suits as flat plates: spade, heart, diamond, club-like trefoil."""
    if kind == 'diamond': pts = [(0, -1), (.62, 0), (0, 1), (-.62, 0)]
    else:
        n = 26; pts = [(.9 * math.sin(t) ** 3, (.8 * math.cos(t) - .32 * math.cos(2 * t) - .13 * math.cos(3 * t) - .05 * math.cos(4 * t))) for t in [TAU * k / n for k in range(n)]][::-1]
        if kind == 'spade': pts = [(x, -y) for x, y in pts][::-1]
    plate(name, c, [(x * s, y * s) for x, y in pts], depth, mat, loc, rot, 0)
    if kind == 'spade': plate(name + 'S', c, [(-.28 * s, -1.05 * s), (.28 * s, -1.05 * s), (.07 * s, -.3 * s), (-.07 * s, -.3 * s)], depth, mat, loc, rot, 0)


def card(prefix, c, M, w, h, loc, rot, kind='spade', face='card', mark='glow'):
    """A standing card monument: framed slab with one suit."""
    e = __import__('mathutils').Euler(rot).to_matrix().to_4x4(); e.translation = V(*loc); n = len(c.objects)
    block(prefix + 'F', c, (w, .14, h), M['gold'], (0, 0, h / 2), bevel=.05); block(prefix + 'I', c, (w * .88, .17, h * .92), M[face], (0, 0, h / 2), bevel=.03); suit(prefix + 'M', c, M[mark], kind, w * .3, (0, -.1, h * .52), depth=.05)
    for q in (-1, 1): suit(f'{prefix}m{q}', c, M['gold'], kind, w * .09, (q * w * .32, -.1, h * (.5 - q * .37)), depth=.04)
    bpy.context.view_layer.update()
    for o in list(c.objects)[n:]: o.matrix_world = e @ o.matrix_world


def halo(prefix, c, M, loc, r, n, rot=(PI / 2, 0, 0), mat='gold', long=.45, rad=.05):
    e = __import__('mathutils').Euler(rot).to_matrix(); torus(prefix, c, r, r * .06, M[mat], loc=loc, rot=rot, seg=56)
    for k in range(n): a = TAU * k / n; d = e @ V(math.cos(a), math.sin(a), 0); crystal(f'{prefix}{k}', c, V(*loc) + d * r * 1.03, d, long if k % 2 == 0 else long * .55, rad, M[mat], 4)


# ============================================================================ moving parts (face the camera, centred in the picture)
def parts(M):
    Z = .896
    def P(name, desc): return asset(f'C05_ENV_NEX_PART{name}_001', desc, 'prop512', shadow=False)
    c = P('RING', 'Nexus part: engraved orbital ring with a gap (spins)'); at = (0, 0, Z); torus('R', c, 1.16, .075, M['gold'], a0=.3, arc=TAU - .55, loc=at, rot=(FACE, 0, 0), seg=72, rseg=8); torus('Q', c, .98, .03, M['ivory'], a0=2.2, arc=TAU * .7, loc=at, rot=(FACE, 0, 0), seg=64, rseg=6); R = __import__('mathutils').Euler((FACE, 0, 0)).to_matrix()
    for k in range(10): a = .5 + k * .56; q = V(*at) + R @ V(math.cos(a) * 1.16, math.sin(a) * 1.16, 0); sphere(f'G{k}', c, .085 if k % 3 == 0 else .05, M['glow' if k % 3 == 0 else 'gold'], q, 12, 8)
    c = P('GEAR', 'Nexus part: celestial gear (spins)'); torus('R', c, .95, .13, M['gold_old'], loc=at, rot=(FACE, 0, 0), seg=48, rseg=8); torus('H', c, .3, .09, M['gold'], loc=at, rot=(FACE, 0, 0), seg=28)
    for k in range(12): a = TAU * k / 12; q = V(*at) + R @ V(math.cos(a) * 1.14, math.sin(a) * 1.14, 0); block(f'T{k}', c, (.22, .2, .16), M['gold_old'], q, (R @ __import__('mathutils').Euler((0, 0, a)).to_matrix()).to_euler(), bevel=.03)
    for k in range(4): a = TAU * k / 4; tube(f'S{k}', c, [V(*at) + R @ V(math.cos(a) * r, math.sin(a) * r, 0) for r in (.3, .6, .92)], .055, M['gold_old'])
    sphere('O', c, .16, M['glow'], at, 16, 12)
    c = P('SHARD', 'Nexus part: floating slab of a broken road (bobs)'); rng = random.Random(5001)
    block('A', c, (1.5, .95, .3), M['black'], (0, 0, Z), (.12, -.1, .25), rough=.09, seed=3, sub=3); block('T', c, (1.1, .07, .05), M['gold'], (0, -.12, Z + .17), (.12, -.1, .25), bevel=.01); crystal('C', c, (.25, .1, Z - .1), (.1, 0, -1), .55, .12, M['violet'], 6, rng); crystal('D', c, (-.35, 0, Z - .1), (-.1, 0, -1), .38, .1, M['stone'], 5, rng)
    for k in range(5): rock(f'R{k}', c, M['stone'], (rng.uniform(-1.1, 1.1), rng.uniform(-.5, .4), Z - .45 + rng.uniform(-.2, .2)), (.09, .08, .08), k, .4)
    c = P('ISLET', 'Nexus part: floating ruin islet with two columns (bobs)'); rng = random.Random(5011); o = rock('R', c, M['stone'], (0, 0, 0), (.95, .7, .75), 7, .4, 4, .0); o.scale = (1, 1, -1); o.location = (0, 0, Z - .1); block('T', c, (1.45, 1.0, .12), M['black'], (0, 0, Z - .05), rough=.06, seed=5, sub=3)
    for k, (x, h) in enumerate(((-.42, .75), (.35, .42))): col(f'C{k}', c, M['ivory'], x, .1, h, .1, Z, broken=True, seed=k)
    crystal('V', c, (.05, -.2, Z), (.1, 0, 1), .4, .09, M['violet'], 6, rng); tube('L', c, [V(-.6, -.32, Z + .03), V(0, -.36, Z + .03), V(.6, -.32, Z + .03)], .025, M['gold'])
    c = P('CARD', 'Nexus part: one drifting card of the last hand (tumbles)'); block('F', c, (.95, 1.5, .07), M['gold'], (0, 0, Z), (FACE, 0, 0), bevel=.05); block('I', c, (.82, 1.36, .09), M['card'], (0, 0, Z), (FACE, 0, 0), bevel=.03); suit('S', c, M['red'], 'diamond', .34, V(0, 0, Z) + R @ V(0, 0, .06), (FACE, 0, 0), .03)
    for q in (-1, 1): suit(f's{q}', c, M['dark'], 'spade', .1, V(0, 0, Z) + R @ V(q * .28, -q * .5, .06), (FACE, 0, 0), .03)


# ============================================================================ shared
def shared(M):
    c = asset('C05_ENV_NEX_CRYSTAL_001', 'Nexus: eclipse crystals breaking through marble'); rng = random.Random(5101); base(c, M, 1.6, 1.1, 1); cluster('A', c, (0, .1, 0), M['violet'], rng, 11, 1.9, .6); cluster('B', c, (.95, -.3, 0), M['violet'], rng, 5, .8, .3); litter('L', c, [M['black'], M['gold_old']], rng, 10, .7, 1.5); fx(c, 'pulse', (0, -.1, .9), 2.0); fx(c, 'dust', (0, 0, .8), 1.2)
    c = asset('C05_ENV_NEX_COLUMN_001', 'Nexus: broken gold-banded columns, a capital still hanging in the air'); rng = random.Random(5111); base(c, M, 1.9, 1.2, 2); block('S', c, (3.2, 1.2, .18), M['black'], (0, 0, .09), rough=.03, seed=1)
    for k, (x, h) in enumerate(((-1.15, 2.3), (0, 1.5), (1.1, .9))): col(f'C{k}', c, M['dark' if k == 1 else 'black'], x, .05, h, .24, .18, broken=True, seed=k); torus(f'T{k}', c, .25, .04, M['gold'], loc=(x, .05, .18 + h * .55), seg=24, rseg=6)
    block('F', c, (.65, .65, .24), M['ivory'], (0, .05, 2.45), (.2, .25, .3), rough=.03, seed=4); fx(c, 'glow', (0, 0, 2.1), .9); drum('D', c, M['black'], (.9, -.85, 0), .22, .9, 1.0); fx(c, 'dust', (0, 0, 1.8), 1)
    c = asset('C05_ENV_NEX_LAMP_001', 'Nexus: astral lamps, eclipse orbs in gold claws'); rng = random.Random(5121); base(c, M, 1.3, .8, 3)
    for k, (x, h) in enumerate(((-.55, 1.9), (.55, 1.4))):
        lathe(f'B{k}', c, [(0, 0), (.28, 0), (.2, .15), (.07, .3), (.06, h), (0, h)], M['black'], seg=8, smooth=False).location = (x, 0, 0); sphere(f'O{k}', c, .18, M['glow'], (x, 0, h + .22), 16, 12); fx(c, 'pulse', (x, 0, h + .22), .95)
        for j in range(4): a = TAU * j / 4 + .4; taper_tube(f'C{k}{j}', c, [V(x, 0, h), V(x + math.cos(a) * .26, math.sin(a) * .24, h + .15), V(x + math.cos(a) * .14, math.sin(a) * .13, h + .5)], [.04, .035, .012], M['gold'], 6, j)
    c = asset('C05_ENV_NEX_CONDUIT_001', 'Nexus: torn energy conduit arcing between two couplers'); rng = random.Random(5131); base(c, M, 2.3, .9, 4)
    for s in (-1, 1):
        x = s * 1.45; lathe(f'B{s}', c, [(0, 0), (.5, 0), (.5, .2), (.35, .3), (.28, .9), (.42, 1.0), (.42, 1.15), (0, 1.15)], M['black'], seg=8, smooth=False).location = (x, 0, 0); torus(f'T{s}', c, .33, .05, M['gold'], loc=(x, 0, .62), seg=24); sphere(f'O{s}', c, .2, M['glow'], (x, 0, 1.28), 16, 12); fx(c, 'pulse', (x, 0, 1.28), 1.1); fx(c, 'crackle', (x - s * .3, 0, 1.1), 1)
        tube(f'W{s}', c, [V(x, 0, .95), V(x - s * .5, -.1, 1.0), V(x - s * .95, -.15, .45 + (s > 0) * .25)], .1, M['iron'])
    tube('V', c, [V(-2.2, -.4, .03), V(-.8, -.5, .03), V(.6, -.42, .03), V(2.2, -.5, .03)], .035, M['glow_dim']); fx(c, 'spark', (.45, -.15, .75), 1); litter('L', c, [M['black'], M['iron']], rng, 9, .4, 1.4)
    c = asset('C05_ENV_NEX_STATUE_001', 'Nexus: star builder holding an eclipse'); rng = random.Random(5141); base(c, M, 1.4, 1.1, 5); statue('S', c, M, 0, 0, 2.8, M['ivory'], 6); sphere('E', c, .22, M['void'], (0, -.42, 2.0), 20, 14); torus('Er', c, .29, .035, M['sun'], loc=(0, -.42, 2.0), rot=(PI / 2 - .2, 0, 0), seg=32); halo('H', c, M, (0, .12, 2.75), .42, 12, long=.22, rad=.03); fx(c, 'gold', (0, -.45, 2.0), 1.1)
    c = asset('C05_ENV_NEX_SEAL_001', 'Nexus: engraved star seal, cracked across (flat)', shadow=False); rng = random.Random(5151); lathe('D', c, [(0, 0), (2.1, 0), (2.06, .05), (0, .05)], M['black'], seg=16, smooth=False)
    for k, r in enumerate((1.92, 1.45, .8)): torus(f'R{k}', c, r, .028, M['gold'], a0=.3 + k, arc=TAU * (.93 - k * .05), loc=(0, 0, .055), seg=64, rseg=4, flat=.4)
    star('S', c, 1.38, .42, M['gold_old'], 8, .02, (0, 0, .055)); star('S2', c, .72, .26, M['glow_dim'], 8, .02, (0, 0, .07), (0, 0, PI / 8)); tube('K', c, [V(-1.9, .5, .06), V(-.8, .1, .06), V(.2, .25, .06), V(1.0, -.35, .06), V(1.95, -.3, .06)], .03, M['glow'], 2); fx(c, 'glow', (.1, .2, .06), 1.4); fx(c, 'dust', (0, 0, .1), 1.4)
    c = asset('C05_ENV_NEX_RUBBLE_001', 'Nexus: fallen marble and gold trim (flat)'); rng = random.Random(5161); base(c, M, 2.0, 1.1, 6); litter('L', c, [M['black'], M['stone'], M['ivory'], M['gold_old']], rng, 24, .2, 1.8, (.1, .28), .62); cluster('V', c, (.6, .1, 0), M['violet'], rng, 4, .4, .2)
    c = asset('C05_ENV_NEX_FISSURE_001', 'Nexus: void fissure in the floor (flat)', shadow=False); rng = random.Random(5171); base(c, M, 2.3, .95, 7)
    pts = [(-2.0, .05), (-1.3, .22), (-.6, .1), (.1, .3), (.9, .12), (2.05, .02), (1.2, -.18), (.5, -.08), (-.2, -.25), (-.9, -.12), (-1.5, -.1)]; plate('G', c, [(x * 1.04, y * 1.35) for x, y in pts][::-1], .02, M['glow'], (0, 0, .025), (0, 0, 0), 0); plate('V', c, pts[::-1], .03, M['void'], (0, 0, .035), (0, 0, 0), 0)
    fx(c, 'pulse', (-.5, 0, .05), 1.6); fx(c, 'pulse', (.8, 0, .05), 1.3); fx(c, 'wisp', (0, 0, .1), 1.8); litter('L', c, [M['black']], rng, 8, .9, 2.1, (.08, .2), .4)


# ============================================================================ 5-1 shattered gateway
def gateway(M):
    c = asset('C05_ENV_NEX_GATEWAY_001', 'Stage 5-1: colossal ring gate, a third of it blown away and hanging'); rng = random.Random(5201); base(c, M, 2.7, 1.3, 11); z = dais('D', c, M, (2.4, 2.05), .18, 10, .5); R = 1.75; cz = 2.0; n0 = len(c.objects)
    for k in range(20):
        a = -PI / 2 + TAU * (k + .5) / 20
        if k in (12, 13, 14, 15): continue
        off = .22 if k in (11, 16) else 0; block(f'S{k}', c, (.5, .75, TAU * R / 20 * 1.02), M['black' if k % 2 else 'dark'], (math.cos(a) * (R + off), 0, cz + math.sin(a) * (R + off)), (0, -a, 0), rough=.03, seed=k); block(f'G{k}', c, (.12, .8, TAU * R / 20 * .6), M['gold'], (math.cos(a) * (R + off - .22), 0, cz + math.sin(a) * (R + off - .22)), (0, -a, 0), bevel=.02)
    for k, (x, y) in enumerate(((-2.15, 3.15), (-1.65, 3.75), (-2.5, 2.35))): block(f'F{k}', c, (.48, .7, .5), M['black'], (x, 0, y), (.3 * k, .5 + k, .4), rough=.05, seed=30 + k); fx(c, 'glow', (x, -.2, y), .6)
    o = sphere('V', c, 1.3, M['void'], (0, .05, cz), 32, 20); o.scale = (1, .06, 1); torus('E', c, 1.33, .05, M['glow'], loc=(0, 0, cz), rot=(PI / 2, 0, 0), seg=56); fx(c, 'portal', (0, -.1, cz), 1.5); fx(c, 'energy', (0, -.1, cz), 1.7); fx(c, 'crackle', (-1.3, -.1, 3.2), 1.3); lean_back(c, n0, z, 34); fx(c, 'dust', (0, -.4, 1), 1.6)
    c = asset('C05_ENV_NEX_PORTAL_001', 'Stage 5-1: small unstable portal in a bent frame'); rng = random.Random(5211); base(c, M, 1.6, 1.0, 12); dais('D', c, M, (1.35, 1.05), .15, 8, .7); n0 = len(c.objects)
    for s in (-1, 1): taper_tube(f'H{s}', c, [V(s * .95, .1, .25), V(s * 1.15, .05, 1.2), V(s * .85, 0, 2.2), V(s * .25, 0, 2.75 if s < 0 else 2.5)], [.24, .2, .16, .05], M['gold_old' if s > 0 else 'gold'], 10, s + 3); cluster(f'C{s}', c, (s * 1.1, -.25, .2), M['violet'], rng, 4, .6, .2)
    o = sphere('V', c, .78, M['void'], (0, .05, 1.4), 28, 18); o.scale = (.85, .08, 1.15); torus('E', c, .78, .05, M['glow'], loc=(0, 0, 1.4), rot=(PI / 2, 0, 0), seg=44); c.objects[-1].scale = (.87, 1.17, 1); fx(c, 'portal', (0, -.1, 1.4), .95); fx(c, 'energy', (0, -.1, 1.4), 1.2); fx(c, 'crackle', (.3, -.1, 2.3), 1); lean_back(c, n0, .3, 30)
    c = asset('C05_ENV_NEX_PYLON_001', 'Stage 5-1: gate anchor pylon, its star still turning'); rng = random.Random(5221); base(c, M, 1.5, 1.1, 13); z = dais('D', c, M, (1.25, .95), .18, 6); lathe('T', c, [(0, 0), (.6, 0), (.42, .4), (.3, 2.2), (.42, 2.4), (0, 2.4)], M['black'], seg=6, smooth=False).location = (0, 0, z)
    for k in range(6): a = TAU * k / 6; tube(f'L{k}', c, [V(math.cos(a) * .56, math.sin(a) * .56, z + .05), V(math.cos(a) * .4, math.sin(a) * .4, z + .5), V(math.cos(a) * .31, math.sin(a) * .31, z + 2.2)], .028, M['gold'])
    for zz in (.9, 1.5): torus(f'R{zz}', c, .45, .04, M['glow_dim'], loc=(0, 0, z + zz), seg=24, rseg=6)
    sphere('O', c, .24, M['glow'], (0, 0, 3.2), 18, 12); fx(c, 'part_RING', (0, 0, 3.2), .62); fx(c, 'pulse', (0, 0, 3.2), 1.4)
    c = asset('C05_ENV_NEX_STAIRS_001', 'Stage 5-1: a stairway that ends in empty air'); rng = random.Random(5231); base(c, M, 2.0, 1.3, 14)
    for k in range(6): block(f'S{k}', c, (.42, 1.4, .2 + k * .28), M['black' if k % 2 else 'dark'], (-1.55 + k * .42, 0, .1 + k * .14), rough=.02, seed=k); block(f'G{k}', c, (.06, 1.42, .05), M['gold'], (-1.74 + k * .42, 0, .2 + k * .28), bevel=.01)
    for k in range(3): block(f'F{k}', c, (.42, 1.1 - k * .2, .2), M['black'], (1.15 + k * .42, 0, 1.75 + k * .34), (.1 * k, .12 * k, .08 * k), rough=.04, seed=9 + k); fx(c, 'glow', (1.15 + k * .42, 0, 1.6 + k * .34), .6)
    fx(c, 'dust', (1.4, 0, 1.5), 1.3); cluster('V', c, (.4, -.85, 0), M['violet'], rng, 5, .6, .3)
    c = asset('C05_ENV_BASE_101', 'Stage 5-1 finish: the last gate still standing, its doorway alight'); rng = random.Random(5241); base(c, M, 2.9, 2.0, 15); z = dais('D', c, M, (2.6, 2.2, 1.85), .17, 10, .75)
    for s in (-1, 1): block(f'P{s}', c, (.85, 1.0, 2.5), M['black'], (s * 1.35, .1, z + 1.25), rough=.03, seed=s + 2, sub=3); block(f'Pc{s}', c, (1.1, 1.25, .25), M['gold'], (s * 1.35, .1, z + 2.6), bevel=.05); block(f'Pi{s}', c, (.3, .06, 1.7), M['glow_dim'], (s * 1.35, -.42, z + 1.2), bevel=.02); lathe(f'Sp{s}', c, [(0, 0), (.5, 0), (.12, .8), (0, 1.3)], M['ivory'], seg=6, smooth=False).location = (s * 1.35, .1, z + 2.72); fx(c, 'glow', (s * 1.35, -.45, z + 1.2), 1.0)
    arch('A', c, M['gold'], 2.0, 2.5, (0, .1, z), 0, .7, .28, 11, (), 3, piers=False); o = sphere('V', c, .95, M['void'], (0, .1, z + 1.35), 28, 18); o.scale = (.92, .08, 1.3); torus('E', c, .95, .05, M['glow'], loc=(0, .05, z + 1.35), rot=(PI / 2, 0, 0), seg=48); c.objects[-1].scale = (.94, 1.32, 1); fx(c, 'portal', (0, -.1, z + 1.35), 1.2); fx(c, 'energy', (0, -.1, z + 1.35), 1.3); star('K', c, .42, .14, M['gold'], 8, .07, (0, -.25, z + 2.75), (PI / 2, 0, 0)); fx(c, 'part_SHARD', (-2.3, 0, 3.6), .45); fx(c, 'part_SHARD', (2.3, 0, 3.2), .38)


# ============================================================================ 5-2 astral civilization
def starcity(M):
    c = asset('C05_ENV_NEX_HOUSE_001', 'Stage 5-2: star builder dwelling, half of it floated off its footing'); rng = random.Random(5301); base(c, M, 2.2, 1.6, 21); z = dais('D', c, M, (1.9, 1.65), .15, 8, .85)
    lathe('W', c, [(0, 0), (1.25, 0), (1.2, 1.2), (1.35, 1.3), (1.35, 1.42), (0, 1.42)], M['ivory'], seg=8, smooth=False).location = (0, 0, z); torus('T', c, 1.3, .05, M['gold'], loc=(0, 0, z + 1.38), seg=8, rseg=6)
    for k in range(5): a = -PI / 2 + (k - 2) * PI / 4; block(f'N{k}', c, (.32, .06, .6), M['sun' if k in (1, 3) else 'dark'], (math.cos(a) * 1.16, math.sin(a) * 1.16, z + .72), (0, 0, a + PI / 2), bevel=.02)
    for k in (1, 3): a = -PI / 2 + (k - 2) * PI / 4; fx(c, 'flicker', (math.cos(a) * 1.25, math.sin(a) * 1.25, z + .72), .8)
    lathe('Rf', c, [(0, 0), (1.3, 0), (1.1, .3), (.5, .75), (.1, 1.3), (0, 1.35)], M['black'], seg=8, smooth=False).location = (.25, 0, z + 1.85); c.objects[-1].rotation_euler = (.06, .14, .2); torus('Rr', c, 1.26, .05, M['gold'], loc=(.25, 0, z + 1.87), rot=(.06, .14, .2), seg=8, rseg=6)
    for k in range(5): block(f'F{k}', c, (.26, .2, .18), M['ivory'], (rng.uniform(-1.2, 1.2), rng.uniform(-1.1, .2), z + 1.65), (k, k * .5, k), rough=.03, seed=k)
    fx(c, 'glow', (.1, -.6, z + 1.65), 1.3); fx(c, 'dust', (0, -.5, z + 1.6), 1.3); sphere('O', c, .12, M['glow'], (.42, 0, z + 3.2), 12, 8)
    c = asset('C05_ENV_NEX_TOWER_001', 'Stage 5-2: needle tower broken in three, its pieces still in line'); rng = random.Random(5311); base(c, M, 1.7, 1.3, 22); z = dais('D', c, M, (1.45, 1.15), .18, 8)
    for k, (h0, h1, r0, r1, dx) in enumerate(((0, 1.35, .7, .55, 0), (1.6, 2.5, .54, .42, .14), (2.8, 3.5, .4, .16, -.1))): lathe(f'S{k}', c, [(0, 0), (r0, 0), (r1, h1 - h0), (0, h1 - h0)], M['black' if k % 2 == 0 else 'dark'], seg=8, smooth=False).location = (dx, 0, z + h0); c.objects[-1].rotation_euler = (0, dx * .7, k * .2); torus(f'T{k}', c, r0 * 1.02, .045, M['gold'], loc=(dx, 0, z + h0 + .08), seg=8, rseg=6); fx(c, 'glow', (dx, -.3, z + h0 - .1), .9 if k else .3)
    for k in range(3): block(f'W{k}', c, (.13, .05, .4), M['sun'], (.0 + (k - 1) * .3, -.62 + abs(k - 1) * .1, z + .75), (0, 0, (k - 1) * .5), bevel=.01)
    fx(c, 'flicker', (0, -.65, z + .75), .9); fx(c, 'crackle', (.1, -.2, z + 2.6), .9)
    c = asset('C05_ENV_NEX_LIGHTWELL_001', 'Stage 5-2: plaza light well, starlight rising out of the floor'); rng = random.Random(5321); z = dais('D', c, M, (1.85, 1.55), .16, 12, .9); torus('R', c, 1.0, .13, M['ivory'], loc=(0, 0, z + .08), seg=12, rseg=8); lathe('W', c, [(0, 0), (.9, 0)], M['glow'], seg=32, cap=False).location = (0, 0, z + .06)
    for k in range(4): a = TAU * k / 4 + PI / 4; taper_tube(f'P{k}', c, [V(math.cos(a) * 1.25, math.sin(a) * 1.1, z), V(math.cos(a) * 1.35, math.sin(a) * 1.2, z + .9), V(math.cos(a) * .85, math.sin(a) * .75, z + 1.6)], [.13, .1, .03], M['gold'], 8, k)
    sphere('S', c, .28, M['sun'], (0, 0, z + 1.5), 20, 14); fx(c, 'gold', (0, -.05, z + 1.5), 1.8); fx(c, 'portal', (0, 0, z + .1), .8); fx(c, 'wisp', (0, 0, z + .3), 1.3); fx(c, 'energy', (0, 0, z + 1.5), 1.1)
    c = asset('C05_ENV_NEX_ROADWRECK_001', 'Stage 5-2: broken star barge beside a lifted road slab'); rng = random.Random(5331); base(c, M, 2.4, 1.4, 23); bm = bmesh.new(); rows = []
    for i in range(11): t = i / 10 * 2 - 1; w = .6 * (1 - abs(t) ** 2.4); rows.append([bm.verts.new((t * 1.7, w * math.cos(a), .12 + .35 * t * t + .6 * (1 + math.sin(a)))) for a in [PI + PI * j / 8 for j in range(9)]])
    for A, B in zip(rows, rows[1:]):
        for j in range(8): bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    h = _ns['obj']('Hull', c, bm, M['ivory'], True, [('SOLIDIFY', dict(thickness=.08))]); h.rotation_euler = (.35, .1, .2); tube('Kl', c, [V(-1.65, -.4, .75), V(-.5, -.15, .3), V(.6, .05, .28), V(1.7, .3, .85)], .06, M['gold']); lathe('En', c, [(0, 0), (.22, 0), (.28, .3), (.2, .36), (0, .2)], M['iron'], seg=14).location = (.1, .0, .55)
    taper_tube('Ms', c, [V(0, 0, .5), V(.15, 0, 1.4), V(.5, -.1, 2.1)], [.07, .055, .03], M['gold'], 8, 1); plate('Sl', c, [(0, 0), (.9, .25), (.7, 1.2), (.1, 1.45)], .02, M['cloth'], (.15, -.05, .65), (PI / 2, -.2, 0), 0); block('Rd', c, (1.1, .9, .2), M['black'], (1.55, -.8, .45), (.25, -.4, .3), rough=.05, seed=4, sub=2); fx(c, 'glow', (1.5, -.8, .2), 1.0); fx(c, 'flicker', (.1, -.2, .7), .9); fx(c, 'spark', (.1, -.2, .9), .9)
    c = asset('C05_ENV_BASE_102', 'Stage 5-2 finish: the star forum, a floating crown roof over its columns'); rng = random.Random(5341); base(c, M, 2.9, 2.1, 24); z = dais('D', c, M, (2.6, 2.25, 1.9), .17, 12, .85); lathe('C', c, [(0, 0), (.55, 0), (.4, .4), (.5, .55), (0, .55)], M['gold'], seg=12, smooth=False).location = (0, 0, z); sphere('S', c, .42, M['sun'], (0, 0, z + 1.1), 24, 16); fx(c, 'gold', (0, -.1, z + 1.1), 2.2); fx(c, 'beacon', (0, -.1, z + 1.1), .7)
    for k in range(9): a = TAU * k / 9 - PI / 2 + PI / 9; col(f'P{k}', c, M['ivory' if k % 2 else 'black'], math.cos(a) * 1.65, math.sin(a) * 1.4, 1.75, .15, z, seed=k)
    torus('R', c, 1.68, .17, M['black'], loc=(0, 0, z + 2.1), seg=12, rseg=8); c.objects[-1].scale = (1, .86, 1); torus('Rg', c, 1.82, .05, M['gold'], loc=(0, 0, z + 2.2), seg=48); c.objects[-1].scale = (1, .86, 1)
    for k in range(9): a = TAU * k / 9 - PI / 2; crystal(f'X{k}', c, (math.cos(a) * 1.62, math.sin(a) * 1.4, z + 2.3), (math.cos(a) * .3, math.sin(a) * .25, 1), 1.05 if k % 3 == 0 else .6, .12, M['gold' if k % 3 else 'ivory'], 5)
    fx(c, 'dust', (0, 0, z + 1.6), 2); fx(c, 'part_SHARD', (-2.6, .2, 3.3), .42); fx(c, 'part_ISLET', (2.5, .3, 3.5), .42)


# ============================================================================ 5-3 fractured observatory
def rings(M):
    c = asset('C05_ENV_NEX_ORBITAL_001', 'Stage 5-3: great orbital mechanism, outer ring cracked open'); rng = random.Random(5401); base(c, M, 2.4, 1.7, 31); z = dais('D', c, M, (2.1, 1.7), .18, 12, .85); lathe('P', c, [(0, 0), (.6, 0), (.35, .5), (.3, 1.0), (.45, 1.15), (0, 1.15)], M['black'], seg=10, smooth=False).location = (0, 0, z)
    torus('A', c, 1.75, .12, M['gold'], a0=.9, arc=TAU * .8, loc=(0, 0, 2.1), rot=(.35, .15, 0), seg=64); torus('B', c, 1.35, .08, M['ivory'], loc=(0, 0, 2.1), rot=(1.2, .3, .3), seg=56)
    for k in range(9): a = .9 + k * .56; block(f'N{k}', c, (.16, .3, .3), M['gold_old'], (math.cos(a) * 1.75, math.sin(a) * 1.75 * math.cos(.35), 2.1 + math.sin(a) * 1.75 * math.sin(.35) - math.cos(a) * .26), (.35, .15, a), bevel=.03)
    sphere('S', c, .5, M['void'], (0, 0, 2.1), 26, 18); torus('Sr', c, .55, .05, M['sun'], loc=(0, 0, 2.1), rot=(PI / 2 - .5, 0, 0), seg=40); fx(c, 'gold', (0, -.1, 2.1), 2.4); fx(c, 'part_RING', (0, 0, 2.1), .78); fx(c, 'crackle', (1.5, -.6, 2.2), 1.2); fx(c, 'energy', (0, 0, 2.1), 1.4)
    c = asset('C05_ENV_NEX_MECHANISM_001', 'Stage 5-3: exposed star clockwork, one gear still running'); rng = random.Random(5411); base(c, M, 2.1, 1.4, 32); block('B', c, (3.4, 1.7, .3), M['black'], (0, 0, .15), rough=.03, seed=1, sub=3); block('T', c, (3.44, 1.74, .05), M['gold'], (0, 0, .27), bevel=.01); block('F', c, (3.0, .3, 1.9), M['dark'], (0, .6, 1.2), rough=.04, seed=2, sub=3); block('Ft', c, (3.2, .42, .16), M['gold_old'], (0, .6, 2.2), bevel=.04)
    for k, (x, zz, r) in enumerate(((.95, 1.0, .42), (-.1, .8, .3))):
        torus(f'G{k}', c, r, .07, M['gold_old'], loc=(x, .38, zz), rot=(PI / 2, 0, 0), seg=36); sphere(f'H{k}', c, .1, M['gold'], (x, .34, zz), 12, 8)
        for j in range(10): a = TAU * j / 10; block(f'T{k}{j}', c, (.12, .1, .1), M['gold_old'], (x + math.cos(a) * (r + .1), .38, zz + math.sin(a) * (r + .1)), (0, -a, 0), bevel=.02)
        for j in range(3): a = PI * j / 3; tube(f'Sp{k}{j}', c, [V(x + math.cos(a) * r, .38, zz + math.sin(a) * r), V(x - math.cos(a) * r, .38, zz - math.sin(a) * r)], .03, M['gold_old'])
    fx(c, 'part_GEAR', (-.95, .3, 1.35), .56); fx(c, 'spark', (-.35, .2, 1.1), 1); cluster('V', c, (1.3, -.5, .25), M['violet'], rng, 5, .7, .3); fx(c, 'pulse', (1.3, -.5, .7), 1.1); tube('P', c, [V(-1.4, -.5, .3), V(-.6, -.6, .55), V(.4, -.55, .4), V(1.0, -.5, .3)], .06, M['iron'])
    c = asset('C05_ENV_NEX_STARLENS_001', 'Stage 5-3: star lens cracked by what it saw'); rng = random.Random(5421); base(c, M, 1.9, 1.3, 33); z = dais('D', c, M, (1.6, 1.3), .16, 8, .8)
    for s in (-1, 1): taper_tube(f'Y{s}', c, [V(s * .5, .1, z), V(s * 1.25, .05, z + .6), V(s * 1.3, 0, z + 1.6)], [.18, .15, .1], M['gold_old'], 9, s + 2)
    o = lathe('L', c, [(0, -.1), (.8, -.06), (1.05, 0), (.8, .06), (0, .1)], M['glass'], seg=40); o.location = (0, 0, z + 1.6); o.rotation_euler = (PI / 2 - .35, 0, 0); torus('R', c, 1.12, .1, M['gold'], loc=(0, 0, z + 1.6), rot=(PI / 2 - .35, 0, 0), seg=56)
    for k in range(6): a = TAU * k / 6 + .3; tube(f'K{k}', c, [V(.1, -.12, z + 1.6), V(.1 + math.cos(a) * .5, -.12 - math.sin(a) * .17, z + 1.6 + math.sin(a) * .46), V(.1 + math.cos(a + .2) * .92, -.12 - math.sin(a + .2) * .31, z + 1.6 + math.sin(a + .2) * .86)], .012, M['glow'], 2)
    fx(c, 'pulse', (0, -.2, z + 1.6), 2.2); fx(c, 'glint', (.3, -.3, z + 1.9), 1.4); fx(c, 'dust', (0, -.3, z + 1.2), 1.3)
    c = asset('C05_ENV_NEX_MOONS_001', 'Stage 5-3: model moons knocked from their tracks'); rng = random.Random(5431); base(c, M, 2.2, 1.4, 34); torus('T', c, 1.6, .05, M['gold'], a0=.2, arc=4.6, loc=(0, 0, .12), seg=56); c.objects[-1].scale = (1, .65, 1)
    for k, (x, y, r, m) in enumerate(((-.8, .2, .62, 'stone'), (.75, .35, .42, 'ivory'), (1.25, -.45, .25, 'dark'), (-.1, -.65, .2, 'gold'))): sphere(f'M{k}', c, r, M[m], (x, y, r * .95), 28, 20); torus(f'R{k}', c, r * 1.25, .03, M['gold'], a0=k, arc=TAU * .75, loc=(x, y, r * .95), rot=(.5, .3 * k, 0), seg=40)
    cluster('V', c, (-.7, -.3, .8), M['violet'], rng, 4, .4, .2); fx(c, 'pulse', (-.7, -.4, 1.0), .9); fx(c, 'dust', (0, 0, .8), 1.5)
    c = asset('C05_ENV_BASE_103', 'Stage 5-3 finish: the fractured observatory, sphere dome open on a dying star'); rng = random.Random(5441); base(c, M, 2.9, 2.1, 35); z = dais('D', c, M, (2.6, 2.2), .18, 12, .85); lathe('W', c, [(0, 0), (1.6, 0), (1.55, .9), (1.75, 1.0), (1.75, 1.15), (0, 1.15)], M['black'], seg=12, smooth=False).location = (0, 0, z); torus('Wt', c, 1.75, .05, M['gold'], loc=(0, 0, z + 1.12), seg=48)
    dome('G', c, M['dark'], 1.6, (0, 0, z + 1.15), 1.5, 40, arc=TAU * .62, a0=-.35, thick=.1); ribs('R', c, M['gold'], 1.61, 1.51, (0, 0, z + 1.15), 8, .05, -.35, TAU * .62); sphere('S', c, .5, M['sun'], (0, -.2, z + 1.75), 26, 18); fx(c, 'beacon', (0, -.3, z + 1.75), 1.3); fx(c, 'part_RING', (0, -.2, z + 1.75), .66)
    for k in range(5): a = -PI / 2 + (k - 2) * .5; block(f'N{k}', c, (.24, .06, .5), M['glow'], (math.cos(a) * 1.59, math.sin(a) * 1.59, z + .5), (0, 0, a + PI / 2), bevel=.02)
    fx(c, 'part_SHARD', (-2.2, .2, 3.6), .4); fx(c, 'crackle', (.8, -.8, z + 1.6), 1.2); fx(c, 'dust', (0, -.4, z + 1.8), 1.7); steps('St', c, M['stone'], 1.0, 1, 2, -2.0, .14, .22)


# ============================================================================ 5-4 heart of the nexus
def heart(M):
    c = asset('C05_ENV_NEX_REACTOR_001', 'Stage 5-4: eclipse reactor, vessel split and venting violet light'); rng = random.Random(5501); base(c, M, 2.3, 1.7, 41); z = dais('D', c, M, (2.0, 1.7), .18, 10, .9); lathe('B', c, [(0, 0), (1.15, 0), (1.2, .25), (.95, .45), (0, .45)], M['iron'], seg=16, smooth=False).location = (0, 0, z)
    lathe('G', c, [(.75, 0), (.95, .5), (.95, 1.1), (.75, 1.6)], M['glass'], seg=32, cap=False, arc=TAU * .82, a0=-.6).location = (0, 0, z + .42); sphere('C', c, .55, M['glow'], (0, 0, z + 1.2), 24, 18); lathe('T', c, [(0, 0), (.85, 0), (1.0, .18), (.6, .45), (.2, .7), (0, .75)], M['black'], seg=16, smooth=False).location = (0, 0, z + 2.0)
    for k in range(6): a = TAU * k / 6 + .2; taper_tube(f'R{k}', c, [V(math.cos(a) * 1.3, math.sin(a) * 1.2, z), V(math.cos(a) * 1.25, math.sin(a) * 1.15, z + 1.2), V(math.cos(a) * .85, math.sin(a) * .8, z + 2.15)], [.12, .09, .08], M['gold'], 8, k)
    for k in range(3): a = -PI / 2 + (k - 1) * 1.0; tube(f'P{k}', c, [V(math.cos(a) * 1.1, math.sin(a) * 1.05, z + .2), V(math.cos(a) * 1.7, math.sin(a) * 1.5, z + .15), V(math.cos(a) * 2.3, math.sin(a) * 1.9, .12)], .1, M['iron'])
    fx(c, 'portal', (0, -.2, z + 1.2), 1.1); fx(c, 'crackle', (.4, -.5, z + 1.4), 1.6); fx(c, 'steam', (.6, -.4, z + 1.8), 1); fx(c, 'energy', (0, -.2, z + 1.2), 1.5); fx(c, 'alarm', (0, -.95, z + 2.15), .8)
    c = asset('C05_ENV_NEX_COIL_001', 'Stage 5-4: twin overload coils throwing sparks'); rng = random.Random(5511); base(c, M, 1.9, 1.1, 42); block('B', c, (3.0, 1.1, .25), M['black'], (0, 0, .12), rough=.02, seed=1)
    for s in (-1, 1):
        x = s * .8; lathe(f'S{s}', c, [(0, 0), (.36, 0), (.22, .3), (.2, 1.5), (0, 1.5)], M['iron'], seg=12).location = (x, 0, .25)
        for k in range(6): torus(f'C{s}{k}', c, .34 - k * .018, .07, M['gold_old' if k % 2 else 'gold'], loc=(x, 0, .6 + k * .19), seg=26, rseg=7)
        sphere(f'O{s}', c, .26, M['glow'], (x, 0, 1.95), 18, 12); fx(c, 'pulse', (x, 0, 1.95), 1.5); fx(c, 'crackle', (x * .5, 0, 2.0), 1.3)
    tube('W', c, [V(-1.4, -.3, .25), V(-1.8, -.5, .1), V(-2.1, -.7, .05)], .05, M['iron'])
    c = asset('C05_ENV_NEX_TURBINE_001', 'Stage 5-4: star turbine grinding against its broken housing'); rng = random.Random(5521); base(c, M, 2.2, 1.3, 43); block('B', c, (3.4, 1.5, .3), M['black'], (0, 0, .15), rough=.03, seed=1, sub=3); torus('H', c, 1.2, .2, M['dark'], a0=.6, arc=TAU * .82, loc=(0, .2, 1.6), rot=(PI / 2 - .2, 0, 0), seg=44); torus('Hg', c, 1.36, .05, M['gold'], a0=.6, arc=TAU * .82, loc=(0, .08, 1.62), rot=(PI / 2 - .2, 0, 0), seg=44)
    for s in (-1, 1): block(f'L{s}', c, (.4, .8, 1.0), M['iron'], (s * 1.2, .2, .7), (0, s * .2, 0), bevel=.05)
    fx(c, 'part_GEAR', (0, .05, 1.65), .78); fx(c, 'pulse', (0, 0, 1.65), 1.4); fx(c, 'spark', (.9, -.1, 2.2), 1.2); fx(c, 'steam', (-.9, .1, 2.2), 1); litter('L', c, [M['iron'], M['black']], rng, 9, 1.2, 2.1, (.1, .24), .55)
    c = asset('C05_ENV_NEX_REGULATOR_001', 'Stage 5-4: regulator desk and pressure columns, every dial in the red'); rng = random.Random(5531); base(c, M, 2.0, 1.2, 44); block('B', c, (3.2, 1.4, .2), M['black'], (0, 0, .1), rough=.02, seed=1); block('D', c, (1.9, .6, .8), M['iron'], (-.45, -.2, .6), bevel=.06); block('T', c, (1.85, .55, .07), M['gold_old'], (-.45, -.28, 1.04), (.35, 0, 0), bevel=.01)
    for k in range(4): lathe(f'G{k}', c, [(0, 0), (.16, 0), (.16, .05), (0, .05)], M['red' if k != 2 else 'sun'], seg=18); o = c.objects[-1]; o.location = (-1.1 + k * .43, -.52, .72); o.rotation_euler = (PI / 2, 0, 0); torus(f'Gr{k}', c, .18, .025, M['gold'], loc=(-1.1 + k * .43, -.55, .72), rot=(PI / 2, 0, 0), seg=20, rseg=5)
    for k in range(3): h = 1.5 + k * .3; lathe(f'P{k}', c, [(0, 0), (.2, 0), (.2, h), (0, h)], M['glass'], seg=18).location = (.75 + k * .32, .3 - k * .05, .2); lathe(f'Pi{k}', c, [(0, 0), (.12, 0), (.12, h * .8), (0, h * .8)], M['glow'], seg=14).location = (.75 + k * .32, .3 - k * .05, .22); lathe(f'Pc{k}', c, [(0, 0), (.24, 0), (.1, .2), (0, .22)], M['gold'], seg=14).location = (.75 + k * .32, .3 - k * .05, .2 + h); fx(c, 'tankbubble', (.75 + k * .32, .1, .9), .9)
    fx(c, 'alarm', (-.45, -.55, .72), 1.4); fx(c, 'pulse', (1.05, .1, 1.1), 1.6); fx(c, 'steam', (1.4, .2, 2.4), .9)
    c = asset('C05_ENV_BASE_104', 'Stage 5-4 finish: the heart vessel, the Nexus core straining in its cage'); rng = random.Random(5541); base(c, M, 2.9, 2.1, 45); z = dais('D', c, M, (2.65, 2.3, 1.95), .17, 10, .85); lathe('B', c, [(0, 0), (1.3, 0), (1.1, .35), (.6, .55), (0, .55)], M['iron'], seg=10, smooth=False).location = (0, 0, z); sphere('C', c, .78, M['glow'], (0, 0, z + 1.5), 30, 22); cluster('V', c, (0, 0, z + 2.0), M['violet'], rng, 7, .9, .3)
    for k in range(8): a = TAU * k / 8 + PI / 8; taper_tube(f'R{k}', c, [V(math.cos(a) * 1.75, math.sin(a) * 1.5, z), V(math.cos(a) * 1.5, math.sin(a) * 1.35, z + 1.3), V(math.cos(a) * .85, math.sin(a) * .8, z + 2.5), V(math.cos(a) * .4, math.sin(a) * .4, z + 3.0)], [.2, .15, .11, .04], M['gold' if k % 2 else 'black'], 9, k)
    torus('H', c, 1.45, .09, M['gold'], loc=(0, 0, z + 1.5), seg=48); fx(c, 'beacon', (0, -.2, z + 1.5), .9); fx(c, 'portal', (0, -.2, z + 1.5), 1.5); fx(c, 'crackle', (-.8, -.6, z + 1.8), 1.6); fx(c, 'crackle', (.9, -.5, z + 1.2), 1.6); fx(c, 'energy', (0, -.2, z + 1.5), 1.8); fx(c, 'steam', (1.2, -.4, z + 1.0), 1.2); steps('St', c, M['stone'], 1.1, 1, 3, -2.0, .13, .2)


# ============================================================================ 5-5 the Joker's final throne
def court(M):
    c = asset('C05_ENV_NEX_THRONE_001', 'Stage 5-5: the final throne, high card back under a broken sun'); rng = random.Random(5601); base(c, M, 2.6, 1.9, 51); z = dais('D', c, M, (2.3, 1.95, 1.6), .2, 8, .85); block('S', c, (1.25, .95, .55), M['black'], (0, .05, z + .27), bevel=.05); block('C', c, (1.0, .75, .12), M['cloth'], (0, -.02, z + .6), rough=.03, seed=2)
    card('B', c, M, 1.35, 2.5, (0, .55, z + .1), (-.06, 0, 0), 'spade', 'black', 'glow')
    for s in (-1, 1): block(f'A{s}', c, (.24, .9, .6), M['gold'], (s * .72, 0, z + .75), bevel=.05); suit(f'As{s}', c, M['glow'], 'diamond', .13, (s * .72, -.47, z + .8)); card(f'W{s}', c, M, .8, 1.9, (s * 1.15, .6, z + .05), (-.06, s * .3, 0), 'heart' if s > 0 else 'diamond', 'card', 'red'); fx(c, 'glow', (s * .72, -.5, z + .8), .6)
    halo('H', c, M, (0, .75, z + 2.35), 1.05, 16, long=.6, rad=.065); fx(c, 'gold', (0, .5, z + 2.4), 2.0); fx(c, 'pulse', (0, .2, z + 1.5), 2.0); fx(c, 'dust', (0, 0, z + 1.6), 1.8)
    c = asset('C05_ENV_NEX_CROWN_001', 'Stage 5-5: colossal crown broken in two on the court floor'); rng = random.Random(5611); base(c, M, 2.3, 1.6, 52); dais('D', c, M, (2.0,), .14, 10, .8)
    for q, (a0, arc, dx, t) in enumerate(((.35, 3.3, -.2, .12), (4.0, 2.1, .35, -.2))):
        torus(f'R{q}', c, 1.2, .13, M['gold'], a0=a0, arc=arc, loc=(dx, 0, .45), rot=(0, t, 0), seg=48, rseg=9)
        for k in range(int(arc / .5)): a = a0 + .25 + k * .5; b = V(dx + math.cos(a) * 1.2, math.sin(a) * 1.2, .5 - math.cos(a) * math.tan(t) * 1.2); tall = k % 2 == 0; crystal(f'P{q}{k}', c, b, (math.cos(a) * .25 + t * .5, math.sin(a) * .25, 1), 1.25 if tall else .7, .14, M['gold'], 5, rng); sphere(f'G{q}{k}', c, .1, M['glow' if tall else 'red'], b + V(math.cos(a) * .1, math.sin(a) * .1 - .06, .16), 12, 8)
    cluster('V', c, (0, .1, .1), M['violet'], rng, 7, 1.1, .4); fx(c, 'pulse', (0, 0, .7), 2.2); fx(c, 'glint', (-1.1, -.6, 1.3), 1.3); fx(c, 'glint', (1.2, -.4, 1.1), 1.2)
    c = asset('C05_ENV_NEX_CARDS_001', 'Stage 5-5: a dealt hand of five card monuments'); rng = random.Random(5621); base(c, M, 2.4, 1.1, 53); block('B', c, (4.0, 1.0, .2), M['black'], (0, 0, .1), rough=.02, seed=1); block('T', c, (4.04, 1.04, .04), M['gold'], (0, 0, .17), bevel=.01)
    for k, (kind, face, mark) in enumerate((('diamond', 'card', 'red'), ('spade', 'black', 'glow'), ('heart', 'card', 'red'), ('spade', 'card', 'dark'), ('diamond', 'black', 'sun'))): card(f'C{k}', c, M, .82, 1.55 + (.25 if k == 2 else 0), (-1.55 + k * .78, .1 + abs(k - 2) * .05, .2), (-.12, (k - 2) * .09, (2 - k) * .08), kind, face, mark); fx(c, 'glow', (-1.55 + k * .78, -.1, 1.1), .6)
    fx(c, 'dust', (0, 0, 1.6), 1.8)
    c = asset('C05_ENV_NEX_ARCHON_001', 'Stage 5-5: Card Archon obelisk, four suits around an eclipse'); rng = random.Random(5631); base(c, M, 1.7, 1.3, 54); z = dais('D', c, M, (1.45, 1.15), .18, 4); lathe('O', c, [(0, 0), (.65, 0), (.55, .25), (.4, 2.3), (0, 2.75)], M['black'], seg=4, smooth=False).location = (0, 0, z); c.objects[-1].rotation_euler = (0, 0, PI / 4)
    for k, kind in enumerate(('spade', 'heart', 'diamond')): suit(f'S{k}', c, M[('glow', 'red', 'sun')[k]], kind, .19 - k * .02, (0, -.46 + k * .05, z + .6 + k * .58), (PI / 2 - .05, 0, 0), .08)
    sphere('E', c, .24, M['void'], (0, 0, z + 3.05), 20, 14); fx(c, 'part_RING', (0, 0, z + 3.05), .58); fx(c, 'gold', (0, -.1, z + 3.05), 1.4)
    for s in (-1, 1): tube(f'C{s}', c, [V(s * .95, -.2, z), V(s * .85, -.2, z + .8), V(s * .4, -.15, z + 1.7)], .04, M['gold'])
    c = asset('C05_ENV_NEX_ENGINE_001', 'Stage 5-5: court orrery engine feeding the throne'); rng = random.Random(5641); base(c, M, 2.1, 1.5, 55); z = dais('D', c, M, (1.8, 1.5), .16, 12, .9); lathe('P', c, [(0, 0), (.7, 0), (.5, .35), (.3, .8), (.5, 1.0), (0, 1.0)], M['dark'], seg=12, smooth=False).location = (0, 0, z); sphere('S', c, .4, M['void'], (0, 0, z + 1.5), 24, 16); torus('Sr', c, .45, .045, M['sun'], loc=(0, 0, z + 1.5), rot=(PI / 2 - .5, 0, 0), seg=40)
    for k in range(4): a = TAU * k / 4 + .5; taper_tube(f'A{k}', c, [V(math.cos(a) * 1.3, math.sin(a) * 1.15, z), V(math.cos(a) * 1.5, math.sin(a) * 1.3, z + .9), V(math.cos(a) * 1.05, math.sin(a) * .95, z + 1.7)], [.12, .09, .03], M['gold'], 8, k); sphere(f'O{k}', c, .13, M['glow'], (math.cos(a) * 1.05, math.sin(a) * .95, z + 1.75), 12, 8); fx(c, 'glow', (math.cos(a) * 1.05, math.sin(a) * .95, z + 1.75), .6)
    fx(c, 'part_GEAR', (0, 0, z + 1.5), .5); fx(c, 'part_RING', (0, 0, z + 1.5), .84); fx(c, 'gold', (0, -.1, z + 1.5), 1.6); fx(c, 'energy', (0, 0, z + 1.5), 1.4)
    c = asset('C05_ENV_NEX_STANDARD_001', "Stage 5-5: the last court's standards"); rng = random.Random(5651); base(c, M, 1.6, .8, 56)
    for s in (-1, 1): x = s * .72; block(f'F{s}', c, (.5, .5, .22), M['black'], (x, 0, .11), bevel=.04); tube(f'P{s}', c, [V(x, 0, .2), V(x, 0, 2.9)], .05, M['gold']); tube(f'X{s}', c, [V(x - .42, -.04, 2.6), V(x + .42, -.04, 2.6)], .04, M['gold']); plate(f'B{s}', c, [(-.36, 0), (.36, 0), (.36, -1.5), (.12, -1.8), (0, -1.55), (-.12, -1.8), (-.36, -1.5)], .03, M['cloth'], (x, -.07, 2.58), (PI / 2 - .04, 0, 0), 0); suit(f'S{s}', c, M['gold'], 'spade' if s < 0 else 'diamond', .2, (x, -.12, 1.8)); sphere(f'O{s}', c, .1, M['glow'], (x, 0, 3.0), 12, 8); fx(c, 'glow', (x, 0, 3.0), .7)
    c = asset('C05_ENV_BASE_105', "Stage 5-5 finish: the Joker's final court, a split crown over a doorway of cards"); rng = random.Random(5661); base(c, M, 3.0, 2.1, 57); z = dais('D', c, M, (2.7, 2.35, 2.0), .18, 8, .82); lathe('H', c, [(0, 0), (1.45, 0), (1.35, .3), (1.2, 1.5), (1.45, 1.7), (1.45, 1.9), (0, 1.9)], M['black'], seg=8, smooth=False).location = (0, .1, z); c.objects[-1].rotation_euler = (0, 0, PI / 8); torus('Hg', c, 1.45, .07, M['gold'], loc=(0, .1, z + 1.85), rot=(0, 0, PI / 8), seg=8, rseg=6)
    for k in range(9): a = TAU * k / 9 - PI / 2; tall = k % 3 == 0; shift = .16 if math.cos(a) > .1 else -.08; crystal(f'C{k}', c, (math.cos(a) * 1.15 + shift, .1 + math.sin(a) * 1.0, z + 1.85 + (.18 if shift > 0 else 0)), (math.cos(a) * .25, math.sin(a) * .2, 1), 1.5 if tall else .95, .15, M['gold'], 5, rng); sphere(f'J{k}', c, .11, M['glow' if tall else 'red'], (math.cos(a) * 1.22 + shift, .05 + math.sin(a) * 1.08, z + 2.1), 12, 8)
    sphere('E', c, .5, M['void'], (0, .1, z + 2.8), 26, 18); torus('Er', c, .58, .06, M['sun'], loc=(0, .05, z + 2.8), rot=(PI / 2 - .5, 0, 0), seg=44); fx(c, 'part_RING', (0, .1, z + 2.8), .8); fx(c, 'beacon', (0, 0, z + 2.8), 1.1)
    for s in (-1, 1): card(f'Cd{s}', c, M, .95, 1.85, (s * .72, -1.3, z - .05), (-.08, s * .13, s * .12), 'spade' if s < 0 else 'heart', 'card', 'dark' if s < 0 else 'red'); card(f'Ce{s}', c, M, .85, 1.6, (s * 1.65, -.85, z - .2), (-.08, s * .22, s * .4), 'diamond', 'black', 'sun'); fx(c, 'part_CARD', (s * 2.45, 0, 3.0 + s * .25), .34)
    block('Dk', c, (.62, .1, 1.3), M['glow'], (0, -1.2, z + .65), bevel=.02); fx(c, 'portal', (0, -1.25, z + .7), .7); fx(c, 'dust', (0, -.5, z + 1.6), 2); fx(c, 'crackle', (.3, 0, z + 2.3), 1.2); steps('St', c, M['stone'], 1.0, 1, 2, -2.05, .14, .2)


def main():
    start(); M = materials()
    parts(M); shared(M); gateway(M); starcity(M); rings(M); heart(M); court(M)
    finish(5, 'NEX', sway={})


if __name__ == '__main__': main()
