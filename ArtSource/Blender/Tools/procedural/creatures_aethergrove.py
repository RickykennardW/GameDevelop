"""Chapter 3 creatures, the Verdant Aethergrove: what the corrupted celestial forest grew (user, 2026-12-11). See creature_kit.py.

Thornling (basic)         a walking seed pod split by one violet maw, leaf crown, three root legs
BriarMantis (fast)        a bark mantis with scythe arms and a long thorned abdomen
SamaraWraith (floating)   a hanging seed heart under two great winged samaras, trailing roots
RingbarkWarden (shielded) a stump guardian carrying a slab of its own tree rings
RootmaulBehemoth (heavy)  a root-woven boar-bear with branch antlers and crystal tusks
ElderbloomAncient (elite) a ruined stone gate walking on roots, a dead tree and one burning flower in its arch
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from creature_kit import *   # noqa: F401,F403

LOOK = dict(key=(1.0, .95, .82), rim=(.35, 1.0, .55), rim2=(.6, .32, 1.0), fill=(.5, .7, .45), sky=(.03, .05, .03))


def mats():
    return dict(
        bark=hide('Grove_Bark', (.008, .007, .007), (.05, .038, .027), 7, .9, bump=1.0, cells=7),
        wood=hide('Grove_Root', (.013, .01, .009), (.07, .05, .033), 9, .8, bump=.9, rim=(.2, .5, .15), rim_s=.12),
        moss=hide('Grove_Moss', (.01, .03, .008), (.055, .14, .025), 16, .95, bump=1.0),
        leaf=hide('Grove_Leaf', (.01, .05, .015), (.04, .2, .05), 8, .5, bump=.4, rim=(.2, 1.0, .35), rim_s=.35),
        chitin=hide('Grove_Chitin', (.008, .025, .014), (.03, .12, .05), 5, .3, bump=.4, vein=(.05, .9, .15), vein_s=1.1, vein_w=.02, vein_scale=4, coat=.5),
        stone=hide('Grove_Stone', (.05, .055, .05), (.2, .2, .17), 4, .9, bump=.9, cells=4.5),
        wing=glass('Grove_Wing', (.03, .12, .04), (.12, .55, .16), .45, .4, .3),
        petal=hide('Grove_Petal', (.09, .02, .16), (.3, .07, .45), 8, .5, rim=(.7, .25, 1.0), rim_s=.7),
        gold=metal('Grove_Gold', (.45, .3, .1), .45), thorn=hide('Grove_Thorn', (.1, .075, .045), (.36, .28, .17), 9, .5),
        green=glow('Grove_Green', (.05, .85, .1), 1.25), violet=glow('Grove_Violet', (.24, .02, .95), 1.4), crystal=glass('Grove_Crystal', (.14, .03, .3), (.42, .08, .95), .9, .1, .45),
        amber=glow('Grove_Amber', (1.0, .4, .03), 1.3), dark=hide('Grove_Dark', (.002, .003, .002), (.01, .008, .012), 5, .7))


def leaf(c, j, M, base, tip, width, mat='leaf', up=(0, 0, 1), fold=.25):
    """Pointed leaf blade with a raised spine."""
    a, b = V(*base), V(*tip); t = (b - a); s = t.cross(V(*up)).normalized() * width; n = s.cross(t).normalized() * width * fold
    rim = lambda q: [a, a + t * .3 + s * q + n, a + t * .65 + s * .7 * q + n * .8, b]
    c.web(j, [a, a + t * .3, a + t * .65, b], rim(1), M[mat], rows=2, n=8, thick=.012); c.web(j, [a, a + t * .3, a + t * .65, b], rim(-1), M[mat], rows=2, n=8, thick=.012)


def thorns(c, j, M, pts, size, seed=1, mat='thorn'):
    rng = random.Random(seed)
    for p, d in pts: d = V(*d).normalized(); c.horn(j, [p, V(*p) + d * size * .6, V(*p) + d * size + V(rng.uniform(-.2, .2), 0, .2) * size], size * .17, M[mat], seg=6, n=5)


def branch(c, j, M, at, axis, size, seed=1, gens=3, mat='wood', tips=None, r=.16):
    rng = random.Random(seed)

    def grow(p, d, l, w, g):
        q = p + d * l; c.sweep(j, [p, p.lerp(q, .5) + V(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.4, 1)) * l * .14, q], [w, w * .68], M[mat], seg=7, n=6)
        if g:
            for k in range(2): grow(q, (d + V(rng.uniform(-.95, .95), rng.uniform(-.8, .8), rng.uniform(-.25, .55))).normalized(), l * .72, w * .66, g - 1)
        elif tips and rng.random() < .8: leaf(c, j, M, q, q + (d + V(rng.uniform(-.6, .6), rng.uniform(-.6, .6), -.1)) * l * .8, l * .28, tips)
    grow(V(*at), V(*axis).normalized(), size, size * r, gens - 1)


def thornling(c):
    M = mats(); c.joint('body', (0, 0, .42)); c.joint('crown', (0, .02, .86), 'body')
    pod = lambda v: V(v.x * (1 - .22 * v.z), v.y * (1 - .22 * v.z), v.z)
    c.blob('body', (0, .03, .56), (.31, .3, .37), M['bark'], rough=.1, shape=pod); c.blob('body', (0, -.12, .56), (.15, .17, .27), M['dark'])
    for k in range(7):                                                             # husk ribs, open at the front around the maw
        a = .62 + (TAU - 1.24) * k / 6 - PI / 2; c.sweep('body', [(math.cos(a) * r, .03 + math.sin(a) * r, z) for r, z in ((.12, .18), (.33, .42), (.32, .68), (.15, .95))], [.04, .07, .065, .03], M['wood'], seg=8)
    c.blob('body', (0, -.255, .55), (.07, .05, .21), M['violet'])                   # the split maw, lit from within, fringed with thorns
    for k in range(5):
        for s in (-1, 1): z = .36 + k * .095; c.horn('body', [(.16 * s, -.2, z), (.1 * s, -.31, z + .01), (.025 * s, -.3, z - .015)], .026, M['thorn'], seg=6)
    for k in range(7): a = TAU * k / 7 + .2; c.joint(f'lf{k}', (0, .02, .88), 'crown'); leaf(c, f'lf{k}', M, (math.cos(a) * .08, .02 + math.sin(a) * .08, .86), (math.cos(a) * .4, .02 + math.sin(a) * .4, 1.08 + .1 * (k % 2)), .09, 'petal' if k % 3 == 0 else 'leaf'); c.sways.append((f'lf{k}', 0, .16, k / 7, 1))
    for k in range(3): c.horn('crown', [(0, .02, .88), (.05 * (k - 1), .05, 1.08), (.14 * (k - 1), .02, 1.24 - .05 * abs(k - 1))], .03, M['wood']); c.ball('crown', (.14 * (k - 1), .02, 1.25 - .05 * abs(k - 1)), .03, M['green'])
    for k, (x, y) in enumerate(((-.3, -.14), (.3, -.14), (0, .34))):
        n = c.joint(f'leg{k}', (x * .6, y * .6, .34), 'body'); kn = c.joint(f'kn{k}', (x * 1.35, y * 1.35, .34), n)
        c.sweep(n, [(x * .5, y * .5, .3), (x, y, .42), (x * 1.35, y * 1.35, .34)], [.075, .065, .055], M['wood'], rough=.05); c.sweep(kn, [(x * 1.35, y * 1.35, .35), (x * 1.5, y * 1.5, .14), (x * 1.6, y * 1.6 - .03, .02)], [.055, .05, .035], M['wood'], rough=.04)
        for q in (-.5, 0, .5): d = V(x, y, 0).normalized(); d = Matrix.Rotation(q * 1.6, 3, 'Z') @ d; c.horn(kn, [(x * 1.6, y * 1.6 - .03, .03), V(x * 1.6, y * 1.6 - .03, .03) + d * .09, V(x * 1.6, y * 1.6 - .03, .0) + d * .17], .026, M['wood'], seg=6)
        c.legs.append((n, kn, k / 3, .45, .3))
    c.blob('body', (.12, .2, .82), (.17, .13, .06), M['moss'], rough=.3); c.blob('body', (-.22, .14, .62), (.09, .12, .1), M['moss'], rough=.3, seed=3)
    c.bob = .05; c.lean = .05; c.stride_roll = .07; c.ortho = 2.0; c.death = 'topple'; c.fall = .9; c.portrait = ((0, 0, .6), 12, 1.6, -.45); c.icon = ((-.02, -.1, .66), 10, 1.0, -.3)


def briar_mantis(c):
    M = mats(); c.joint('body', (0, 0, .62)); c.joint('neck', (0, -.3, .7), 'body'); c.joint('head', (0, -.62, 1.04), 'neck'); c.joint('tail', (0, .22, .64), 'body')
    c.sweep('body', [(0, -.36, .68), (0, -.1, .64), (0, .26, .64)], [.1, .15, .12], M['chitin'], seg=12); c.sweep('neck', [(0, -.28, .68), (0, -.46, .84), (0, -.6, 1.02)], [.1, .08, .06], M['chitin'], seg=12)
    c.sweep('tail', [(0, .2, .64), (0, .55, .62), (0, .9, .74), (0, 1.18, .98)], [.12, .19, .14, .03], M['chitin'], seg=14, ribs=7, rib=.14)
    thorns(c, 'tail', M, [((0, .4 + .15 * k, .82 + .05 * k), (0, .5, 1)) for k in range(5)], .16)
    for s in (-1, 1):
        c.web('tail', [(.06 * s, .12, .76), (.1 * s, .4, .84), (.06 * s, .7, .84)], [(.3 * s, .34, .92), (.46 * s, .78, 1.0), (.24 * s, 1.24, 1.06)], M['wing'], ragged=.15, n=18); leaf(c, 'tail', M, (.06 * s, .05, .78), (.28 * s, .92, 1.06), .13)
    # triangular skull, compound slits, feelers
    c.blob('head', (0, -.68, 1.08), (.16, .13, .11), M['bark'], rough=.1, shape=lambda v: V(v.x * (1 + .55 * v.z), v.y, v.z)); c.horn('head', [(0, -.74, 1.04), (0, -.86, .97), (0, -.9, .88)], .05, M['thorn'])
    for s in (-1, 1):
        c.eye('head', (.14 * s, -.74, 1.13), .055, M['violet'], M['dark'], yaw=.6 * s, slant=.65); c.horn('head', [(.08 * s, -.7, 1.17), (.24 * s, -.62, 1.42), (.2 * s, -.36, 1.58)], .018, M['wood'], seg=6); c.horn('head', [(.14 * s, -.64, 1.14), (.26 * s, -.56, 1.22), (.34 * s, -.46, 1.22)], .035, M['thorn'])
        # scythe arms
        n = c.joint(f'arm{s}', (.1 * s, -.4, .78), 'neck'); e = c.joint(f'sc{s}', (.4 * s, -.62, 1.0), n)
        c.sweep(n, [(.08 * s, -.4, .78), (.28 * s, -.46, .84), (.4 * s, -.62, 1.02)], [.055, .06, .05], M['wood']); c.sweep(e, [(.4 * s, -.62, 1.02), (.42 * s, -.86, .9), (.36 * s, -1.0, .66)], [.06, .07, .05], M['bark'], rough=.04)
        c.web(e, [(.4 * s, -.64, 1.0), (.42 * s, -.9, .86), (.36 * s, -1.0, .64), (.3 * s, -.94, .34)], [(.4 * s, -.62, .94), (.41 * s, -.76, .74), (.34 * s, -.84, .58), (.3 * s, -.94, .33)], M['thorn'], thick=.03, rows=2)
        thorns(c, e, M, [((.4 * s, -.72 - .06 * k, .86 - .08 * k), (0, .7, -.5)) for k in range(4)], .1); c.sways += [(n, 0, .2, .25 * (s > 0), 1), (e, 0, .3, .5 * (s > 0), 1)]
        for k, y in enumerate((-.14, .18)):
            q = c.joint(f'leg{s}{k}', (.1 * s, y, .64), 'body'); kn = c.joint(f'kn{s}{k}', (.46 * s, y * 2, .86), q); z = y * 3.1
            c.sweep(q, [(.08 * s, y, .64), (.3 * s, y * 1.6, .84), (.46 * s, y * 2, .86)], [.055, .045, .035], M['chitin'], seg=8); c.horn(kn, [(.46 * s, y * 2, .87), (.6 * s, y * 2.6, .42), (.64 * s, z, 0)], .04, M['wood']); c.legs.append((q, None, (k + (s > 0)) % 2 * .5, .5, .7))
    c.blob('body', (0, .0, .77), (.1, .16, .04), M['moss'], rough=.3)
    c.sways.append(('tail', 2, .12, 0, 1)); c.bob = .07; c.lean = .04; c.ortho = 2.9; c.death = 'crumple'; c.portrait = ((-.1, 0, .78), 12, 2.05, -.65); c.icon = ((-.4, -.5, 1.0), 8, 1.05, -.6)


def samara_wraith(c):
    M = mats(); z = .98; c.float = .6; c.joint('body', (0, 0, z)); c.joint('heart', (0, 0, z), 'body')
    c.blob('heart', (0, -.02, z), (.2, .19, .27), M['bark'], rough=.14, shape=lambda v: V(v.x * (1 + .25 * v.z), v.y * (1 + .25 * v.z), v.z)); c.blob('heart', (0, -.15, z + .02), (.085, .08, .15), M['amber'])
    for s in (-1, 1): c.sweep('heart', [(.03 * s, -.2, z - .2), (.12 * s, -.23, z), (.03 * s, -.18, z + .22)], [.03, .045, .03], M['wood']); c.sweep('heart', [(.16 * s, -.08, z - .16), (.23 * s, -.1, z + .04), (.1 * s, -.06, z + .26)], [.035, .05, .03], M['wood'])
    for k in range(3): c.horn('body', [(0, 0, z + .24), (.05 * (k - 1), .03, z + .42), (.15 * (k - 1), .05, z + .55 - .05 * abs(k - 1))], .035, M['wood']); c.ball('body', (.15 * (k - 1), .05, z + .56 - .05 * abs(k - 1)), .028, M['green'])
    for s in (-1, 1):                                                              # two maple-seed wings, ribbed like leaves
        n = c.joint(f'wing{s}', (.12 * s, .04, z + .12), 'body', (0, .1 * s, 0)); top = [(.1 * s, .04, z + .16), (.42 * s, .04, z + .5), (.82 * s, .08, z + .56), (1.06 * s, .12, z + .36)]; low = [(.1 * s, .04, z + .06), (.34 * s, .1, z + .1), (.66 * s, .14, z + .08), (1.02 * s, .14, z + .2)]
        c.sweep(n, top, [.05, .04, .028, .012], M['wood'], seg=8); c.web(n, top, low, M['wing'], rows=8, n=24, sag=.05, normal=(0, 1, 0), ragged=.1)
        for k in range(6): t = .14 + k * .15; a, b = spline(top, 20)[int(t * 20)], spline(low, 20)[min(20, int(t * 20) + 2)]; c.sweep(n, [a, V(*a).lerp(V(*b), .5) + V(0, -.02, 0), b], [.012, .004], M['leaf'], seg=5)
        c.sways.append((n, 1, .42 * s, 0, 2)); c.sways.append((n, 2, .14 * s, .2, 1))
    rng = random.Random(5)
    for k in range(7):
        a = TAU * k / 7 + .3; r = .1; l = rng.uniform(.45, .68); n = c.joint(f'rt{k}', (math.cos(a) * r, math.sin(a) * r, z - .2), 'body')
        c.sweep(n, [(math.cos(a) * r, math.sin(a) * r, z - .16), (math.cos(a) * r * 2, math.sin(a) * r * 2, z - .34), (math.cos(a + .6) * r * 1.7, math.sin(a + .6) * r * 1.7, z - .2 - l * .7), (math.cos(a + .3) * r * 2.3, math.sin(a + .3) * r * 2.3, z - .2 - l)], [.035, .026, .016, .004], M['wood'], seg=7); c.sways += [(n, 0, .3, k / 7, 1), (n, 1, .2, k / 4, 1)]
        if k % 2: c.ball(n, (math.cos(a + .6) * r * 1.7, math.sin(a + .6) * r * 1.7, z - .2 - l * .7), .022, M['green'])
    c.bob = .07; c.lean = .14; c.side = .9; c.ortho = 2.7; c.death = 'drop'; c.portrait = ((0, 0, z), 6, 2.15, -.35); c.icon = ((-.02, 0, z + .06), 6, 1.1, -.25)


def ringbark_warden(c):
    M = mats(); c.joint('body', (0, 0, .5)); c.joint('head', (0, -.08, 1.12), 'body'); c.joint('shield', (.34, -.3, .74), 'body'); c.joint('arm', (-.3, 0, 1.0), 'body'); c.joint('fist', (-.5, -.04, .64), 'arm')
    c.lathe('body', [(.04, .36), (.24, .38), (.27, .52), (.25, .74), (.31, 1.0), (.3, 1.1), (.24, 1.09), (.2, 1.04), (.02, 1.02)], M['bark'], seg=14, smooth=False, scale=(1, .86, 1))
    for k in range(9): a = TAU * k / 9; c.horn('body', [(math.cos(a) * .27, math.sin(a) * .24, .98), (math.cos(a) * .32, math.sin(a) * .28, 1.16), (math.cos(a) * .31, math.sin(a) * .27, 1.26 + .1 * (k * 37 % 5) / 5)], .075, M['bark'], seg=6)   # broken crown of the stump
    c.blob('body', (.1, .18, .98), (.2, .12, .13), M['moss'], rough=.3, seed=2); c.blob('body', (-.12, -.16, .6), (.13, .07, .16), M['moss'], rough=.3, seed=7)
    for k in range(4): z = .58 + .1 * k; c.sweep('body', [(-.24, -.12, z), (0, -.27, z - .06), (.24, -.12, z + .02)], [.02, .03, .02], M['wood'], seg=7)
    # a carved mask face in the trunk, hollow and lit
    c.prism('head', [(-.17, 1.16), (.17, 1.16), (.14, .92), (.06, .8), (-.06, .8), (-.14, .92)], .07, M['wood'], loc=(0, -.28, 0))
    for s in (-1, 1): c.eye('head', (.075 * s, -.315, 1.04), .036, M['green'], M['dark'], yaw=0, slant=.5); c.horn('head', [(.14 * s, -.26, 1.12), (.3 * s, -.28, 1.26), (.32 * s, -.22, 1.46)], .04, M['wood'])
    c.block('head', (.1, .03, .018), M['green'], (0, -.32, .88), bevel=.004)
    # shield: a slab cut from a giant trunk: bark rim, pale growth rings, a glowing heart crack
    sx, sy, sz = .38, -.52, .6; R = .44; rx = (PI / 2, 0, 0)
    c.lathe('shield', [(.0, .05), (R * .9, .05), (R * .92, .065), (R * 1.04, .06), (R * 1.08, 0), (R * 1.02, -.05), (0, -.05)], M['bark'], loc=(sx, sy, sz), rot=rx, seg=15, smooth=False); c.lathe('shield', [(0, .058), (R * .9, .052), (R * .9, .03)], M['thorn'], loc=(sx, sy, sz), rot=rx, seg=30)
    for k in range(5): c.ring('shield', (sx + .02, sy - .058, sz - .01), .07 + .075 * k, .011, M['wood'], rot=rx, seg=30)
    c.sweep('shield', [(sx + .02, sy - .065, sz), (sx + .1, sy - .07, sz + .13), (sx + .08, sy - .07, sz + .24), (sx + .2, sy - .06, sz + .37)], [.03, .022, .02, .006], M['green'], seg=6); c.sweep('shield', [(sx + .02, sy - .065, sz), (sx - .12, sy - .07, sz - .08), (sx - .16, sy - .07, sz - .22)], [.028, .018, .005], M['green'], seg=6)
    c.blob('shield', (sx - .26, sy - .03, sz + .34), (.13, .06, .07), M['moss'], rough=.3); c.sweep('shield', [(.24, -.05, 1.0), (.42, -.2, .86), (.34, -.46, .7)], [.1, .085, .07], M['wood'], rough=.05)
    c.sweep('arm', [(-.22, 0, 1.0), (-.46, .02, .88), (-.5, -.04, .64)], [.11, .1, .085], M['wood'], rough=.05); c.sweep('fist', [(-.5, -.04, .66), (-.52, -.14, .44), (-.5, -.2, .34)], [.09, .13, .11], M['bark'], rough=.06); thorns(c, 'fist', M, [((-.6, -.16 - .04 * k, .5 - .08 * k), (-1, -.3, .1)) for k in range(3)], .16)
    for s in (-1, 1):
        n = c.joint(f'leg{s}', (.15 * s, .02, .46), 'body'); c.sweep(n, [(.13 * s, .02, .5), (.19 * s, .0, .26), (.2 * s, -.03, .05)], [.12, .1, .11], M['wood'], rough=.05); c.legs.append((n, None, 0 if s < 0 else .5, .4, .4))
        for q in range(4): a = -PI / 2 + (q - 1.5) * .8; c.horn(n, [(.2 * s, -.03, .07), (.2 * s + math.cos(a) * .15, -.03 + math.sin(a) * .15, .05), (.2 * s + math.cos(a) * .26, -.03 + math.sin(a) * .26, .0)], .045, M['wood'], seg=6)
    c.sways = [('arm', 0, .3, 0, 1), ('fist', 0, .15, .1, 1), ('shield', 0, .06, .3, 1)]
    c.bob = .03; c.lean = .05; c.stride_roll = .06; c.ortho = 2.5; c.death = 'topple'; c.fall = 1.05; c.portrait = ((0, 0, .78), 16, 2.0, .1); c.icon = ((-.03, -.1, 1.05), 14, 1.05, .1)


def rootmaul_behemoth(c):
    M = mats(); c.joint('body', (0, 0, .7)); c.joint('head', (0, -.55, .74), 'body')
    c.blob('body', (0, -.12, .88), (.5, .52, .45), M['bark'], rough=.14, seed=4); c.blob('body', (0, .42, .74), (.38, .42, .34), M['bark'], rough=.14, seed=2)
    rng = random.Random(8)
    for k in range(15):                                                            # woven roots over shoulders and flanks
        s = -1 if k % 2 else 1; y0 = -.5 + (k // 2) * .16; w = rng.uniform(.8, 1.05); c.sweep('body', [(.08 * s, y0, 1.28 - abs(y0 + .1) * .35), (.46 * s * w, y0 + .05, 1.04 - abs(y0) * .25), (.5 * s * w, y0 + .14, .7), (.3 * s, y0 + .2, .46)], [.045, .07, .06, .03], M['wood'], seg=8, rough=.04)
    c.blob('body', (.05, .02, 1.22), (.34, .42, .13), M['moss'], rough=.35, seed=3); c.blob('body', (-.05, .5, 1.0), (.26, .28, .1), M['moss'], rough=.35, seed=9)
    for k, (x, y, h, r) in enumerate(((.0, -.16, .46, .085), (-.2, .04, .34, .065), (.2, .1, .36, .07), (.02, .34, .3, .06), (-.12, .5, .2, .045))): c.spike('body', V(x, y, 1.16 - y * .18), (x * 1.6, .35, 1), h, r, M['crystal'], 6, k)
    c.sweep('body', [(0, .78, .8), (0, 1.0, .74), (.06, 1.16, .52)], [.08, .05, .012], M['wood'])
    # head low and forward: wedge skull, crystal tusks, branch antlers
    c.sweep('head', [(0, -.44, .82), (0, -.7, .76), (0, -.98, .6), (0, -1.08, .54)], [.25, .23, .14, .1], M['bark'], seg=12, flat=.95, rough=.05); c.sweep('head', [(0, -.62, .58), (0, -.84, .5), (0, -1.0, .47)], [.15, .12, .07], M['wood'], seg=10, flat=.6); c.blob('head', (0, -.72, .97), (.17, .18, .07), M['moss'], rough=.3)
    for s in (-1, 1):
        c.eye('head', (.15 * s, -.9, .79), .045, M['violet'], M['dark'], yaw=.55 * s, slant=.6); c.ball('head', (.05 * s, -1.15, .57), .028, M['dark'])
        c.add(sweep(c.name('tusk'), c.coll, [(.14 * s, -.88, .54), (.32 * s, -1.04, .5), (.36 * s, -1.2, .68), (.28 * s, -1.22, .88)], [.07, .06, .045, .006], M['crystal'], seg=7), 'head')
        branch(c, 'head', M, (.15 * s, -.56, .98), (.75 * s, -.12, .9), .36, seed=31 + s, gens=4, tips='leaf', r=.15)
        for k, (y, b) in enumerate(((-.3, .5), (.5, .38))):
            n = c.joint(f'leg{s}{k}', (.34 * s, y, b + .14), 'body'); kn = c.joint(f'kn{s}{k}', (.42 * s, y - .02, .32), n)
            c.sweep(n, [(.3 * s, y, .72), (.42 * s, y + .03, .5), (.42 * s, y - .02, .3)], [.2 - .04 * k, .16, .12], M['bark'], seg=12, rough=.05); c.sweep(kn, [(.42 * s, y - .02, .33), (.42 * s, y - .05, .14), (.42 * s, y - .1, .05)], [.12, .12, .13], M['wood'], seg=11, rough=.05)
            for q in (-1, 0, 1): c.horn(kn, [(.42 * s + q * .07, y - .18, .07), (.42 * s + q * .09, y - .28, .05), (.42 * s + q * .1, y - .35, 0)], .04, M['thorn'], seg=6)
            c.legs.append((n, kn, (k + (s > 0)) % 2 * .5, .42, .4))
    c.sways = [('head', 0, .1, 0, 1), ('head', 2, .08, .25, 1)]; c.bob = .045; c.lean = .02; c.stride_roll = .04; c.ortho = 3.2; c.death = 'topple'; c.fall = .85
    c.portrait = ((-.2, 0, .82), 12, 2.5, -.65); c.icon = ((-.5, -.5, .88), 8, 1.5, -.6)


def elderbloom_ancient(c):
    M = mats(); c.joint('body', (0, 0, .6)); c.joint('flower', (0, -.05, 1.12), 'body'); c.joint('crown', (0, .05, 1.78), 'body'); rng = random.Random(2)
    # the gate: two eroded pillars and a cracked lintel held together by roots
    for s in (-1, 1):
        for k in range(3): c.block('body', (.34 - .02 * k, .36, .34), M['stone'], (.46 * s + rng.uniform(-.02, .02), 0, .58 + .35 * k), (rng.uniform(-.04, .04), rng.uniform(-.05, .05), rng.uniform(-.12, .12)), rough=.05, seed=k * 3 + s)
        c.sweep('body', [(.36 * s, -.16, .42), (.64 * s, -.2, .78), (.42 * s, -.22, 1.12), (.58 * s, -.16, 1.5), (.3 * s, -.1, 1.74)], [.07, .06, .055, .05, .035], M['wood'], seg=9, rough=.05); c.sweep('body', [(.6 * s, .14, .44), (.4 * s, .22, .9), (.62 * s, .2, 1.3), (.4 * s, .1, 1.7)], [.07, .06, .05, .04], M['wood'], seg=9, rough=.05)
        c.ring('body', (.46 * s, 0, 1.14), .2, .018, M['gold']); c.blob('body', (.48 * s, -.06, 1.44), (.2, .2, .07), M['moss'], rough=.35, seed=s + 4)
    c.block('body', (.62, .42, .28), M['stone'], (-.33, 0, 1.6), (.02, .07, 0), rough=.06, seed=11); c.block('body', (.62, .42, .28), M['stone'], (.34, 0, 1.61), (-.02, -.09, .03), rough=.06, seed=14); c.blob('body', (0, .02, 1.76), (.5, .22, .07), M['moss'], rough=.35)
    c.star('body', (0, -.24, 1.6), .11, .045, M['green'], 4, .04)
    c.blob('body', (0, .06, .56), (.5, .24, .2), M['wood'], rough=.25, seed=5); c.web('body', [(-.3, .12, .6), (-.32, .12, 1.0), (-.3, .12, 1.46)], [(.3, .12, .6), (.32, .12, 1.0), (.3, .12, 1.46)], M['dark'], rows=4)
    # the flower that replaced the gate's star
    for ring, (n, r, h, mt) in enumerate(((8, .34, .1, 'petal'), (6, .22, .17, 'petal'))):
        for k in range(n): a = TAU * k / n + ring * .4; leaf(c, 'flower', M, (math.cos(a) * .05, -.1, 1.12 + math.sin(a) * .05), (math.cos(a) * r, -.1 - h * 1.3, 1.12 + math.sin(a) * r), .1 - .02 * ring, mt, up=(0, 1, 0))
    c.ball('flower', (0, -.2, 1.12), .09, M['amber'])
    for k in range(7): a = TAU * k / 7; c.horn('flower', [(0, -.2, 1.12), (math.cos(a) * .08, -.32, 1.12 + math.sin(a) * .08), (math.cos(a) * .13, -.38, 1.12 + math.sin(a) * .13)], .012, M['amber'], seg=5)
    # dead tree and floating seeds
    for x, ax, sz, sd in ((-.28, (-.6, 0, 1), .42, 3), (.1, (.1, .1, 1), .5, 6), (.34, (.75, .1, .9), .4, 12)): branch(c, 'crown', M, (x, .04, 1.72), ax, sz, seed=sd, gens=4, tips='leaf', r=.15)
    for s in (-1, 1):                                                              # vine arms ending in thorn hands
        n = c.joint(f'arm{s}', (.62 * s, 0, 1.4), 'body'); c.sweep(n, [(.56 * s, 0, 1.44), (.86 * s, -.04, 1.24), (.92 * s, -.18, .86), (.86 * s, -.32, .62)], [.1, .09, .08, .07], M['wood'], seg=10, rough=.05); c.sways.append((n, 0, .22, 0 if s < 0 else .5, 1))
        for q in range(4): c.horn(n, [(.86 * s, -.32, .64), ((.78 + .06 * q) * s, -.44, .5), ((.76 + .07 * q) * s, -.42, .36)], .035, M['thorn'], seg=6)
    for k in range(8):
        a = TAU * k / 8 + .39; x, y = math.cos(a), math.sin(a); n = c.joint(f'leg{k}', (x * .4, y * .2, .5), 'body'); c.sweep(n, [(x * .36, y * .14, .54), (x * .6, y * .34, .4), (x * .74, y * .52, .12), (x * .9, y * .66, .02)], [.11, .09, .07, .02], M['wood'], seg=9, rough=.05); c.legs.append((n, None, k * .375 % 1, .3, .5))
    for k in range(5): a = TAU * k / 5; c.joint(f'seed{k}', (math.cos(a) * .95, math.sin(a) * .5, 1.75 + .1 * (k % 2))); c.gem(f'seed{k}', (math.cos(a) * .95, math.sin(a) * .5, 1.75 + .1 * (k % 2)), (.04, .04, .09), M['green' if k % 2 else 'violet']); c.sways.append((f'seed{k}', 0, .3, k / 5, 1))

    def skill(f, p, loc, rot, scale):
        k = [.35, .85, 1.0, .5][f]; scale['flower'] = 1 + .55 * k; loc['flower'].y -= .06 * k; scale['crown'] = 1 + .07 * k
        for s in (-1, 1): rot[f'arm{s}'][0] -= 1.1 * k; rot[f'arm{s}'][1] -= .5 * s * k
        for q in range(5): loc[f'seed{q}'].z += .22 * k
    c.skill = skill; c.sways.append(('crown', 1, .03, 0, 1)); c.bob = .03; c.lean = .03; c.stride_roll = .03; c.side = .9; c.ortho = 3.9; c.death = 'kneel'; c.fall = .6; c.portrait = ((0, 0, 1.22), 10, 2.85, -.4); c.icon = ((-.02, -.1, 1.22), 8, 1.55, -.25)


ROSTER = dict(Thornling=thornling, BriarMantis=briar_mantis, SamaraWraith=samara_wraith, RingbarkWarden=ringbark_warden, RootmaulBehemoth=rootmaul_behemoth, ElderbloomAncient=elderbloom_ancient)
if __name__ == '__main__': run(3, LOOK, ROSTER)
