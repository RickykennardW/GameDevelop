"""Starfall Bastion: gameplay UI design-system pieces (HUD, tower shop, audio panel), real metal rendered top-down.

    blender -b --factory-startup --python gameplay_ui_assets.py -- --out assets/ui/gameplay [--only panel,icon_play] [--samples 96]

Same materials, studio rig and AgX look as campaign_ui_assets.py, so gameplay and the Galactic Campaign
screen share one visual language: obsidian enamel plates, brushed dark steel, antique gold rims and a
little violet gem light. Plates are rendered for nine-slice use (ornaments only in the corners, uniform
edges and centre). Text is never baked in. Nothing is saved (no .blend, no .blend1).
"""
import math, runpy, sys
from pathlib import Path

import bpy

C = runpy.run_path(str(Path(__file__).with_name('campaign_ui_assets.py')), run_name='campaign_ui_lib')
setup, solid, tube, circle, rot, move, principled = (C[k] for k in ('setup', 'solid', 'tube', 'circle', 'rot', 'move', 'principled'))


def mats():
    """Campaign materials plus a deep violet gem and a ruby enamel (the campaign violet reads pastel at icon size)."""
    M = C['mats']()
    M['violet'] = principled('Gem', (.035, .008, .14), 0.0, .06, coat=1.0, emit=(.42, .12, 1.0), emit_strength=.1)
    M['enamel_red'] = principled('Ruby', (.32, .015, .03), 0.0, .12, coat=1.0, emit=(.9, .05, .08), emit_strength=.18)
    return M
TAU = math.tau


def chamfer(w, h, c):
    return [(-w + c, h), (w - c, h), (w, h - c), (w, -h + c), (w - c, -h), (-w + c, -h), (-w, -h + c), (-w, h - c)]


def inset(poly, d):
    """Shrink a convex polygon toward its centre by d (approximate, fine for rectangles/octagons)."""
    out = []
    for x, y in poly:
        out.append((x - math.copysign(d, x) if abs(x) > d else x, y - math.copysign(d, y) if abs(y) > d else y))
    return out


def diamond(cx, cy, r, ry=None):
    ry = ry or r
    return [(cx, cy + ry), (cx + r, cy), (cx, cy - ry), (cx - r, cy)]


def plate(coll, M, w, h, corner, face, rim, ornament=True, rim_w=.035):
    """Nine-slice plate: rim + face filling the canvas, ornaments kept inside the corner squares."""
    outer = chamfer(w, h, corner); inner = inset(outer, rim_w)
    solid('rim', coll, [outer, inner], .05, .012, M[rim])
    solid('face', coll, [inner], .03, .006, M[face])
    line = inset(outer, rim_w + .045)
    tube('engrave', coll, line, .0045, M['gold_dark'], .065)
    if ornament:
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = sx * (w - corner * .9 - .05), sy * (h - corner * .9 - .05)
                solid(f'dia{sx}{sy}', coll, [diamond(cx, cy, .035)], .03, .008, M['gold'], .06)


def p_panel(coll, M):
    plate(coll, M, .98, .98, .09, 'enamel', 'gold_dark')


def p_card(coll, M):
    plate(coll, M, .74, .98, .07, 'steel_dark', 'gold_dark', rim_w=.03)


def button(coll, M, hh, c, face, rim, engrave):
    """Button plate sized to its on-screen aspect (hh = half height when the width spans -1..1); used unsliced."""
    outer = chamfer(.98, hh, c); inner = inset(outer, .045)
    solid('rim', coll, [outer, inner], .06, .015, M[rim])
    solid('face', coll, [inner], .04, .03 if face == 'gold' else .006, M[face])
    tube('engrave', coll, inset(outer, .09), .005, M[engrave], .09)


def p_button_gold(coll, M): button(coll, M, 120 / 184 - .02, .16, 'gold', 'gold_dark', 'gold_dark')
def p_button_dark(coll, M): button(coll, M, 120 / 184 - .02, .16, 'steel_dark', 'gold', 'gold_dark')
def p_button_wide(coll, M): button(coll, M, 56 / 264 - .015, .07, 'steel_dark', 'gold', 'gold_dark')


def p_octagon(coll, M):
    outer = rot(circle(.96, 8), TAU / 16); inner = rot(circle(.86, 8), TAU / 16)
    solid('rim', coll, [outer, inner], .06, .015, M['gold'])
    solid('face', coll, [inner], .03, .006, M['enamel'])
    tube('engrave', coll, rot(circle(.78, 8), TAU / 16), .006, M['gold_dark'], .07)


def p_handle(coll, M):
    solid('rim', coll, [diamond(0, 0, .9, .96), diamond(0, 0, .62, .68)], .1, .03, M['gold'])
    solid('gem', coll, [diamond(0, 0, .62, .68)], .12, .08, M['violet'])


def p_track(coll, M):
    """Slider / scrollbar groove: thin dark steel channel with gold edge; stretched horizontally (nine-slice)."""
    outer = chamfer(.98, .3, .12); inner = inset(outer, .06)
    solid('rim', coll, [outer, inner], .04, .01, M['gold_dark'])
    solid('groove', coll, [inner], .015, .004, M['enamel'])


# ------------------------------------------------------------------------------------ icons (gold metal)
def i_speaker(coll, M):
    G = M['gold']
    solid('body', coll, [[(-.75, -.28), (-.42, -.28), (-.05, -.62), (-.05, .62), (-.42, .28), (-.75, .28)]], .1, .04, G)
    for r in (.38, .62):
        tube(f'arc{r}', coll, [(math.cos(a) * r + .05, math.sin(a) * r) for a in [(-.8 + 1.6 * k / 16) for k in range(17)]], .05, G, .08, closed=False)


