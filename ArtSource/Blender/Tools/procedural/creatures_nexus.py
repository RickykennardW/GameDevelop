"""Chapter 5 creatures, the Celestial Nexus: the court of a civilisation past ordinary reality (user, 2026-12-11). See creature_kit.py.

AstralVotary (basic)     a porcelain mask on a folded obsidian robe, walking on three gold stilts under a thin halo
RiftStrider (fast)       a blade-legged racer: an obsidian arrowhead with an ivory beak and a comet tail
SeraphLens (floating)    one violet eye inside turning gold rings, carried by six blade wings
AegisCustodian (shielded) a royal suit of armour with no one inside, behind floating hexagonal shield plates
EclipseJuggernaut (heavy) a black sun held between colossal ivory arms
CelestialArbiter (elite) a four-armed judge under a broken sun disc, scales and sword in hand
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from creature_kit import *   # noqa: F401,F403

LOOK = dict(key=(1.0, .93, .85), rim=(.78, .35, 1.0), rim2=(.95, .75, .4), fill=(.6, .5, .8), sky=(.045, .03, .07), key_e=2.5)
X90 = (PI / 2, 0, 0)


def mats():
    return dict(
        obsidian=hide('Nexus_Obsidian', (.005, .004, .01), (.03, .02, .05), 5, .16, bump=.15, rim=(.45, .12, .9), rim_s=.4, coat=1.0),
        royal=hide('Nexus_Royal', (.02, .007, .05), (.085, .03, .19), 6, .4, bump=.3, vein=(.8, .1, 1.0), vein_s=1.3, vein_w=.016, vein_scale=2.6, coat=.5),
        ivory=hide('Nexus_Ivory', (.26, .22, .18), (.6, .53, .43), 5, .4, bump=.25, coat=.4), gold=metal('Nexus_Gold', (.62, .4, .13), .28), silver=metal('Nexus_Silver', (.42, .42, .5), .28),
        robe=hide('Nexus_Robe', (.008, .004, .018), (.045, .018, .085), 10, .85, bump=.4, rim=(.5, .15, 1.0), rim_s=.25), glass=glass('Nexus_Glass', (.16, .05, .36), (.35, .04, .9), .55, .05, .5),
        violet=glow('Nexus_Violet', (.3, .04, 1.0), 1.7), magenta=glow('Nexus_Magenta', (.95, .03, .5), 1.3), star=glow('Nexus_Star', (1.0, .72, .32), 1.25), sun=hide('Nexus_BlackSun', (.0, .0, .001), (.006, .002, .012), 6, .25, rim=(1.0, .5, .15), rim_s=2.2, coat=1.0),
        dark=hide('Nexus_Dark', (.001, .0, .002), (.006, .003, .01), 5, .6))


def hexagon(r, squash=1.0): return [(math.sin(TAU * k / 6) * r * squash, math.cos(TAU * k / 6) * r) for k in range(6)]


def feather(L, w): return [(0, 0), (w * .7, L * .18), (w, L * .5), (w * .45, L * .85), (0, L), (-w * .25, L * .6), (-w * .3, L * .2)]


def astral_votary(c):
    M = mats(); c.joint('body', (0, 0, .72)); c.joint('mask', (0, -.1, 1.02), 'body'); c.joint('halo', (0, .12, 1.14), 'body')
    for k in range(6): a = TAU * k / 6 + PI / 6; n = TAU / 12; c.prism('body', [(-.11, .0), (.11, .0), (.2, -.42), (0, -.56), (-.2, -.42)], .03, M['robe' if k % 2 else 'obsidian'], loc=(math.cos(a) * .12, math.sin(a) * .12, .98), rot=(-.3, 0, a + PI / 2), bevel=.012)
    for k in range(6): a = TAU * k / 6 + PI / 6; c.sweep('body', [(math.cos(a) * .13, math.sin(a) * .13, .96), (math.cos(a) * .22, math.sin(a) * .22, .7), (math.cos(a) * .31, math.sin(a) * .31, .42)], [.012, .01], M['gold'], seg=5, n=4)
    c.lathe('body', [(.0, 1.06), (.09, 1.04), (.16, .96), (.14, .92)], M['gold'], seg=12, smooth=False); c.gem('body', (0, -.26, .74), (.045, .03, .085), M['violet'])
    c.prism('mask', [(-.11, .12), (-.04, .2), (.04, .2), (.11, .12), (.12, -.02), (.06, -.16), (0, -.24), (-.06, -.16), (-.12, -.02)], .06, M['ivory'], loc=(0, -.17, 1.14), bevel=.025); c.blob('mask', (0, -.06, 1.15), (.12, .12, .15), M['obsidian'])
    for s in (-1, 1): c.eye('mask', (.05 * s, -.2, 1.15), .024, M['violet'], M['dark'], slant=-.2); c.sweep('mask', [(.05 * s, -.205, 1.12), (.05 * s, -.205, 1.02)], [.007, .003], M['gold'], seg=5, n=3)
    c.sweep('mask', [(0, -.21, 1.33), (0, -.212, 1.2)], [.008, .004], M['gold'], seg=5, n=3); c.gem('mask', (0, -.15, 1.44), (.025, .025, .09), M['gold'], sides=4)
    c.ring('halo', (0, .1, 1.18), .31, .013, M['gold'], rot=X90); c.ring('halo', (0, .1, 1.18), .26, .006, M['star'], rot=X90)
    for k in range(8): a = TAU * k / 8; c.gem('halo', (math.cos(a) * .36, .1, 1.18 + math.sin(a) * .36), (.016, .016, .06 if k % 2 else .09), M['gold'], sides=4, rot=(0, PI / 2 - a, 0))
    for k, (x, y) in enumerate(((-.2, -.12), (.2, -.12), (0, .24))):
        n = c.joint(f'leg{k}', (x * .6, y * .6, .6), 'body'); kn = c.joint(f'kn{k}', (x * 1.3, y * 1.3, .34), n); c.sweep(n, [(x * .6, y * .6, .6), (x * 1.3, y * 1.3, .34)], [.022, .018], M['gold'], seg=6, n=4); c.horn(kn, [(x * 1.3, y * 1.3, .35), (x * 1.45, y * 1.45, .17), (x * 1.5, y * 1.5, 0)], .026, M['obsidian'], seg=5); c.ball(kn, (x * 1.3, y * 1.3, .34), .03, M['ivory']); c.legs.append((n, kn, k / 3, .5, .45))
    for s in (-1, 1): n = c.joint(f'arm{s}', (.16 * s, -.06, .92), 'body'); c.sweep(n, [(.13 * s, -.06, .92), (.24 * s, -.2, .8), (.08 * s, -.32, .82)], [.04, .032, .02], M['robe'], seg=7); c.blob(n, (.05 * s, -.34, .83), (.03, .04, .022), M['ivory']); c.sways.append((n, 0, .12, .25 * (s > 0), 1))
    c.ball('body', (0, -.36, .9), .04, M['star']); c.sways += [('halo', 1, .25, 0, 1), ('mask', 2, .1, .2, 1)]
    c.bob = .05; c.lean = .05; c.stride_roll = .05; c.ortho = 2.1; c.death = 'crumple'; c.portrait = ((0, 0, .92), 8, 1.45, -.4); c.icon = ((-.03, 0, 1.18), 6, .86, -.3)


def rift_strider(c):
    M = mats(); c.joint('body', (0, 0, .8)); c.joint('head', (0, -.5, .86), 'body'); c.joint('tail', (0, .4, .84), 'body')
    for s in (-1, 1):                                                              # two faceted hull halves with a lit seam between them
        bm = bmesh.new(); P = [bm.verts.new(p) for p in ((.02 * s, -.62, .84), (.2 * s, -.2, .9), (.16 * s, .34, .92), (.02 * s, .62, .96), (.02 * s, -.2, 1.06), (.02 * s, .2, 1.04), (.1 * s, -.1, .66), (.02 * s, .3, .72))]
        for f in ((0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (0, 6, 1), (1, 6, 2), (6, 7, 2), (2, 7, 3), (0, 4, 5, 3, 7, 6)): bm.faces.new([P[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); c.add(obj(c.name('hull'), c.coll, bm, M['obsidian'], False, [('BEVEL', dict(width=.015, segments=2, limit_method='ANGLE'))]), 'body')
        c.prism('body', [(0, 0), (.3, .1), (.5, .34), (.2, .2)], .03, M['ivory'], loc=(.1 * s, -.12, .98), rot=(0, 0, PI / 2 - .25 * s)); c.sweep('body', [(.17 * s, -.3, .88), (.19 * s, .0, .93), (.12 * s, .42, .95)], [.012, .008], M['gold'], seg=6)
    c.sweep('body', [(0, -.6, .85), (0, -.2, 1.05), (0, .2, 1.04), (0, .6, .97)], [.02, .024, .024, .01], M['violet'], seg=6); c.blob('body', (0, -.05, .7), (.07, .16, .06), M['violet'])
    # beak: one long ivory blade over a dark lower blade
    c.prism('head', [(0, 0), (.12, .09), (.42, .07), (.82, -.1), (.4, -.03), (.1, -.06)], .13, M['ivory'], loc=(0, -.42, .92), rot=(0, 0, -PI / 2), bevel=.04); c.prism('head', [(.06, 0), (.36, -.02), (.6, -.1), (.3, -.09), (.08, -.07)], .08, M['obsidian'], loc=(0, -.42, .84), rot=(0, 0, -PI / 2), bevel=.02)
    for s in (-1, 1): c.eye('head', (.075 * s, -.62, .93), .034, M['magenta'], M['dark'], yaw=1.1 * s, slant=.4); c.horn('head', [(.05 * s, -.46, 1.0), (.1 * s, -.24, 1.16), (.12 * s, .02, 1.2)], .035, M['gold'], seg=6)
    for s in (-1, 1):                                                              # four needle legs, bent far above the body
        for k, y in enumerate((-.24, .28)):
            n = c.joint(f'leg{s}{k}', (.16 * s, y, .86), 'body'); d = -.2 if k == 0 else .26; kn = c.joint(f'kn{s}{k}', (.4 * s, y + d * .4, 1.14), n)
            c.sweep(n, [(.13 * s, y, .84), (.28 * s, y + d * .2, 1.04), (.4 * s, y + d * .4, 1.14)], [.045, .04, .03], M['royal'], seg=6, smooth=False); c.ball(n, (.4 * s, y + d * .4, 1.14), .038, M['gold'])
            c.horn(kn, [(.4 * s, y + d * .4, 1.16), (.47 * s, y + d * .9, .72), (.46 * s, y + d * 1.4, 0)], .042, M['obsidian'], seg=5, smooth=False); c.sweep(kn, [(.415 * s, y + d * .45, 1.06), (.485 * s, y + d * .9, .72), (.475 * s, y + d * 1.25, .24)], [.008, .004], M['violet'], seg=5); c.legs.append((n, None, (0 if k == 0 else .5) + .12 * (s > 0), .6, .7))
    for k in range(5): x = (k - 2) * .05; n = c.joint(f'rb{k}', (x, .5, .94), 'tail'); c.sweep(n, [(x, .5, .95), (x * 2.2, .8, 1.04 + .04 * (k % 2)), (x * 3, 1.08, .98), (x * 4.2, 1.38, 1.1)], [.022, .03, .022, .003], M['glass' if k % 2 else 'violet'], seg=6, flat=.35); c.sways.append((n, 2, .22, k / 5, 1)); c.sways.append((n, 0, .12, k / 4, 1))
    c.sways.append(('head', 0, .07, .25, 1)); c.bob = .09; c.lean = .03; c.ortho = 2.9; c.death = 'crumple'; c.portrait = ((-.15, 0, .78), 8, 2.38, -.75); c.icon = ((-.5, -.5, .92), 6, 1.05, -.8)


def seraph_lens(c):
    M = mats(); z = 1.05; c.float = .6; c.joint('body', (0, 0, z)); c.joint('r1', (0, 0, z), 'body', (.35, .3, 0)); c.joint('r2', (0, 0, z), 'body', (-.5, -.45, 0)); c.joint('r3', (0, .05, z), 'body')
    c.blob('body', (0, 0, z), (.2, .2, .2), M['ivory']); c.blob('body', (0, -.085, z), (.135, .135, .135), M['violet']); c.blob('body', (0, -.2, z), (.028, .035, .085), M['dark'])
    for s in (-1, 1): c.shell('body', (0, 0, z), (.235, .235, .235), M['obsidian'], th=(.35, 1.25), ph=(PI + .12, TAU - .12), thick=.03, rot=(0, 0, 0) if s > 0 else (0, PI, 0))   # lids
    for j, R, r, mt in (('r1', .36, .022, 'gold'), ('r2', .45, .018, 'gold')):
        c.ring(j, (0, 0, z), R, r, M[mt], flat=1.8)
        for k in range(10): a = TAU * k / 10; c.ball(j, (math.cos(a) * R, math.sin(a) * R, z), .026, M['violet' if k % 2 else 'star'])
    c.ring('r3', (0, .1, z), .3, .012, M['star'], rot=X90)
    for k in range(12): a = TAU * k / 12; c.gem('r3', (math.cos(a) * .36, .1, z + math.sin(a) * .36), (.014, .014, .07), M['gold'], sides=4, rot=(0, PI / 2 - a, 0))
    for s in (-1, 1):                                                              # six blade wings, each a fan of ivory and obsidian feathers
        for w, (el, L) in enumerate(((.95, .78), (.15, .9), (-.7, .66))):
            n = c.joint(f'w{s}{w}', (.16 * s, .06, z + .06 * (1 - w)), 'body')
            for k in range(4): a = el + (k - 1.5) * .17; l = L * (1 - .13 * abs(k - 1.2)); c.prism(n, [(x * s, h) for x, h in feather(l, .075)][::s], .018, M['ivory' if k % 2 == 0 else 'royal'], loc=(math.cos(a) * .2 * s, .08 + .022 * k, z + math.sin(a) * .2), rot=(0, (PI / 2 - a) * s, 0), bevel=.005)
            c.ball(n, (math.cos(el) * .26 * s, .04, z + math.sin(el) * .26), .035, M['gold']); c.sways.append((n, 1, (.2 - .04 * w) * s, w * .1, 1)); c.sways.append((n, 2, .3 * s, w * .12 + .1, 1))
    for k in range(3): c.gem('body', ((k - 1) * .11, 0, z - .42 - .1 * (k == 1)), (.03, .03, .11 if k == 1 else .08), M['violet'])
    c.spins = [('r1', 2, .2), ('r2', 2, -.2)]; c.bob = .07; c.lean = .08; c.side = .9; c.ortho = 2.9; c.death = 'drop'; c.portrait = ((0, 0, z), 4, 2.15, -.3); c.icon = ((0, 0, z), 4, 1.15, -.25)


def aegis_custodian(c):
    M = mats(); c.joint('hips', (0, 0, .66)); c.joint('torso', (0, 0, .74), 'hips'); c.joint('head', (0, -.03, 1.26), 'torso'); c.joint('aegis', (.2, -.46, .84), 'torso'); c.joint('arm', (-.3, 0, 1.12), 'torso')
    c.lathe('torso', [(.02, .7), (.14, .71), (.17, .82), (.28, 1.02), (.27, 1.14), (.1, 1.22), (.02, 1.22)], M['royal'], seg=8, smooth=False, scale=(1, .72, 1)); c.prism('torso', [(-.2, 1.13), (0, 1.07), (.2, 1.13), (.14, .92), (0, .76), (-.14, .92)], .05, M['ivory'], loc=(0, -.19, 0), bevel=.02); c.gem('torso', (0, -.23, .98), (.055, .03, .1), M['violet'])
    for k in range(6): a = -PI / 2 + (k - 2.5) * .55; c.prism('hips', [(-.08, 0), (.08, 0), (.095, -.34), (0, -.46), (-.095, -.34)], .022, M['robe' if k % 2 else 'obsidian'], loc=(math.cos(a) * .18, math.sin(a) * .14, .74), rot=(.16, 0, a + PI / 2)); c.sweep('hips', [(math.cos(a) * .2, math.sin(a) * .17, .72), (math.cos(a) * .25, math.sin(a) * .22, .42)], [.009, .006], M['gold'], seg=5, n=3)
    c.ring('hips', (0, 0, .74), .18, .026, M['gold'], flat=1.2)
    # empty crowned helm: the face is a slot of light
    c.lathe('head', [(.02, 1.24), (.1, 1.25), (.13, 1.36), (.115, 1.5), (.03, 1.6), (.0, 1.61)], M['obsidian'], seg=8, smooth=False, scale=(1, 1.1, 1)); c.prism('head', [(-.085, 1.5), (-.02, 1.46), (-.02, 1.3), (-.06, 1.24), (-.11, 1.36)], .04, M['ivory'], loc=(0, -.13, 0)); c.prism('head', [(.085, 1.5), (.02, 1.46), (.02, 1.3), (.06, 1.24), (.11, 1.36)][::-1], .04, M['ivory'], loc=(0, -.13, 0)); c.block('head', (.034, .02, .2), M['violet'], (0, -.135, 1.38), bevel=.004)
    for k in range(5): x = (k - 2) / 2; c.gem('head', (x * .12, -.02 + .02 * abs(x), 1.6 + .07 * (1 - abs(x))), (.018, .018, .1 + .05 * (k == 2)), M['gold'], sides=4, rot=(0, x * .5, 0))
    for s in (-1, 1):
        for k in range(3): c.shell('torso' if s > 0 else 'arm', (.3 * s, 0, 1.12 - .075 * k), (.2 - .02 * k, .18 - .01 * k, .16), M['obsidian' if k else 'ivory'], th=(0, 1.2), thick=.03, rot=(0, .45 * s, 0), np=10, nt=5, smooth=False)
        c.ring('torso' if s > 0 else 'arm', (.34 * s, 0, 1.1), .18, .012, M['gold'], rot=(0, .45 * s, 0))
        n = c.joint(f'leg{s}', (.1 * s, 0, .66), 'hips'); kn = c.joint(f'kn{s}', (.12 * s, -.02, .38), n); c.sweep(n, [(.1 * s, 0, .68), (.12 * s, -.02, .38)], [.085, .06], M['obsidian'], n=4, seg=7, smooth=False); c.lathe(kn, [(0, .45), (.055, .42), (.07, .3), (.045, .12), (.075, .03), (0, .02)], M['ivory'], loc=(.12 * s, -.02, 0), seg=7, smooth=False); c.prism(kn, [(-.04, 0), (.04, 0), (.02, .16), (0, .2), (-.02, .16)], .03, M['gold'], loc=(.12 * s, -.085, .28)); c.blob(kn, (.12 * s, -.1, .035), (.055, .11, .04), M['obsidian']); c.legs.append((n, kn, 0 if s < 0 else .5, .42, .45))
    # the aegis: seven floating hexagons, no hand holds them
    for k in range(7):
        a = TAU * k / 6; R = 0 if k == 6 else .315; x, h = math.sin(a + PI / 6) * R, math.cos(a + PI / 6) * R; dy = .0 if k == 6 else .04 + .05 * abs(x); n = c.joint(f'hx{k}', (.22 + x, -.5 + dy, .84 + h), 'aegis'); c.shards.append(n)
        c.prism(n, hexagon(.17), .035, M['royal' if k == 6 else 'obsidian'], loc=(.22 + x, -.5 + dy, .84 + h), bevel=.012); pts = hexagon(.165); c.sweep(n, [(.22 + x + p[0], -.522 + dy, .84 + h + p[1]) for p in [*pts, pts[0]]], [.009, .009], M['gold' if k != 6 else 'star'], seg=5, n=60); c.sways.append((n, 1, .05, k / 7, 1))
    c.star('hx6', (.22, -.53, .84), .12, .035, M['violet'], 6, .04); c.sweep('torso', [(.3, 0, 1.08), (.42, -.08, .92), (.34, -.3, .86)], [.07, .055, .045], M['obsidian'])
    c.sweep('arm', [(-.3, 0, 1.08), (-.42, .03, .88), (-.42, -.12, .72)], [.07, .055, .05], M['obsidian']); c.blob('arm', (-.42, -.15, .7), (.055, .065, .055), M['ivory'])
    c.sweep('arm', [(-.42, -.15, .06), (-.42, -.15, 1.36)], [.018, .018], M['gold'], seg=7, n=4); c.prism('arm', [(0, 0), (.07, .08), (.05, .26), (0, .42), (-.05, .26), (-.07, .08)], .035, M['ivory'], loc=(-.42, -.15, 1.34)); c.gem('arm', (-.42, -.18, 1.42), (.03, .02, .06), M['violet']); c.ring('arm', (-.42, -.15, 1.44), .13, .01, M['gold'], rot=X90, a0=PI * .8, arc=PI * 1.4)
    c.sways += [('arm', 0, .1, 0, 1), ('aegis', 0, .07, .3, 1), ('head', 2, .07, .2, 1)]; c.bob = .035; c.lean = .04; c.ortho = 2.75; c.death = 'topple'; c.portrait = ((0, 0, .98), 10, 2.05, -.1); c.icon = ((-.01, 0, 1.36), 8, .95, -.3)


def eclipse_juggernaut(c):
    M = mats(); c.joint('body', (0, 0, .95)); c.joint('core', (0, 0, 1.0), 'body')
    c.ball('core', (0, 0, 1.0), .36, M['sun']); c.ring('core', (0, -.02, 1.0), .41, .02, M['star'], rot=(PI / 2 - .25, 0, 0), flat=.6); c.ring('core', (0, 0, 1.0), .5, .012, M['magenta'], rot=(PI / 2 + .5, .4, 0))
    for k in range(6): a = TAU * k / 6 + .3; c.horn('core', [(math.cos(a) * .36, -.06, 1.0 + math.sin(a) * .36), (math.cos(a + .25) * .5, -.07, 1.0 + math.sin(a + .25) * .5), (math.cos(a + .6) * .58, -.05, 1.0 + math.sin(a + .6) * .58)], .028, M['star'], seg=5)
    # yoke and headless crown
    for k in range(5): a = .35 + (PI - .7) * k / 4; w = .3; c.prism('body', [(-.17, -.1), (.17, -.1), (.14, .12), (-.14, .12)], .42, M['ivory' if k % 2 == 0 else 'royal'], loc=(math.cos(a) * .56, .1, 1.0 + math.sin(a) * .56), rot=(0, PI / 2 - a, 0), bevel=.035)
    c.sweep('body', [(math.cos(a) * .69, -.1, 1.0 + math.sin(a) * .69) for a in [.35 + (PI - .7) * k / 8 for k in range(9)]], [.022, .022], M['gold'], seg=6); c.gem('body', (0, -.12, 1.6), (.06, .04, .11), M['violet'])
    for k in range(5): x = (k - 2) / 2; c.gem('body', (x * .26, .08, 1.74 - .07 * abs(x)), (.045, .045, .2 - .05 * abs(x)), M['obsidian'], sides=4, rot=(0, x * .45, 0)); c.ring('body', (x * .26, .08, 1.68 - .07 * abs(x)), .05, .01, M['gold'])
    for s in (-1, 1):
        n = c.joint(f'arm{s}', (.62 * s, .02, 1.18), 'body'); kn = c.joint(f'fist{s}', (.9 * s, -.04, .7), n)
        c.block(n, (.36, .46, .38), M['ivory'], (.68 * s, .04, 1.2), (0, .35 * s, 0), bevel=.07); c.prism(n, hexagon(.15), .04, M['royal'], loc=(.7 * s, -.2, 1.2), rot=(0, .35 * s, 0)); c.gem(n, (.7 * s, -.23, 1.2), (.05, .03, .08), M['magenta'])
        for k in range(3): c.gem(n, ((.66 + .1 * k) * s, .06 + .05 * k, 1.44 - .07 * k), (.05, .05, .17 - .03 * k), M['obsidian'], sides=4, rot=(0, (.2 + .3 * k) * s, 0))
        c.ball(n, (.84 * s, 0, .95), .12, M['dark']); c.ring(n, (.84 * s, 0, .95), .14, .02, M['gold'], rot=(0, .5 * s, 0))
        c.lathe(kn, [(.05, .78), (.14, .8), (.2, .66), (.24, .36), (.2, .3), (0, .3)], M['ivory'], loc=(.9 * s, -.05, 0), seg=6, smooth=False); c.lathe(kn, [(.17, .72), (.215, .7), (.23, .6), (.2, .59)], M['gold'], loc=(.9 * s, -.05, 0), seg=6, smooth=False); c.lathe(kn, [(.22, .48), (.26, .45), (.262, .36), (.23, .35)], M['royal'], loc=(.9 * s, -.05, 0), seg=6, smooth=False); c.prism(kn, [(-.03, .0), (.03, 0), (.02, .2), (-.02, .2)], .02, M['violet'], loc=(.9 * s, -.275, .42), rot=(-.12, 0, 0))
        for q in range(3): c.block(kn, (.12, .2, .22), M['obsidian'], ((.79 + .115 * q) * s, -.14, .16), (.25, 0, 0), bevel=.035)
        c.block(kn, (.1, .14, .18), M['obsidian'], (.72 * s, -.02, .2), (0, 0, .4 * s), bevel=.03); c.legs.append((n, kn, 0 if s < 0 else .5, .4, .25))
        q = c.joint(f'leg{s}', (.22 * s, .12, .58), 'body'); c.sweep(q, [(.18 * s, .1, .66), (.28 * s, .1, .34)], [.14, .11], M['obsidian'], seg=6, n=4, smooth=False); c.lathe(q, [(0, .38), (.11, .36), (.15, .1), (.18, .02), (0, .01)], M['ivory'], loc=(.29 * s, .06, 0), seg=6, smooth=False); c.ring(q, (.29 * s, .06, .22), .14, .014, M['gold']); c.legs.append((q, None, .5 if s < 0 else 0, .35, .45))
    c.lathe('body', [(.04, .52), (.2, .55), (.3, .68), (.26, .74), (.05, .7)], M['royal'], loc=(0, .08, 0), seg=8, smooth=False)
    c.spins = [('core', 1, 1 / 6)]; c.bob = .045; c.lean = .03; c.stride_roll = .05; c.side = .9; c.ortho = 3.2; c.death = 'kneel'; c.fall = .9; c.portrait = ((0, 0, .98), 10, 2.5, -.35); c.icon = ((-.02, -.1, 1.2), 8, 1.5, -.25)


def celestial_arbiter(c):
    M = mats(); z = .0; c.joint('body', (0, 0, .9)); c.joint('torso', (0, 0, 1.0), 'body'); c.joint('head', (0, -.04, 1.68), 'torso'); c.joint('disc', (0, .22, 1.62), 'torso'); c.joint('orbit', (0, 0, 1.2), 'body')
    for k in range(10):                                                            # robe of long blades, not cloth
        a = TAU * k / 10 + PI / 10; c.prism('body', [(-.1, 0), (.1, 0), (.17, -.62), (.1, -.86), (0, -.95), (-.1, -.86), (-.17, -.62)], .025, M['robe' if k % 2 else 'obsidian'], loc=(math.cos(a) * .15, math.sin(a) * .12, 1.02), rot=(-.22, 0, a + PI / 2), bevel=.01)
        c.sweep('body', [(math.cos(a) * .17, math.sin(a) * .14, 1.0), (math.cos(a) * .3, math.sin(a) * .27, .5), (math.cos(a) * .38, math.sin(a) * .36, .12)], [.011, .008], M['gold' if k % 2 else 'silver'], seg=5, n=4)
    c.lathe('torso', [(.02, .98), (.13, .99), (.12, 1.1), (.22, 1.34), (.2, 1.46), (.07, 1.54), (.02, 1.55)], M['royal'], seg=8, smooth=False, scale=(1, .74, 1)); c.prism('torso', [(-.17, 1.45), (0, 1.4), (.17, 1.45), (.11, 1.2), (0, 1.0), (-.11, 1.2)], .04, M['ivory'], loc=(0, -.155, 0), bevel=.015); c.gem('torso', (0, -.19, 1.28), (.05, .03, .1), M['magenta']); c.ring('torso', (0, 0, 1.01), .15, .022, M['gold'], flat=1.3)
    # veiled judge's face with a vertical third eye, tall split mitre
    c.prism('head', [(-.095, .13), (0, .17), (.095, .13), (.1, -.02), (.045, -.17), (0, -.22), (-.045, -.17), (-.1, -.02)], .07, M['ivory'], loc=(0, -.13, 1.7), bevel=.025); c.blob('head', (0, 0, 1.72), (.12, .13, .17), M['obsidian']); c.blob('head', (0, -.175, 1.78), (.016, .014, .045), M['magenta'])
    c.block('head', (.2, .02, .05), M['dark'], (0, -.165, 1.695), bevel=.008); c.sweep('head', [(-.1, -.175, 1.72), (0, -.185, 1.72), (.1, -.175, 1.72)], [.006, .006], M['gold'], seg=5, n=4); c.sweep('head', [(0, -.17, 1.64), (0, -.17, 1.52)], [.008, .003], M['gold'], seg=5, n=3)
    for s in (-1, 1): c.prism('head', [(0, 0), (.13 * s, .02), (.15 * s, .2), (.04 * s, .42)][::s], .08, M['obsidian'], loc=(.012 * s, -.02, 1.84), bevel=.015); c.sweep('head', [(.02 * s, -.065, 1.85), (.14 * s, -.065, 2.03), (.05 * s, -.065, 2.25)], [.01, .006], M['gold'], seg=5)
    # broken sun disc
    for R, r, mt in ((.62, .035, 'gold'), (.52, .012, 'star'), (.4, .018, 'gold')): c.ring('disc', (0, .22, 1.62), R, r, M[mt], rot=X90, a0=-.95, arc=TAU * .82)
    for k in range(13): a = -.95 + TAU * .82 * k / 12; l = .24 if k % 2 == 0 else .13; n = c.joint(f'ray{k}', (math.cos(a) * .72, .22, 1.62 - math.sin(a) * .72), 'disc'); c.gem(n, (math.cos(a) * (.66 + l * .55), .22, 1.62 - math.sin(a) * (.66 + l * .55)), (.04, .02, l * .62), M['ivory' if k % 2 == 0 else 'gold'], sides=4, rot=(0, PI / 2 + a, 0)); c.shards.append(n)
    for s in (-1, 1):
        for q, (x, y, h) in enumerate(((.46, -.04, 1.36), (.4, .02, 1.16))): c.shell('torso', (.24 * s, 0, 1.42 - .1 * q), (.2, .16, .13), M['ivory' if q == 0 else 'obsidian'], th=(0, 1.2), thick=.025, rot=(0, .5 * s, 0), np=8, nt=4, smooth=False)
        u = c.joint(f'up{s}', (.22 * s, 0, 1.42), 'torso'); lo = c.joint(f'lo{s}', (.2 * s, -.04, 1.26), 'torso')
        c.sweep(u, [(.22 * s, 0, 1.42), (.5 * s, .02, 1.3), (.64 * s, -.16, 1.5)], [.05, .042, .032], M['obsidian'], seg=8); c.blob(u, (.65 * s, -.19, 1.53), (.04, .045, .045), M['ivory']); c.ring(u, (.57 * s, -.08, 1.4), .05, .012, M['gold'], rot=(.8, .5 * s, 0)); c.sweep(lo, [(.2 * s, -.04, 1.26), (.36 * s, -.18, 1.08), (.2 * s, -.38, 1.1)], [.045, .038, .028], M['obsidian'], seg=8); c.blob(lo, (.17 * s, -.41, 1.11), (.035, .05, .03), M['ivory'])
        c.web(u, [(.24 * s, .02, 1.38), (.5 * s, .04, 1.27), (.63 * s, -.12, 1.45)], [(.3 * s, .12, .86), (.54 * s, .12, .78), (.7 * s, .0, 1.0)], M['robe'], ragged=.2, normal=(0, 1, 0)); c.sways += [(u, 0, .08, .25 * (s > 0), 1), (lo, 0, .08, .5, 1)]
    c.prism('up-1', [(-.035, 0), (.035, 0), (.045, .7), (0, .86), (-.045, .7)], .022, M['ivory'], loc=(-.65, -.19, 1.62)); c.sweep('up-1', [(-.65, -.205, 1.64), (-.65, -.205, 2.3)], [.01, .006], M['violet'], seg=5, n=3); c.block('up-1', (.26, .04, .04), M['gold'], (-.65, -.19, 1.61)); c.sweep('up-1', [(-.65, -.19, 1.42), (-.65, -.19, 1.6)], [.016, .016], M['gold'], seg=6, n=3)   # the sword
    c.sweep('up1', [(.65, -.19, 1.52), (.65, -.19, 1.78)], [.014, .012], M['gold'], seg=6, n=3); c.sweep('up1', [(.4, -.19, 1.72), (.65, -.19, 1.79), (.9, -.19, 1.72)], [.012, .014, .012], M['gold'], seg=6)                             # the scales
    for s in (-1, 1):
        x = .65 + .25 * s; c.lathe('up1', [(0, 0), (.07, .012), (.11, .045), (.105, .05), (.06, .025), (0, .015)], M['gold'], loc=(x, -.19, 1.44), seg=14); [c.sweep('up1', [(x, -.19, 1.72), (x + d, -.19, 1.49)], [.004, .004], M['silver'], seg=4, n=2) for d in (-.09, .09)]; c.ball('up1', (x, -.19, 1.52), .05, M['violet' if s > 0 else 'star'])
    c.ball('torso', (0, -.43, 1.17), .075, M['sun']); c.ring('torso', (0, -.43, 1.17), .11, .007, M['star'], rot=(1.1, .3, 0))
    for k in range(6): a = TAU * k / 6; c.gem('orbit', (math.cos(a) * 1.0, math.sin(a) * .8, .42 + .14 * (k % 2)), (.06, .06, .17), M['glass' if k % 2 else 'violet'], sides=6)
    c.spins = [('orbit', 2, 1 / 3)]; c.float = .18

    def skill(f, p, loc, rot, scale):
        k = [.35, .85, 1.0, .5][f]; loc['root'].z += .12 * k; rot['disc'][1] += .5 * k; scale['disc'] = 1 + .14 * k; scale['orbit'] = 1 + .2 * k; loc['orbit'].z += .4 * k
        for s in (-1, 1): rot[f'up{s}'][1] -= .45 * s * k; loc[f'up{s}'].z += .05 * k
    c.skill = skill; c.sways += [('disc', 1, .06, 0, 1), ('head', 2, .06, .2, 1)]; c.bob = .04; c.lean = .03; c.side = .9; c.ortho = 4.0; c.death = 'kneel'; c.fall = .5; c.portrait = ((0, 0, 1.28), 6, 2.9, -.35); c.icon = ((-.01, 0, 1.74), 6, 1.15, -.28)


ROSTER = dict(AstralVotary=astral_votary, RiftStrider=rift_strider, SeraphLens=seraph_lens, AegisCustodian=aegis_custodian, EclipseJuggernaut=eclipse_juggernaut, CelestialArbiter=celestial_arbiter)
if __name__ == '__main__': run(5, LOOK, ROSTER)
