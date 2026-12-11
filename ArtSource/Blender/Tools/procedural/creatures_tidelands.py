"""Chapter 2 creatures, the Abyssal Tidelands: what the drowned civilisation became (user, 2026-12-11). See creature_kit.py.

BrineSkitter (basic)        a domed coral isopod on six needle legs, one lantern eye
RiptideStalker (fast)       a gulper eel running on four webbed fins, jaw and ribbon tail
LumenDrifter (floating)     a glass bell with organs of light and trailing feelers
ShellwardSentry (shielded)  an upright crustacean behind a huge scallop valve
AbyssalHulk (heavy)         a headless angler: a maw on barnacled fists, carrying its lure
TidecallerNautilus (elite)  a priest in a spiral shell, tentacle beard and drowned crown
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from creature_kit import *   # noqa: F401,F403

NAVY, TEAL = (.006, .014, .035), (.018, .085, .12)
LOOK = dict(key=(.86, .97, 1.0), rim=(.2, .85, 1.0), rim2=(.5, .35, 1.0), fill=(.45, .7, .85), sky=(.02, .05, .075))


def mats():
    return dict(
        skin=hide('Tide_Skin', NAVY, TEAL, 5, .42, bump=.55, cells=13, rim=(.02, .5, .65), rim_s=.35, coat=.3),
        belly=hide('Tide_Belly', (.03, .075, .1), (.1, .2, .23), 6, .5, cells=9),
        shell=hide('Tide_Shell', (.014, .025, .06), (.06, .12, .2), 3.5, .42, bump=.6, cells=5, vein=(.0, .75, .95), vein_s=1.5, vein_w=.022, vein_scale=2.6),
        pearl=hide('Tide_Pearl', (.12, .18, .24), (.34, .42, .46), 4, .28, bump=.2, coat=.8),
        coral=hide('Tide_Coral', (.09, .03, .15), (.27, .1, .36), 12, .8, bump=.7),
        barnacle=hide('Tide_Barnacle', (.08, .09, .1), (.27, .28, .26), 14, .9, bump=.8),
        bone=hide('Tide_Tooth', (.25, .26, .22), (.6, .6, .5), 9, .4),
        fin=glass('Tide_Fin', (.01, .1, .16), (.0, .42, .6), .55, .25, .35),
        bell=glass('Tide_Bell', (.06, .22, .36), (.0, .3, .6), .22, .06, .92),
        cyan=glow('Tide_Cyan', (.02, .78, 1.0), 1.7), violet=glow('Tide_Violet', (.2, .02, .9), 1.3), dark=hide('Tide_Maw', (.004, .006, .012), (.02, .01, .03), 5, .3))


def barnacles(c, j, M, at, n, spread, size, seed=1):
    rng = random.Random(seed)
    for _ in range(n):
        d = V(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(.1, 1)); p = V(*at) + V(d.x * spread[0], d.y * spread[1], d.z * spread[2]); r = size * rng.uniform(.6, 1.2)
        c.lathe(j, [(r, 0), (r * .85, r * .6), (r * .5, r * 1.05), (r * .36, r * 1.0), (r * .3, r * .5)], M['barnacle'], seg=9, smooth=False, loc=p, rot=d.to_track_quat('Z', 'Y').to_euler())


def coral(c, j, M, at, axis, size, mat='coral', seed=1, gens=3):
    rng = random.Random(seed)

    def grow(p, d, l, r, g):
        q = p + d * l; c.sweep(j, [p, p.lerp(q, .5) + V(rng.uniform(-1, 1), rng.uniform(-1, 1), 0) * l * .12, q], [r, r * .72], M[mat], seg=7, n=5)
        if g:
            for _ in range(2): grow(q, (d + V(rng.uniform(-.9, .9), rng.uniform(-.7, .7), rng.uniform(-.2, .5))).normalized(), l * .68, r * .68, g - 1)
        else: c.ball(j, q, r * 1.15, M['cyan'] if rng.random() < .55 else M[mat])
    grow(V(*at), V(*axis).normalized(), size, size * .24, gens - 1)


def brine_skitter(c):
    M = mats(); c.joint('body', (0, 0, .5))
    c.shell('body', (0, .04, .42), (.46, .5, .42), M['shell'], th=(0, 1.62), ridges=7, ridge=.07, lip=.12, thick=.05, rough=.03)
    c.blob('body', (0, .02, .42), (.36, .4, .17), M['belly'])
    for k in range(3): c.ring('body', (0, .04, .5 + .13 * k), .45 - .085 * k ** 1.5, .02, M['coral'], flat=.8)
    coral(c, 'body', M, (.1, .14, .8), (.3, .25, 1), .17, seed=4); coral(c, 'body', M, (-.16, .2, .74), (-.5, .4, 1), .13, seed=8)
    # one lantern eye under the shell's brow, ringed by mandibles
    c.ring('body', (0, -.44, .42), .13, .035, M['skin'], rot=(PI / 2, 0, 0)); c.ball('body', (0, -.43, .42), .1, M['cyan']); c.blob('body', (0, -.52, .42), (.018, .03, .085), M['dark'])
    c.shell('body', (0, -.4, .46), (.17, .18, .12), M['shell'], th=(.1, 1.5), ph=(PI + .2, TAU - .2), thick=.04)   # heavy brow over the slit eye
    for s in (-1, 1):
        c.horn('body', [(.17 * s, -.42, .3), (.2 * s, -.58, .24), (.07 * s, -.68, .2)], .045, M['bone'])
        for k, y in enumerate((-.24, .05, .32)):
            n = c.joint(f'leg{s}{k}', (.3 * s, y, .42), 'body'); kn = c.joint(f'kn{s}{k}', (.62 * s, y * 1.35, .62), n)
            c.sweep(n, [(.28 * s, y, .4), (.48 * s, y * 1.15, .62), (.62 * s, y * 1.35, .62)], [.06, .05, .045], M['skin'], seg=8)
            c.horn(kn, [(.62 * s, y * 1.35, .64), (.72 * s, y * 1.5, .34), (.76 * s, y * 1.55, 0)], .055, M['shell']); c.ball(n, (.62 * s, y * 1.35, .63), .05, M['coral'])
            c.legs.append((n, None, (k + (s > 0)) % 2 * .5, .28, .55))
    c.bob = .035; c.lean = .02; c.ortho = 2.15; c.death = 'crumple'
    c.portrait = ((0, 0, .52), 16, 1.75, -.5); c.icon = ((-.05, -.2, .5), 12, 1.15, -.35)


def riptide_stalker(c):
    M = mats(); c.joint('body', (0, 0, .5)); c.joint('head', (0, -.5, .56), 'body'); c.joint('jaw', (0, -.56, .46), 'head', (.12, 0, 0)); c.joint('tail', (0, .5, .52), 'body'); c.joint('tail2', (0, .95, .56), 'tail')
    c.sweep('body', [(0, -.6, .56), (0, -.3, .6), (0, .1, .56), (0, .55, .52)], [.17, .235, .2, .13], M['skin'], seg=16, flat=1.1)
    c.sweep('tail', [(0, .48, .52), (0, .75, .55), (0, 1.0, .56)], [.135, .095, .06], M['skin']); c.sweep('tail2', [(0, .95, .56), (0, 1.2, .62), (0, 1.42, .78)], [.065, .04, .01], M['skin'])
    X = (1, 0, 0)
    c.web('tail2', [(0, .95, .58), (0, 1.2, .64), (0, 1.42, .78)], [(0, 1.0, .9), (0, 1.35, 1.04), (0, 1.66, 1.02)], M['fin'], ragged=.3, normal=X)
    c.web('tail2', [(0, 1.0, .55), (0, 1.2, .6), (0, 1.4, .76)], [(0, 1.12, .36), (0, 1.4, .42), (0, 1.62, .66)], M['fin'], ragged=.3, normal=X)
    c.web('body', [(0, -.42, .74), (0, -.05, .78), (0, .45, .62)], [(0, -.22, 1.04), (0, .22, 1.12), (0, .72, .86)], M['fin'], ragged=.35, normal=X, n=20)
    for k in range(6): c.horn('body', [(0, -.4 + k * .16, .74), (0, -.32 + k * .16, .9), (0, -.16 + k * .16, 1.08 - k * .03)], .02, M['bone'], seg=6)
    # gulper head: a long skull over a huge hinged jaw
    c.sweep('head', [(0, -.45, .6), (0, -.72, .66), (0, -1.02, .58), (0, -1.22, .5)], [.18, .17, .1, .03], M['skin'], seg=14, flat=.75)
    c.sweep('jaw', [(0, -.48, .44), (0, -.74, .33), (0, -1.02, .31), (0, -1.2, .36)], [.13, .13, .085, .025], M['skin'], seg=14, flat=.45); c.blob('head', (0, -.72, .48), (.1, .3, .06), M['violet'])
    for s in (-1, 1):
        for k in range(6):
            y = -.68 - k * .09; w = .13 - k * .019
            c.horn('head', [(w * s, y, .56), (w * s * .96, y - .02, .5), (w * s * .85, y - .03, .42)], .02, M['bone'], seg=6); c.horn('jaw', [(w * s * .9, y + .03, .36), (w * s * .9, y, .42), (w * s * .8, y - .01, .49)], .017, M['bone'], seg=6)
        c.eye('head', (.125 * s, -.8, .68), .045, M['cyan'], M['dark'], yaw=.9 * s, slant=.5); c.horn('head', [(.12 * s, -.6, .74), (.26 * s, -.4, .86), (.34 * s, -.12, .9)], .035, M['fin'])
        for k in range(5): c.ball('body', (.2 * s * (1 - .06 * k), -.3 + k * .18, .55), .024, M['cyan'])
        for k, y in enumerate((-.36, .36)):
            n = c.joint(f'leg{s}{k}', (.17 * s, y, .52), 'body'); kn = c.joint(f'kn{s}{k}', (.36 * s, y + .12, .3), n)
            c.sweep(n, [(.14 * s, y, .54), (.28 * s, y + .06, .44), (.36 * s, y + .12, .3)], [.1, .075, .05], M['skin']); c.sweep(kn, [(.36 * s, y + .12, .31), (.38 * s, y - .02, .12), (.4 * s, y - .12, .03)], [.05, .04, .035], M['skin'])
            c.web(kn, [(.4 * s, y - .08, .05), (.42 * s, y - .14, .03), (.44 * s, y - .1, .04)], [(.28 * s, y - .36, .02), (.46 * s, y - .42, .02), (.62 * s, y - .28, .02)], M['fin'], ragged=.25, rows=4)
            c.web(n, [(.2 * s, y + .05, .52), (.3 * s, y + .12, .4), (.37 * s, y + .16, .3)], [(.34 * s, y + .3, .7), (.5 * s, y + .4, .52), (.54 * s, y + .36, .3)], M['fin'], ragged=.3)
            c.legs.append((n, kn, (k + (s > 0)) % 2 * .5 + .08 * k, .62, .7))
    c.sways = [('tail', 2, .35, 0, 1), ('tail2', 2, .5, -.2, 1), ('head', 2, .1, .3, 1), ('jaw', 0, .22, .1, 1)]
    c.bob = .06; c.lean = .05; c.ortho = 3.1; c.death = 'topple'; c.portrait = ((-.2, 0, .6), 14, 2.79, -.75); c.icon = ((-.46, -.5, .56), 10, 1.1, -.75)


def lumen_drifter(c):
    M = mats(); z = .95; c.float = .55; c.joint('body', (0, 0, z)); c.joint('core', (0, 0, z), 'body')
    c.shell('body', (0, 0, z - .06), (.44, .44, .46), M['bell'], th=(0, 1.72), ridges=8, ridge=.06, lip=.22, thick=.03, np=48, nt=18)
    c.shell('body', (0, 0, z + .16), (.3, .3, .26), M['shell'], th=(0, 1.15), ridges=8, ridge=.1, spikes=.35, thick=.04, np=48)
    for k in range(8):
        a = TAU * k / 8; c.sweep('body', [(math.cos(a) * r, math.sin(a) * r, h) for r, h in ((.28, z + .3), (.42, z + .08), (.47, z - .12))], [.02, .022, .012], M['cyan'], seg=6)
    c.blob('core', (0, 0, z + .02), (.15, .15, .19), M['violet'], rough=.25, seed=2); c.blob('core', (.0, -.12, z - .1), (.09, .08, .07), M['cyan'])
    for k in range(4): a = TAU * k / 4 + .4; c.sweep('core', [(0, 0, z - .05), (math.cos(a) * .12, math.sin(a) * .12, z - .12), (math.cos(a) * .24, math.sin(a) * .24, z - .02)], [.05, .035, .01], M['violet'], seg=8)
    for s in (-1, 1): c.horn('body', [(.2 * s, -.3, z + .2), (.42 * s, -.36, z + .42), (.5 * s, -.2, z + .62)], .03, M['coral'])
    rng = random.Random(3)
    for k in range(9):
        a = TAU * k / 9; r = .3 if k % 2 else .18; P = lambda q, m, h: (math.cos(a + q) * r * m, math.sin(a + q) * r * m, h)
        n = c.joint(f't{k}', P(0, 1, z - .12), 'body'); n2 = c.joint(f'u{k}', P(0, 1.1, z - .42), n); l = .78 * rng.uniform(.8, 1.05); m = M['fin' if k % 2 else 'skin']
        c.sweep(n, [P(0, 1, z - .08), P(.3, 1.25, z - .26), P(0, 1.1, z - .43)], [.035, .026, .022], m, seg=7, ribs=5, rib=.35)
        c.sweep(n2, [P(0, 1.1, z - .41), P(-.4, 1.3, z - .6), P(.1, 1.15, z - l)], [.022, .016, .006], m, seg=7, ribs=5, rib=.35)
        c.ball(n2, P(.1, 1.15, z - l), .022, M['cyan']); c.sways += [(n, 0, .28, k / 9, 1), (n, 1, .18, k / 5, 1), (n2, 0, .45, k / 9 - .2, 1)]
    c.bob = .06; c.lean = .18; c.ortho = 2.2; c.death = 'drop'; c.portrait = ((0, 0, z - .16), 8, 1.65, -.4); c.icon = ((0, 0, z + .08), 8, 1.25, -.3)


def shellward_sentry(c):
    M = mats(); c.joint('body', (0, 0, .6)); c.joint('head', (0, -.1, 1.12), 'body'); c.joint('shield', (.36, -.2, .8), 'body'); c.joint('claw', (-.36, -.05, .92), 'body')
    c.sweep('body', [(0, .06, .5), (0, .02, .72), (0, 0, .98), (0, -.04, 1.12)], [.19, .26, .3, .15], M['skin'], seg=16, flat=.85, up=(0, 1, 0))
    for k in range(4): c.shell('body', (0, .06, .52 + k * .17), (.24 + .05 * k, .25 + .03 * k, .2), M['shell'], th=(.45, 1.75), ph=(.15, PI - .15), thick=.045, ridges=10, ridge=.04, lip=.1)
    for k in range(3): c.shell('body', (0, -.02, .5 + k * .16), (.2 + .045 * k, .24 + .02 * k, .15), M['belly'], th=(.6, 1.8), ph=(PI + .3, TAU - .3), thick=.03)
    # head: a helm like a horseshoe crab, eyes on the seam, long feelers
    c.shell('head', (0, -.12, 1.2), (.25, .27, .2), M['shell'], th=(0, 1.35), thick=.045, ridges=3, ridge=.08, lip=.14); c.blob('head', (0, -.18, 1.13), (.17, .23, .12), M['skin'])
    c.horn('head', [(0, .1, 1.3), (0, .28, 1.42), (0, .46, 1.42)], .05, M['shell'])
    for s in (-1, 1):
        c.eye('head', (.1 * s, -.4, 1.13), .04, M['cyan'], M['dark'], yaw=.3 * s); c.horn('head', [(.08 * s, -.32, 1.3), (.2 * s, -.46, 1.5), (.36 * s, -.34, 1.7)], .016, M['coral'])
        c.sweep('head', [(.05 * s, -.36, 1.08), (.07 * s, -.45, .97), (.03 * s, -.42, .84)], [.03, .022, .008], M['belly'], seg=7)
    # the shield: one fluted scallop valve with a pearl boss and a glowing lip
    sx, sy, sz, n = .34, -.5, .62, 11
    rimp = [(math.sin(a) * r, .1 + math.cos(a) * r) for a, r in ((-1.75 + 3.5 * k / (2 * n - 2), .52 if k % 2 == 0 else .475) for k in range(2 * n - 1))]
    c.prism('shield', [(0, -.42)] + rimp, .05, M['shell'], loc=(sx, sy + .03, sz), bevel=.02)
    for k in range(n):
        a = -1.6 + 3.2 * k / (n - 1)
        c.sweep('shield', [(sx, sy, sz - .36), (sx + math.sin(a) * .27, sy - .075, sz + .04 + math.cos(a) * .24), (sx + math.sin(a) * .5, sy - .02, sz + .1 + math.cos(a) * .5)], [.03, .05, .04], M['pearl' if k % 2 else 'shell'], seg=8)
    c.sweep('shield', [(sx + math.sin(a) * .52, sy - .02, sz + .1 + math.cos(a) * .52) for a in [-1.75 + 3.5 * k / 12 for k in range(13)]], [.014, .014], M['cyan'], seg=6, n=40)
    c.ball('shield', (sx, sy - .05, sz - .34), .075, M['cyan']); barnacles(c, 'shield', M, (sx + .22, sy - .06, sz - .12), 4, (.1, .02, .12), .035, 5); c.sweep('shield', [(.24, 0, 1.0), (.4, -.1, .9), (.38, -.42, .7)], [.09, .07, .06], M['skin'])
    # the crusher claw
    c.sweep('claw', [(-.24, 0, 1.0), (-.46, .02, .96), (-.52, -.14, .74)], [.1, .075, .06], M['skin']); c.blob('claw', (-.53, -.24, .64), (.12, .15, .15), M['shell'], rough=.12)
    c.horn('claw', [(-.6, -.28, .58), (-.68, -.4, .42), (-.56, -.48, .28)], .085, M['shell']); c.horn('claw', [(-.46, -.3, .56), (-.42, -.42, .44), (-.52, -.5, .32)], .06, M['bone'])
    barnacles(c, 'body', M, (0, .2, 1.05), 7, (.26, .1, .12), .04, 2); coral(c, 'body', M, (-.18, .16, 1.12), (-.5, .2, 1), .14, seed=3)
    for s in (-1, 1):
        for k, y in enumerate((-.08, .16)):
            q = c.joint(f'leg{s}{k}', (.13 * s, y, .54), 'body'); kn = c.joint(f'kn{s}{k}', (.36 * s, y * 1.5, .42), q)
            c.sweep(q, [(.1 * s, y, .54), (.27 * s, y * 1.3, .56), (.36 * s, y * 1.5, .42)], [.08, .07, .055], M['skin']); c.horn(kn, [(.36 * s, y * 1.5, .44), (.4 * s, y * 1.8, .2), (.36 * s, y * 2 - .03, 0)], .07, M['shell']); c.legs.append((q, kn, (k + (s > 0)) % 2 * .5, .34, .35))
    c.sways = [('claw', 0, .18, .1, 1), ('head', 2, .07, 0, 1), ('shield', 0, .06, .3, 1)]
    c.bob = .035; c.lean = .05; c.ortho = 2.5; c.death = 'topple'; c.fall = .95; c.portrait = ((.0, 0, .8), 14, 2.0, -.2); c.icon = ((-.04, -.1, 1.08), 12, 1.1, -.25)


def abyssal_hulk(c):
    M = mats(); c.joint('body', (0, 0, .75)); c.joint('jaw', (0, -.2, .52), 'body', (.05, 0, 0)); c.joint('lure', (0, -.12, 1.42), 'body')
    c.blob('body', (0, .08, .86), (.58, .55, .52), M['skin'], rough=.16, seed=3); c.blob('body', (0, .34, 1.02), (.5, .42, .42), M['skin'], rough=.18, seed=6)
    c.shell('body', (0, .22, .9), (.6, .58, .6), M['shell'], th=(0, 1.35), ph=(-.3, PI + .3), thick=.07, ridges=9, ridge=.07, spikes=.12, rough=.05)
    # the maw: a black cavern with a lit throat and long glassy teeth
    c.blob('body', (0, -.3, .74), (.43, .22, .27), M['dark']); c.blob('body', (0, -.46, .66), (.2, .1, .1), M['violet'])
    c.sweep('body', [(-.46, -.3, .74), (-.28, -.46, .98), (0, -.52, 1.05), (.28, -.46, .98), (.46, -.3, .74)], [.06, .085, .09, .085, .06], M['skin'], seg=10)
    c.sweep('jaw', [(-.46, -.28, .72), (-.32, -.5, .5), (0, -.6, .43), (.32, -.5, .5), (.46, -.28, .72)], [.07, .1, .12, .1, .07], M['skin'], seg=10)
    for k in range(9):
        a = -1.15 + 2.3 * k / 8; x, y = math.sin(a) * .4, -.22 - math.cos(a) * .3; l = .2 + .09 * (k % 2); h = abs(a)
        c.horn('body', [(x, y, .98 - h * .16), (x, y - .05, .9 - h * .14), (x * .95, y - .02, .98 - h * .16 - l)], .032, M['bone'], seg=7); c.horn('jaw', [(x * .98, y - .06, .5 + h * .14), (x * .98, y - .1, .56 + h * .14), (x * .93, y - .05, .5 + h * .14 + l * .85)], .03, M['bone'], seg=7)
    c.sweep('lure', [(0, -.1, 1.3), (0, -.22, 1.66), (0, -.55, 1.76), (0, -.78, 1.52)], [.055, .035, .024, .016], M['skin'], seg=8); c.ball('lure', (0, -.79, 1.44), .085, M['cyan'])
    for s in (-1, 0, 1): c.horn('lure', [(0, -.79, 1.4), (.06 * s, -.82, 1.3), (.1 * s, -.8, 1.2)], .018, M['fin'], seg=6)
    barnacles(c, 'body', M, (0, .25, 1.28), 14, (.48, .36, .16), .06, 4); coral(c, 'body', M, (.3, .3, 1.36), (.5, .3, 1), .2, seed=5); coral(c, 'body', M, (-.34, .34, 1.32), (-.6, .4, 1), .17, seed=11)
    for s in (-1, 1):
        c.eye('body', (.24 * s, -.4, 1.14), .055, M['cyan'], M['dark'], yaw=.35 * s, slant=.5); c.eye('body', (.4 * s, -.3, 1.06), .034, M['cyan'], M['dark'], yaw=.7 * s)
        n = c.joint(f'arm{s}', (.52 * s, -.02, .92), 'body'); kn = c.joint(f'fist{s}', (.76 * s, -.12, .5), n); o = PI if s < 0 else 0
        c.sweep(n, [(.42 * s, 0, .98), (.7 * s, -.02, .84), (.76 * s, -.12, .5)], [.2, .19, .15], M['skin'], seg=14, rough=.04); c.shell(n, (.58 * s, 0, .98), (.26, .28, .22), M['shell'], th=(0, 1.4), ridges=7, ridge=.08, thick=.05)
        c.sweep(kn, [(.76 * s, -.12, .52), (.78 * s, -.2, .28), (.76 * s, -.26, .14)], [.15, .19, .17], M['skin'], seg=14, rough=.05); c.shell(kn, (.78 * s, -.2, .3), (.22, .22, .24), M['shell'], th=(.2, 1.5), ph=(-.9 + o, .9 + o), thick=.05, ridges=5)
        for k in range(3): c.blob(kn, ((.66 + .1 * k) * s, -.4, .09), (.055, .1, .075), M['skin'])
        c.legs.append((n, kn, 0 if s < 0 else .5, .42, .25))
        q = c.joint(f'leg{s}', (.26 * s, .34, .46), 'body'); c.sweep(q, [(.24 * s, .3, .56), (.33 * s, .34, .3), (.34 * s, .28, .06)], [.17, .13, .12], M['skin']); c.blob(q, (.34 * s, .2, .06), (.12, .18, .06), M['skin']); c.legs.append((q, None, .5 if s < 0 else 0, .4, .5))
    c.sways = [('jaw', 0, .12, 0, 1), ('lure', 0, .16, .2, 1), ('lure', 1, .12, 0, 1)]
    c.bob = .05; c.lean = .04; c.stride_roll = .05; c.ortho = 2.9; c.death = 'crumple'; c.portrait = ((0, -.1, .88), 12, 2.35, -.45); c.icon = ((-.05, -.3, .86), 10, 1.5, -.35)


def tidecaller_nautilus(c):
    M = mats(); c.joint('body', (0, 0, .8)); c.joint('head', (0, -.3, 1.08), 'body'); c.joint('halo', (0, .2, 1.5), 'body')
    # spiral shell carried upright behind the priest
    pts, rad = [], []
    for k in range(27): t = k / 26; a = -.9 + t * 4.4 * PI; r = .62 * (1 - t) ** 1.25 + .03; pts.append((0, .34 + math.cos(a) * r, 1.12 + math.sin(a) * r)); rad.append(.36 * (1 - t) ** 1.15 + .02)
    c.sweep('body', pts, rad, M['shell'], seg=20, n=110, up=(1, 0, 0), ribs=26, rib=.1)
    for k in range(9): a = -.4 + k * .52; r = .98 - k * .045; c.horn('body', [(0, .34 + math.cos(a + w) * (r + q), 1.12 + math.sin(a + w) * (r + q)) for w, q in ((0, -.12), (0, .02), (.16, .16))], .06, M['coral'])
    for s in (-1, 1): c.star('body', (.32 * s, .34, 1.12), .16, .06, M['cyan'], 6, .05, rot=(0, PI / 2 * s, 0)); c.ring('body', (.3 * s, .34, 1.12), .25, .018, M['cyan'], rot=(0, PI / 2, 0))
    # the priest: robe of shell plates, long face, tentacle beard
    c.lathe('body', [(.04, .98), (.2, .95), (.28, .78), (.33, .5), (.4, .25), (.38, .22)], M['skin'], loc=(0, -.24, 0), seg=20, scale=(1, .85, 1))
    for k in range(3): c.shell('body', (0, -.24, .62 - k * .16), (.33 + .05 * k, .3 + .04 * k, .32), M['shell'], th=(.8, 1.55), ph=(PI + .25 - .1 * k, TAU - .25 + .1 * k), thick=.04, ridges=14, ridge=.05, lip=.08)
    c.sweep('head', [(0, -.2, 1.0), (0, -.28, 1.2), (0, -.36, 1.36)], [.15, .19, .1], M['skin'], seg=14, up=(0, 1, 0), flat=.9); c.shell('head', (0, -.27, 1.24), (.23, .25, .26), M['pearl'], th=(0, 1.25), thick=.035, ridges=6, ridge=.06, spikes=.15)
    for s in (-1, 1): c.eye('head', (.09 * s, -.45, 1.19), .042, M['cyan'], M['dark'], yaw=.3 * s); c.eye('head', (.14 * s, -.42, 1.27), .024, M['violet'], M['dark'], yaw=.5 * s)
    for k in range(5): a = -1.1 + .55 * k; coral(c, 'head', M, (math.sin(a) * .17, -.26 - math.cos(a) * .06, 1.4), (math.sin(a) * .7, -.1, 1), .15 + .06 * (k == 2), seed=20 + k, gens=2)
    for k in range(7):
        x = -.21 + .07 * k; n = c.joint(f't{k}', (x, -.4, 1.06), 'head'); l = .46 - abs(k - 3) * .05
        c.sweep(n, [(x * .6, -.4, 1.1), (x * 1.1, -.56, .94), (x * 1.4, -.5, 1.06 - l), (x * 1.7, -.6, 1.0 - l)], [.05, .042, .03, .008], M['belly' if k % 2 else 'skin'], seg=8, ribs=6, rib=.2); c.sways.append((n, 0, .22, k / 7, 1))
    for s in (-1, 1):
        n = c.joint(f'arm{s}', (.26 * s, -.26, .92), 'body'); c.sweep(n, [(.2 * s, -.22, .94), (.5 * s, -.34, .84), (.6 * s, -.62, 1.0), (.5 * s, -.8, 1.2)], [.085, .07, .055, .02], M['skin'], seg=10, ribs=8, rib=.12)
        c.gem(n, (.5 * s, -.82, 1.36), (.065, .065, .14), M['cyan']); c.ring(n, (.5 * s, -.8, 1.3), .1, .014, M['pearl']); c.sways.append((n, 0, .12, .25, 1))
        c.web(n, [(.24 * s, -.22, .9), (.48 * s, -.32, .8), (.6 * s, -.58, .94)], [(.3 * s, -.16, .4), (.56 * s, -.2, .34), (.72 * s, -.44, .5)], M['fin'], ragged=.35, normal=(0, 1, 0))
    for k in range(8):
        a = TAU * k / 8 + .2; P = lambda q, r, e, h: (math.cos(a + q) * r, -.2 + math.sin(a + q) * e, h); n = c.joint(f'foot{k}', P(0, .24, .2, .3), 'body')
        c.sweep(n, [P(0, .2, .18, .34), P(0, .42, .36, .1), P(.25, .62, .52, .05), P(.6, .72, .6, .07)], [.1, .08, .05, .012], M['skin'], seg=9, ribs=6, rib=.14); c.legs.append((n, None, k * .37 % 1, .2, .3)); c.sways.append((n, 2, .2, k / 8, 1))
    for k in range(6): a = TAU * k / 6; c.gem('halo', (math.cos(a) * .98, .2 + math.sin(a) * .5, 1.66), (.045, .045, .12), M['cyan' if k % 2 else 'violet'])
    c.spins = [('halo', 2, 1 / 3)]

    def skill(f, p, loc, rot, scale):
        k = [.35, .85, 1.0, .5][f]
        for s in (-1, 1): rot[f'arm{s}'][0] -= .75 * k; rot[f'arm{s}'][1] += .25 * s * k
        rot['head'][0] -= .22 * k; loc['halo'].z += .2 * k; scale['halo'] = 1 + .25 * k; loc['root'].z += .05 * k
    c.skill = skill; c.bob = .03; c.lean = .03; c.ortho = 3.5; c.death = 'kneel'; c.portrait = ((-.05, 0, 1.02), 10, 2.7, -.55); c.icon = ((-.1, -.3, 1.2), 8, 1.35, -.45)


ROSTER = dict(BrineSkitter=brine_skitter, RiptideStalker=riptide_stalker, LumenDrifter=lumen_drifter, ShellwardSentry=shellward_sentry, AbyssalHulk=abyssal_hulk, TidecallerNautilus=tidecaller_nautilus)
if __name__ == '__main__': run(2, LOOK, ROSTER)