def i_music(coll, M):
    G = M['gold']
    for x in (-.45, .45):
        solid(f'head{x}', coll, [[(x - .2 + .2 * math.cos(a) * 1.25, -.55 + .16 * math.sin(a)) for a in [TAU * k / 32 for k in range(32)]]], .1, .04, G)
        solid(f'stem{x}', coll, [[(x - .02, -.52), (x + .07, -.52), (x + .07, .55), (x - .02, .55)]], .1, .02, G)
    solid('beam', coll, [[(-.45, .45), (.52, .65), (.52, .82), (-.45, .62)]], .1, .03, G)


def i_sfx(coll, M):
    for i, hgt in enumerate((.3, .62, .9, .62, .3)):
        x = -.6 + i * .3
        solid(f'bar{i}', coll, [[(x - .07, -hgt), (x + .07, -hgt), (x + .07, hgt), (x - .07, hgt)]], .1, .04, M['gold'])


def i_layers(coll, M):
    for i, y in enumerate((-.32, 0, .32)):
        out = diamond(0, y, .78, .36); inn = diamond(0, y, .6, .25)
        solid(f'layer{i}', coll, [out, inn] if i < 2 else [out], .06 + i * .04, .02, M['gold'], i * .05)
    solid('gem', coll, [diamond(0, .32, .3, .12)], .2, .04, M['violet'], .1)


def i_play(coll, M):
    solid('tri', coll, [[(-.45, -.72), (.75, 0), (-.45, .72)]], .12, .05, M['gold'])


def i_fast(coll, M):
    for x in (-.55, .1):
        solid(f'tri{x}', coll, [[(x, -.6), (x + .65, 0), (x, .6)]], .12, .05, M['gold'])


def i_auto(coll, M):
    tube('loop', coll, [(math.cos(a) * .58, math.sin(a) * .58) for a in [(.5 + 5.0 * k / 40) for k in range(41)]], .08, M['gold'], .08, closed=False)
    a = .5; tip = (math.cos(a) * .58, math.sin(a) * .58)
    solid('arrow', coll, [[(tip[0] + .26, tip[1] + .05), (tip[0] - .12, tip[1] + .3), (tip[0] - .06, tip[1] - .22)]], .12, .03, M['gold'])


def i_close(coll, M):
    bar = [(-.72, -.11), (.72, -.11), (.72, .11), (-.72, .11)]
    for a in (TAU / 8, -TAU / 8):
        solid(f'bar{a}', coll, [rot(bar, a)], .1, .04, M['gold'])


def i_archive(coll, M):
    cover = [(-.62, -.78), (.66, -.78), (.66, .78), (-.62, .78)]
    solid('pages', coll, [[(-.5, -.86), (.74, -.86), (.74, .7), (-.5, .7)]], .06, .02, M['steel'])
    solid('cover', coll, [cover, inset(cover, .1)], .12, .03, M['gold'], .04)
    solid('leather', coll, [inset(cover, .1)], .1, .02, M['violet'], .04)
    solid('spine', coll, [[(-.78, -.82), (-.58, -.82), (-.58, .82), (-.78, .82)]], .16, .04, M['gold_dark'], .02)
    star4 = [(0, .42), (.1, .1), (.42, 0), (.1, -.1), (0, -.42), (-.1, -.1), (-.42, 0), (-.1, .1)]
    solid('star', coll, [move(star4, .04, 0)], .22, .03, M['gold'], .05)


def i_heart(coll, M):
    heart = []
    for k in range(3, 94):                    # skip the cusp itself: a soft notch avoids a bevel spike
        t = TAU * k / 96
        x = 16 * math.sin(t) ** 3; y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        heart.append((x / 17, y / 17 + .02))
    heart.append((0, heart[0][1] - .12))
    inner = [(x * .8, y * .8 + .01) for x, y in heart]
    solid('rim', coll, [heart, inner], .1, .02, M['gold'])
    solid('enamel', coll, [inner], .14, .06, M['enamel_red'])


PIECES = {
    'panel': (256, 1, p_panel), 'panel_s': (128, 1, p_panel), 'card': ((192, 256), 1, p_card),
    'button_gold': ((184, 120), 1, p_button_gold), 'button_dark': ((184, 120), 1, p_button_dark), 'button_wide': ((264, 56), 1, p_button_wide),
    'octagon': (128, 1, p_octagon), 'handle': (64, 1, p_handle), 'track': ((256, 80), 1, p_track),
    'icon_speaker': (96, 1, i_speaker), 'icon_music': (96, 1, i_music), 'icon_sfx': (96, 1, i_sfx), 'icon_layers': (96, 1, i_layers),
    'icon_play': (96, 1, i_play), 'icon_fast': (96, 1, i_fast), 'icon_auto': (96, 1, i_auto), 'icon_close': (96, 1, i_close),
    'icon_archive': (128, 1, i_archive), 'icon_heart': (96, 1, i_heart),
}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = Path(argv[argv.index('--out') + 1]); only = set(argv[argv.index('--only') + 1].split(',')) if '--only' in argv else None
    samples = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 96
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
        cam.data.ortho_scale = scale * 2          # covers the larger side: -1..1 there
        sc.render.filepath = str(out / f'gp_{name}.png')
        bpy.ops.render.render(write_still=True)
        for ob in list(coll.objects):
            data = ob.data; bpy.data.objects.remove(ob)
            if data and data.users == 0:
                (bpy.data.curves if isinstance(data, bpy.types.Curve) else bpy.data.meshes).remove(data)
        bpy.data.collections.remove(coll)
        print('GP_UI_DONE', name, flush=True)


if __name__ == '__main__':
    main()
