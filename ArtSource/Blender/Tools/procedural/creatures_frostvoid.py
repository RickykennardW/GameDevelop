"""Chapter 4 creatures, the Frostvoid Wastes: life that froze and kept walking (user, 2026-12-11). See creature_kit.py.

Rimeling (basic)        a hunched biped with a great icicle-crested skull and hollow lit eyes
GlacierFang (fast)      a sabre-toothed cat of black hide and shattered ice mane
Hoarwing (floating)     a moth-spirit: four leaded ice panes around a frozen mask
IceboundWarden (shielded) an ancient knight still locked in its glacier, carrying a slab of it as a shield
GlacialTusker (heavy)   a mammoth with a glacier on its back
CryolithOracle (elite)  a broken ring of void-ice turning around a frozen face and its heart
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from creature_kit import *   # noqa: F401,F403

LOOK = dict(key=(.88, .94, 1.0), rim=(.45, .75, 1.0), rim2=(.55, .42, 1.0), fill=(.5, .6, .85), sky=(.03, .04, .075), key_e=2.3)


def mats():
    return dict(
        hide=hide('Frost_Hide', (.006, .008, .018), (.03, .04, .075), 6, .6, bump=.8, rim=(.2, .5, .9), rim_s=.3),
        fur=hide('Frost_Fur', (.05, .065, .1), (.26, .31, .4), 11, .95, bump=1.2),
        ice=hide('Frost_Ice', (.015, .06, .16), (.3, .52, .66), 3.2, .1, bump=.3, cells=4, vein=(.5, .85, 1.0), vein_s=.8, vein_w=.02, vein_scale=3.2, rim=(.35, .75, 1.0), rim_s=.6, coat=1.0),
        pale=hide('Frost_Rime', (.22, .3, .42), (.62, .72, .82), 6, .45, bump=.6, rim=(.3, .6, 1.0), rim_s=.35),
        void=hide('Frost_VoidIce', (.008, .012, .035), (.04, .07, .15), 4, .12, bump=.3, cells=3.5, vein=(.1, .5, 1.0), vein_s=1.5, vein_w=.025, vein_scale=2.8, coat=1.0),
        silver=metal('Frost_Silver', (.3, .34, .42), .34), iron=metal('Frost_Iron', (.07, .08, .115), .42),
        bone=hide('Frost_Bone', (.2, .22, .25), (.5, .53, .56), 9, .5), cloth=hide('Frost_Cloth', (.012, .014, .04), (.05, .055, .12), 14, .95),
        pane=glass('Frost_Pane', (.1, .24, .42), (.03, .16, .5), .28, .05, .8), blue=glow('Frost_Blue', (.06, .5, 1.0), 1.7), violet=glow('Frost_Violet', (.25, .08, .95), 1.4),
        white=glow('Frost_White', (.5, .8, 1.0), 1.25), dark=hide('Frost_Dark', (.001, .002, .005), (.008, .01, .02), 5, .6))


def icicles(c, j, M, pts, r=.035, mat='ice', seed=1):
    rng = random.Random(seed)
    for p, d, l in pts: c.spike(j, V(*p), d, l * rng.uniform(.8, 1.15), r * (.7 + l), M[mat], 5, rng.randrange(99))


def rimeling(c):
    M = mats(); c.joint('hips', (0, .02, .4)); c.joint('torso', (0, .02, .46), 'hips'); c.joint('head', (0, -.1, .82), 'torso')
    c.sweep('torso', [(0, .06, .36), (0, .1, .56), (0, .02, .76), (0, -.08, .86)], [.13, .18, .17, .09], M['hide'], seg=12, up=(0, 1, 0))
    for k in range(4): c.sweep('torso', [(-.16, -.04, .48 + .075 * k), (0, -.12 - .02 * k, .46 + .08 * k), (.16, -.04, .48 + .075 * k)], [.012, .022, .012], M['bone'], seg=6)
    # skull-mask far too large for the body, crest of ice swept back
    c.blob('head', (0, -.14, .98), (.2, .27, .18), M['pale'], rough=.14, shape=lambda v: V(v.x * (1 + .3 * v.z), v.y, v.z)); c.sweep('head', [(0, -.28, .93), (0, -.46, .85), (0, -.56, .79)], [.12, .085, .05], M['pale'], seg=10, flat=.8, rough=.04); c.sweep('head', [(0, -.2, .82), (0, -.38, .74), (0, -.5, .71)], [.09, .065, .035], M['pale'], seg=9, flat=.6); c.blob('head', (0, -.38, .79), (.06, .13, .03), M['blue'])
    for s in (-1, 1):
        for k in range(4): c.horn('head', [((.035 + .014 * k) * s, -.54 + .06 * k, .8), ((.036 + .015 * k) * s, -.55 + .06 * k, .75), ((.03 + .014 * k) * s, -.54 + .06 * k, .69 + .01 * k)], .017, M['bone'], seg=5)
    for s in (-1, 1):
        c.blob('head', (.1 * s, -.35, .97), (.065, .06, .045), M['dark'], rot=(0, -.5 * s, 0)); c.blob('head', (.1 * s, -.39, .965), (.034, .03, .015), M['blue'], rot=(0, -.5 * s, 0)); c.blob('head', (.028 * s, -.57, .83), (.012, .02, .02), M['dark'])
        c.horn('head', [(.2 * s, -.1, .95), (.34 * s, -.14, .88), (.38 * s, -.24, .72)], .045, M['ice'])
    icicles(c, 'head', M, [((.1 * x, .0 - .02 * abs(x) + .05 * (k // 5), 1.14 - .03 * abs(x)), (.35 * x, .55 + .25 * (k // 5), 1), .46 - .07 * abs(x) - .08 * (k // 5)) for k, x in enumerate((-2, -1, 0, 1, 2, -1.5, 0, 1.5))], .07, seed=4)
    icicles(c, 'torso', M, [((.06 * s, .2, .5 + .1 * k), (.3 * s, 1, .5), .2) for k in range(3) for s in (-1, 1)], .04, seed=7)
    for s in (-1, 1):
        a = c.joint(f'arm{s}', (.17 * s, 0, .76), 'torso'); e = c.joint(f'el{s}', (.34 * s, -.02, .54), a); c.sweep(a, [(.14 * s, 0, .78), (.28 * s, .02, .7), (.34 * s, -.02, .54)], [.06, .055, .045], M['hide'], seg=9); c.sweep(e, [(.34 * s, -.02, .55), (.36 * s, -.14, .38), (.34 * s, -.22, .28)], [.045, .06, .05], M['pale'], seg=9, rough=.03)
        for q in range(3): c.horn(e, [((.3 + .04 * q) * s, -.24, .28), ((.29 + .05 * q) * s, -.33, .2), ((.28 + .055 * q) * s, -.33, .1)], .024, M['ice'], seg=6)
        c.sways.append((a, 0, .4, 0 if s > 0 else .5, 1))
        n = c.joint(f'leg{s}', (.11 * s, .04, .4), 'hips'); kn = c.joint(f'kn{s}', (.17 * s, -.08, .24), n); c.sweep(n, [(.1 * s, .05, .42), (.18 * s, -.06, .32), (.17 * s, -.06, .22)], [.08, .07, .05], M['hide'], seg=9); c.sweep(kn, [(.17 * s, -.06, .24), (.18 * s, .02, .1), (.18 * s, -.06, .03)], [.05, .045, .05], M['pale'], seg=9)
        for q in (-1, 0, 1): c.horn(kn, [(.18 * s + .03 * q, -.08, .04), (.18 * s + .05 * q, -.17, .03), (.18 * s + .06 * q, -.23, 0)], .024, M['ice'], seg=6)
        c.legs.append((n, kn, 0 if s < 0 else .5, .6, .6))
    c.sways.append(('head', 2, .1, .2, 1)); c.bob = .045; c.lean = .12; c.ortho = 2.0; c.death = 'crumple'; c.portrait = ((0, 0, .78), 10, 1.5, -.45); c.icon = ((-.04, -.15, 1.02), 8, .98, -.4)


def glacier_fang(c):
    M = mats(); c.joint('body', (0, 0, .6)); c.joint('head', (0, -.56, .78), 'body'); c.joint('jaw', (0, -.7, .68), 'head', (.18, 0, 0)); c.joint('tail', (0, .58, .66), 'body')
    c.sweep('body', [(0, -.6, .74), (0, -.34, .7), (0, .08, .62), (0, .42, .64), (0, .62, .62)], [.14, .24, .16, .19, .1], M['hide'], seg=16, flat=1.15)
    c.sweep('head', [(0, -.5, .78), (0, -.7, .83), (0, -.9, .76), (0, -1.02, .71)], [.15, .165, .11, .07], M['hide'], seg=13, flat=.9); c.sweep('jaw', [(0, -.66, .68), (0, -.84, .62), (0, -.97, .61)], [.1, .075, .04], M['hide'], seg=10, flat=.6); c.blob('head', (0, -.84, .67), (.06, .13, .03), M['blue'])
    c.prism('head', [(-.1, -.1), (.1, -.1), (.13, .06), (.04, .16), (-.04, .16), (-.13, .06)], .035, M['pale'], loc=(0, -.86, .88), rot=(-1.15, 0, 0))
    for s in (-1, 1):
        c.eye('head', (.11 * s, -.86, .82), .04, M['blue'], M['dark'], yaw=.6 * s, slant=.6); c.horn('head', [(.1 * s, -.6, .92), (.17 * s, -.54, 1.07), (.16 * s, -.46, 1.16)], .05, M['hide'], seg=6)
        c.horn('head', [(.065 * s, -.96, .72), (.075 * s, -1.02, .56), (.07 * s, -.96, .36)], .035, M['ice'], seg=7)
        for q in range(3): c.horn('jaw', [(.05 * s, -.82 - .05 * q, .64), (.05 * s, -.83 - .05 * q, .69), (.045 * s, -.82 - .05 * q, .73)], .014, M['bone'], seg=5)
        for k, (y, r) in enumerate(((-.36, .12), (.46, .13))):
            n = c.joint(f'leg{s}{k}', (.13 * s, y, .64), 'body'); kn = c.joint(f'kn{s}{k}', (.17 * s, y + (.08 if k == 0 else -.06), .36), n); b = .08 if k == 0 else -.06
            c.sweep(n, [(.12 * s, y, .66), (.17 * s, y + b * .3, .5), (.17 * s, y + b, .34)], [r, r * .8, .055], M['hide'], seg=10); c.sweep(kn, [(.17 * s, y + b, .37), (.17 * s, y + b * .2 + .06 * k, .18), (.17 * s, y - .04, .05)], [.058, .045, .05], M['hide'], seg=9); c.blob(kn, (.17 * s, y - .07, .045), (.06, .09, .045), M['pale'], rough=.1)
            for q in (-1, 0, 1): c.horn(kn, [(.17 * s + .03 * q, y - .13, .05), (.17 * s + .035 * q, y - .2, .04), (.17 * s + .04 * q, y - .24, 0)], .016, M['ice'], seg=5)
            icicles(c, kn, M, [((.18 * s, y + b + .03, .32), (.3 * s, 1, .5), .17)], .05, seed=k); c.legs.append((n, kn, (0 if k == 0 else .5) + .12 * (s > 0), .85, .8))
    rng = random.Random(6)
    for k in range(26):                                                            # mane and spine of shattered ice
        t = k / 25; s = -1 if k % 2 else 1; y = -.52 + t * 1.05; w = (1 - t) ** 1.2; l = .36 * (1 - t) ** .8 + .1; c.spike('body', V((.02 + .17 * w * rng.random()) * s, y, .86 - .04 * t - .06 * w * rng.random()), (.9 * s * w * rng.random(), .75, .75), l, .035 + .025 * w, M['ice'], 5, k)
    for k in range(6): s = -1 if k % 2 else 1; c.spike('head', V(.12 * s, -.56, .74 + .06 * (k // 2)), (1.0 * s, .9, .1 + .3 * (k // 2)), .24, .035, M['pale'], 5, k)
    c.sweep('tail', [(0, .56, .66), (0, .82, .74), (0, 1.04, .62), (0, 1.22, .74)], [.06, .045, .04, .025], M['hide'], seg=8)
    for k in range(5): c.spike('tail', V(0, 1.12 + .03 * k, .7 + .015 * k), (.5 * (k - 2) / 2, .7, .6 - .2 * abs(k - 2)), .22, .03, M['ice'], 5, k)
    c.sways = [('tail', 2, .4, 0, 1), ('tail', 0, .12, .25, 1), ('head', 0, .1, .25, 1), ('jaw', 0, .12, 0, 1)]; c.bob = .1; c.lean = .03; c.ortho = 2.8; c.death = 'topple'; c.portrait = ((-.15, 0, .7), 10, 2.26, -.75); c.icon = ((-.5, -.5, .8), 8, 1.0, -.75)


def hoarwing(c):
    M = mats(); z = 1.0; c.float = .6; c.joint('body', (0, 0, z))
    c.sweep('body', [(0, .02, z + .2), (0, .0, z + .02), (0, .04, z - .26), (0, .14, z - .52)], [.1, .135, .1, .012], M['fur'], seg=14, up=(0, 1, 0), ribs=6, rib=.16)
    c.blob('body', (0, -.03, z + .16), (.17, .15, .13), M['fur'], rough=.35, freq=5)
    # the mask: a frozen face with no body behind it
    c.prism('body', [(-.1, .13), (0, .17), (.1, .13), (.12, 0), (.05, -.15), (0, -.2), (-.05, -.15), (-.12, 0)], .05, M['pale'], loc=(0, -.17, z + .25), bevel=.02); c.star('body', (0, -.21, z + .33), .045, .016, M['blue'], 4, .02)
    for s in (-1, 1):
        c.eye('body', (.052 * s, -.2, z + .25), .028, M['blue'], M['dark'], slant=-.35); c.sweep('body', [(.05 * s, -.12, z + .36), (.16 * s, -.16, z + .6), (.36 * s, -.1, z + .72)], [.016, .013, .005], M['silver'], seg=6)
        for q in range(5): t = .35 + .14 * q; a = spline([(.05 * s, -.12, z + .36), (.16 * s, -.16, z + .6), (.36 * s, -.1, z + .72)], 10)[min(10, int(t * 10))]; c.sweep('body', [a, (a[0] + .06 * s, a[1], a[2] - .08), (a[0] + .12 * s, a[1] + .01, a[2] - .1)], [.006, .003], M['silver'], seg=5)
        for nm, sc, up in (('fore', 1.0, 1), ('hind', .72, -1)):                    # leaded panes: silver veins, translucent ice between
            n = c.joint(f'{nm}{s}', (.08 * s, .04, z + .1), 'body'); O = V(.07 * s, .05, z + .1 * up); Q = lambda x, h, d=0: tuple(O + V(x * s * sc, .03 + d, h * sc))
            edge = [Q(.05, .12), Q(.34, .56), Q(.78, .68), Q(1.02, .42), Q(.86, .12), Q(.56, -.06), Q(.2, -.1)] if up > 0 else [Q(.05, .06), Q(.5, .08), Q(.82, -.2), Q(.78, -.62), Q(.52, -.8), Q(.3, -.5), Q(.08, -.16)]
            c.web(n, [tuple(O)] * len(edge), edge, M['pane'], rows=6, n=30, sag=.04, normal=(0, 1, 0), ragged=.06, thick=.02); c.sweep(n, edge, [.022, .02], M['silver'], seg=6, n=42)
            for k, e in enumerate(edge[1:]): c.sweep(n, [tuple(O), tuple(V(*O).lerp(V(*e), .55) + V(0, -.025, .03)), e], [.02, .008], M['silver'], seg=6)
            ctr = V(*edge[2 if up > 0 else 3]).lerp(O, .38); c.ring(n, tuple(ctr + V(0, -.02, 0)), .1 * sc, .014, M['blue'], rot=(PI / 2, 0, 0)); c.ball(n, tuple(ctr + V(0, -.02, 0)), .045 * sc, M['violet'], .6)
            icicles(c, n, M, [(e, (.6 * s, 0, .8 * up), .16 * sc) for e in edge[1:5]], .03, seed=3); c.sways += [(n, 2, .55 * s, 0 if up > 0 else .12, 2), (n, 1, .1 * s, .1, 1)]
        for k in range(3): q = c.joint(f'lg{s}{k}', (.07 * s, -.04, z - .05 - .07 * k), 'body'); c.horn(q, [(.06 * s, -.06, z - .04 - .07 * k), (.17 * s, -.16, z - .12 - .07 * k), (.13 * s, -.2, z - .3 - .07 * k)], .018, M['silver'], seg=6); c.sways.append((q, 0, .2, k / 3, 1))
    c.bob = .08; c.lean = .12; c.side = .9; c.ortho = 2.7; c.death = 'drop'; c.portrait = ((0, 0, z + .0), 4, 2.49, -.35); c.icon = ((-.02, 0, z + .24), 4, 1.0, -.25)


def icebound_warden(c):
    M = mats(); c.joint('hips', (0, 0, .62)); c.joint('torso', (0, 0, .7), 'hips'); c.joint('head', (0, -.06, 1.2), 'torso'); c.joint('shield', (.36, -.2, .84), 'torso'); c.joint('arm', (-.28, 0, 1.08), 'torso')
    c.lathe('torso', [(.02, .62), (.17, .63), (.2, .76), (.27, .98), (.25, 1.1), (.12, 1.17), (.02, 1.18)], M['iron'], seg=10, smooth=False, scale=(1, .74, 1)); c.lathe('hips', [(.19, .68), (.23, .58), (.3, .4), (.28, .39)], M['cloth'], seg=14, scale=(1, .8, 1))
    for k in range(5): a = -PI / 2 + (k - 2) * .62; c.prism('hips', [(-.075, .0), (.075, 0), (.06, -.27), (0, -.33), (-.06, -.27)], .02, M['silver' if k % 2 else 'iron'], loc=(math.cos(a) * .24, math.sin(a) * .19, .66), rot=(.18, 0, a + PI / 2))
    c.star('torso', (0, -.21, .96), .08, .03, M['blue'], 4, .03)
    for k in range(3): c.sweep('torso', [(-.2, -.1, .78 + .09 * k), (0, -.2, .74 + .09 * k), (.2, -.1, .78 + .09 * k)], [.014, .02, .014], M['silver'], seg=6)
    # crowned great helm, breath frozen on the visor
    c.lathe('head', [(.02, 1.16), (.12, 1.17), (.145, 1.26), (.14, 1.4), (.08, 1.49), (.01, 1.52)], M['iron'], seg=8, smooth=False, scale=(1, 1.08, 1)); c.prism('head', [(-.1, 1.42), (.1, 1.42), (.085, 1.26), (0, 1.15), (-.085, 1.26)], .03, M['silver'], loc=(0, -.15, 0)); c.block('head', (.15, .02, .022), M['blue'], (0, -.17, 1.345), bevel=.004)
    for k in range(3): c.block('head', (.012, .02, .06), M['dark'], (-.03 + .03 * k, -.168, 1.24), bevel=.002)
    for k in range(7): a = PI + PI * k / 6; c.spike('head', V(math.cos(a) * .12, math.sin(a) * -.1 + .02, 1.44), (math.cos(a) * .5, .25, 1), .2 + .1 * (k == 3) + .04 * (k % 2), .03, M['ice'], 5, k)
    # the glacier that grew over the left side, and the slab it carries
    for x, y, zz, d, l, r in ((-.1, .2, .9, (-.2, .9, .7), .55, .13), (.16, .22, 1.0, (.4, .8, 1), .6, .12), (.3, .06, 1.06, (.8, .3, 1), .42, .1), (.0, .24, 1.1, (.0, .6, 1), .5, .1), (.3, .12, .8, (1, .6, .3), .36, .09), (-.26, .1, 1.1, (-.8, .3, .9), .3, .075)): c.spike('torso', V(x, y, zz), d, l, r, M['ice'], 6, int(l * 90))
    sx, sy, sz = .38, -.42, .72; c.prism('shield', [(-.27, -.42), (-.06, -.62), (.2, -.48), (.3, -.1), (.26, .34), (.08, .56), (-.14, .46), (-.3, .2)], .16, M['void'], loc=(sx, sy, sz), rot=(0, 0, .1), bevel=.045)
    c.prism('shield', [(-.17, -.3), (-.03, -.44), (.13, -.32), (.19, -.05), (.15, .24), (.04, .38), (-.1, .3), (-.19, .1)], .05, M['ice'], loc=(sx, sy - .09, sz), rot=(0, 0, .1), bevel=.02); c.star('shield', (sx + .01, sy - .13, sz), .15, .045, M['white'], 6, .03); c.ring('shield', (sx + .01, sy - .125, sz), .17, .01, M['silver'], rot=(PI / 2, 0, 0))
    icicles(c, 'shield', M, [((sx + x, sy + .02, sz - .5 + abs(x) * .3), (.1, 0, -1), .2) for x in (-.18, -.05, .1, .2)] + [((sx + x, sy, sz + .42 - abs(x) * .2), (x, .1, 1), .24) for x in (-.16, .02, .18)], .06, seed=2); c.sweep('shield', [(.24, 0, 1.08), (.38, -.1, .94), (.38, -.36, .78)], [.08, .065, .055], M['iron'])
    # the right hand drags a frozen blade
    c.lathe('arm', [(.0, .17), (.13, .12), (.17, .0), (.13, -.05), (0, -.03)], M['silver'], loc=(-.31, 0, 1.06), rot=(0, -.35, 0), seg=8, smooth=False); c.sweep('arm', [(-.28, 0, 1.06), (-.4, .03, .86), (-.42, -.1, .66)], [.075, .065, .055], M['iron']); c.blob('arm', (-.42, -.12, .64), (.06, .07, .06), M['iron'])
    c.sweep('arm', [(-.42, -.02, .68), (-.42, -.22, .6)], [.022, .022], M['cloth'], seg=7, n=4); c.block('arm', (.2, .035, .04), M['silver'], (-.42, -.24, .59), rot=(.35, 0, 0)); c.prism('arm', [(-.05, 0), (.05, 0), (.065, -.42), (.02, -.62), (-.045, -.46)], .025, M['ice'], loc=(-.42, -.26, .58), rot=(-.95, 0, 0))
    for s in (-1, 1):
        n = c.joint(f'leg{s}', (.12 * s, 0, .6), 'hips'); kn = c.joint(f'kn{s}', (.13 * s, -.02, .34), n); c.sweep(n, [(.11 * s, 0, .62), (.13 * s, -.02, .34)], [.09, .065], M['iron'], n=5); c.lathe(kn, [(.0, .4), (.06, .38), (.07, .3), (.06, .12), (.08, .04), (0, .03)], M['iron'], loc=(.13 * s, -.02, 0), seg=8, smooth=False); c.blob(kn, (.13 * s, -.09, .04), (.065, .12, .045), M['silver']); c.ball(kn, (.13 * s, -.07, .35), .05, M['silver']); c.legs.append((n, kn, 0 if s < 0 else .5, .42, .45))
    icicles(c, 'torso', M, [((-.3, -.04, 1.16), (-.6, 0, 1), .2), ((-.38, .02, 1.12), (-1, 0, .8), .16)], .05)
    c.sways = [('arm', 0, .16, 0, 1), ('shield', 0, .05, .3, 1), ('head', 2, .07, .2, 1)]; c.bob = .03; c.lean = .05; c.stride_roll = .04; c.ortho = 2.6; c.death = 'topple'; c.portrait = ((0, 0, .92), 12, 2.0, -.15); c.icon = ((-.02, 0, 1.3), 10, 1.0, -.25)


def glacial_tusker(c):
    M = mats(); c.joint('body', (0, 0, .85)); c.joint('head', (0, -.55, 1.04), 'body'); c.joint('trunk', (0, -.9, .9), 'head')
    c.blob('body', (0, .04, .95), (.5, .64, .46), M['fur'], rough=.12, freq=4, seed=2); c.blob('body', (0, -.26, 1.16), (.44, .4, .36), M['fur'], rough=.16, freq=4, seed=5)
    rng = random.Random(12)
    for k in range(34):                                                            # frozen fleece
        a = PI * (k % 17) / 16; s = -1 if k < 17 else 1; y = -.6 + 1.2 * (k % 17) / 16; x = .46 * s * math.sqrt(max(.08, 1 - (y / .75) ** 2)); l = rng.uniform(.24, .42); c.horn('body', [(x, y, .84), (x * 1.08, y + .03, .84 - l * .55), (x * .98, y + .05, .84 - l)], .075, M['fur' if k % 3 else 'pale'], seg=6)
    for k, (x, y, d, l, r) in enumerate(((0, -.1, (0, .25, 1), .62, .15), (-.22, .02, (-.5, .2, 1), .5, .12), (.24, .0, (.55, .25, 1), .52, .12), (.06, .24, (.1, .55, 1), .54, .13), (-.14, .36, (-.3, .7, 1), .42, .11), (.2, .42, (.4, .8, .9), .34, .09), (-.3, -.22, (-.8, -.1, 1), .32, .085), (.32, -.24, (.8, -.1, 1), .32, .085), (0, .56, (0, 1, .8), .28, .08))): c.spike('body', V(x, y, 1.3 - abs(x) * .4 - max(0, y) * .3), d, l, r, M['void' if k in (0, 3) else 'ice'], 6, k)
    c.blob('head', (0, -.68, 1.16), (.3, .28, .31), M['hide'], rough=.1); c.shell('head', (0, -.7, 1.18), (.31, .3, .34), M['pale'], th=(0, 1.05), thick=.04, ridges=6, ridge=.05, spikes=.2, rot=(.35, 0, 0))
    c.sweep('trunk', [(0, -.88, 1.06), (0, -1.06, .84), (0, -1.06, .52), (0, -1.02, .3), (0, -1.12, .16)], [.15, .12, .09, .07, .05], M['hide'], seg=12, ribs=14, rib=.1)
    for s in (-1, 1):
        c.eye('head', (.21 * s, -.9, 1.12), .042, M['blue'], M['dark'], yaw=.55 * s, slant=.5); c.web('head', [(.26 * s, -.58, 1.34), (.28 * s, -.54, 1.16), (.26 * s, -.56, .98)], [(.5 * s, -.42, 1.4), (.58 * s, -.36, 1.12), (.44 * s, -.42, .86)], M['hide'], thick=.04, ragged=.12)
        c.sweep('head', [(.15 * s, -.88, .94), (.28 * s, -1.12, .68), (.4 * s, -1.4, .7), (.36 * s, -1.56, .96), (.24 * s, -1.54, 1.16)], [.085, .08, .07, .05, .006], M['ice'], seg=9, n=26); c.ring('head', (.2 * s, -.97, .84), .09, .022, M['silver'], rot=(.9, .3 * s, 0))
        for k, y in enumerate((-.42, .42)):
            n = c.joint(f'leg{s}{k}', (.3 * s, y, .78), 'body'); kn = c.joint(f'kn{s}{k}', (.33 * s, y, .4), n); c.sweep(n, [(.27 * s, y, .84), (.33 * s, y, .6), (.33 * s, y, .38)], [.21, .19, .14], M['fur'], seg=12, rough=.05); c.sweep(kn, [(.33 * s, y, .42), (.33 * s, y - .01, .2), (.33 * s, y - .03, .02)], [.14, .14, .17], M['hide'], seg=12, n=8)
            for q in (-1, 0, 1): c.blob(kn, (.33 * s + .08 * q, y - .16, .05), (.04, .05, .05), M['pale'])
            c.legs.append((n, kn, (k + (s > 0)) % 2 * .5, .34, .35))
    c.sweep('body', [(0, .66, 1.0), (0, .82, .86), (0, .84, .62)], [.05, .03, .02], M['hide'], seg=7)
    c.sways = [('trunk', 0, .16, 0, 1), ('trunk', 1, .14, .25, 1), ('head', 0, .07, .1, 1)]; c.bob = .035; c.lean = .01; c.stride_roll = .04; c.ortho = 3.4; c.death = 'topple'; c.fall = .8; c.portrait = ((-.2, 0, .95), 10, 2.65, -.65); c.icon = ((-.55, -.5, 1.02), 8, 1.55, -.6)


def cryolith_oracle(c):
    M = mats(); z = 1.15; c.float = .35; c.joint('body', (0, 0, z)); c.joint('ring', (0, .1, z), 'body'); c.joint('face', (0, -.12, z), 'body'); c.joint('orbit', (0, 0, z), 'body')
    for k in range(9):                                                             # nine wedges of a broken void-ice ring
        if k == 2: continue
        a = TAU * k / 9 + .18; r0, r1 = .55, .93 + .05 * (k % 2); w = .3; pts = [(math.cos(a + q) * r, math.sin(a + q) * r) for q, r in ((-w, r0), (0, r0 * .96), (w, r0), (w * .92, r1 * .94), (.04, r1), (-w * .92, r1 * .92))]
        n = c.joint(f'w{k}', (math.cos(a) * .74, .1, z + math.sin(a) * .74), 'ring'); c.prism(n, pts, .24, M['void'], loc=(0, .1, z), bevel=.03); c.shards.append(n)
        c.prism(n, [(x * .985, y * .985) for x, y in pts[:3]] + [(math.cos(a + q) * .61, math.sin(a + q) * .61) for q in (w * .9, 0, -w * .9)], .28, M['silver'], loc=(0, .1, z), bevel=.012)
        c.spike(n, V(math.cos(a) * .88, .1, z + math.sin(a) * .88), (math.cos(a), 0, math.sin(a)), .24 + .1 * (k % 2), .07, M['ice'], 6, k)
        g = V(math.cos(a) * .78, -.03, z + math.sin(a) * .78); c.gem(n, tuple(g), (.05, .03, .085), M['blue'], rot=(0, PI / 2 - a, 0))
    # the frozen seer in the middle: mask, veil and an exposed heart
    c.prism('face', [(-.15, .2), (-.06, .28), (.06, .28), (.15, .2), (.17, .02), (.09, -.2), (0, -.3), (-.09, -.2), (-.17, .02)], .08, M['pale'], loc=(0, -.14, z + .14), bevel=.03); c.sweep('face', [(0, -.2, z + .22), (0, -.235, z + .08)], [.012, .026], M['pale'], seg=6, n=4)
    for s in (-1, 1): c.eye('face', (.075 * s, -.185, z + .17), .038, M['blue'], M['dark'], slant=-.3); c.sweep('face', [(.07 * s, -.2, z + .13), (.075 * s, -.2, z + .0), (.05 * s, -.19, z - .1)], [.008, .012, .004], M['blue'], seg=5)
    c.block('face', (.07, .02, .012), M['dark'], (0, -.195, z - .02), bevel=.002); c.gem('face', (0, -.19, z + .36), (.035, .02, .06), M['violet'])
    for k in range(5): x = (k - 2) * .1; c.spike('face', V(x, -.1, z + .36 - abs(x) * .4), (x * 2.4, .1, 1), .34 - abs(x) * .9, .045, M['ice'], 5, k)
    c.sweep('body', [(0, 0, z + .3), (0, .02, z + .0), (0, .02, z - .3), (0, .04, z - .56)], [.14, .19, .13, .05], M['cloth'], seg=12, up=(0, 1, 0)); c.gem('body', (0, -.15, z - .3), (.085, .07, .14), M['violet'])
    for k in range(9):
        a = -PI / 2 + (k - 4) * .42; n = c.joint(f'v{k}', (math.cos(a) * .12, math.sin(a) * .1, z - .22), 'body'); l = .72 - .07 * abs(k - 4); c.web(n, [(math.cos(a - .24) * .15, math.sin(a - .24) * .13, z - .2), (math.cos(a + .24) * .15, math.sin(a + .24) * .13, z - .2)], [(math.cos(a - .2) * .24, math.sin(a - .2) * .2, z - .2 - l), (math.cos(a + .2) * .24, math.sin(a + .2) * .2, z - .26 - l)], M['cloth' if k % 2 else 'pane'], n=5, ragged=.2, sag=.05, normal=(0, 1, 0), seed=k); c.sways.append((n, 0, .16, k / 9, 1))
    for s in (-1, 1):
        n = c.joint(f'hand{s}', (.36 * s, -.3, z - .2), 'body'); c.sweep(n, [(.36 * s, -.28, z - .36), (.36 * s, -.3, z - .2), (.34 * s, -.32, z - .1)], [.03, .05, .04], M['pale'], seg=8)
        for q in range(4): c.horn(n, [((.31 + .03 * q) * s, -.33, z - .1), ((.29 + .045 * q) * s, -.38, z + .0), ((.3 + .035 * q) * s, -.4, z + .1)], .016, M['pale'], seg=5)
        c.sways.append((n, 0, .25, .25 + .25 * s, 1))
    for k in range(6): a = TAU * k / 6; c.gem('orbit', (math.cos(a) * 1.2, math.sin(a) * .62, z - .3 + .12 * (k % 2)), (.05, .05, .14), M['ice' if k % 2 else 'blue'])
    c.spins = [('orbit', 2, 1 / 3)]

    def skill(f, p, loc, rot, scale):
        k = [.35, .85, 1.0, .5][f]; rot['ring'][1] += 1.2 * k; scale['ring'] = 1 + .1 * k; loc['root'].z += .12 * k
        for s in (-1, 1): loc[f'hand{s}'].z += .3 * k; loc[f'hand{s}'].x += .12 * s * k
        scale['orbit'] = 1 - .25 * k; loc['face'].y -= .06 * k
    c.skill = skill; c.sways.append(('ring', 1, .07, 0, 1)); c.bob = .05; c.lean = .04; c.side = .9; c.ortho = 3.7; c.death = 'drop'; c.portrait = ((0, 0, z - .05), 6, 2.75, -.4); c.icon = ((-.02, -.1, z + .16), 6, 1.2, -.3)


ROSTER = dict(Rimeling=rimeling, GlacierFang=glacier_fang, Hoarwing=hoarwing, IceboundWarden=icebound_warden, GlacialTusker=glacial_tusker, CryolithOracle=cryolith_oracle)
if __name__ == '__main__': run(4, LOOK, ROSTER)
