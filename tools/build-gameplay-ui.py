"""Gameplay UI redesign: registers the gameplay design-system art and connects it to the existing HUD, shop and audio objects.

    python tools/build-gameplay-ui.py

Art: assets/ui/gameplay/gp_*.png, rendered by ArtSource/Blender/Tools/procedural/gameplay_ui_assets.py (same metal
materials and studio rig as the Galactic Campaign pieces). Coin and wave icons reuse the campaign renders.
Behaviour is untouched: existing objects keep their names, variables and hit areas; only their textures, nine-slice
margins, animations and fonts change. New presentation-only objects: UIOctagon, AudioIcon, UISliderHandle,
AudioButtonFrame, ShopIndexLabel. Polish (dividers, value feedback, card states, panel easing) is drawn by
tools/gameplay-ui-runtime.js, embedded after the shop refresh event.
"""
import copy, json, math, shutil, uuid
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'assets/ui/gameplay'
CAMPAIGN = 'assets/ui/campaign/blender/'
FONT = 'assets/fonts/Inter.woff2'          # OFL 1.1, notice in ArtSource/Fonts/Inter-OFL.txt
FONT_SOURCE = Path('D:/5.3/datafiles/fonts/Inter.woff2')


def read(p): return json.loads((ROOT / p).read_text(encoding='utf-8-sig'))
def save(p, d):
    text = json.dumps(d, ensure_ascii=False, indent=2) + '\n'
    if (ROOT / p).read_text(encoding='utf-8-sig') != text: (ROOT / p).write_text(text, encoding='utf-8')
def rel(name): return f'assets/ui/gameplay/{name}.png'


SS = 4   # supersampling for anti-aliased edges


def _rgba(hexcolor, a=1.0):
    h = hexcolor.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [a])


class Canvas:
    """Float RGBA canvas drawn with signed-distance rounded rectangles, supersampled then box-filtered."""
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = np.zeros((h * SS, w * SS, 4))
        ys, xs = np.mgrid[0:h * SS, 0:w * SS]
        self.x = (xs + .5) / SS; self.y = (ys + .5) / SS

    def sdf(self, x0, y0, x1, y1, r):
        cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        qx = np.abs(self.x - cx) - (hx - r); qy = np.abs(self.y - cy) - (hy - r)
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r

    def cover(self, x0, y0, x1, y1, r):
        return np.clip(.5 - self.sdf(x0, y0, x1, y1, r) * SS, 0, 1)

    def ring(self, x0, y0, x1, y1, r, width):
        return np.clip(self.cover(x0, y0, x1, y1, r) - self.cover(x0 + width, y0 + width, x1 - width, y1 - width, max(0, r - width)), 0, 1)

    def chamfer_sdf(self, x0, y0, x1, y1, c):
        """Rectangle with 45-degree cut corners. c = cut size, or (top-left, top-right, bottom-right, bottom-left)."""
        cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        tl, tr, br, bl = c if isinstance(c, tuple) else (c, c, c, c)
        right, below = self.x >= cx, self.y >= cy
        cut = np.where(right, np.where(below, br, tr), np.where(below, bl, tl))
        qx = np.abs(self.x - cx) - hx; qy = np.abs(self.y - cy) - hy
        box = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)
        return np.maximum(box, (qx + qy + cut) / np.sqrt(2))

    def chamfer(self, x0, y0, x1, y1, c):
        return np.clip(.5 - self.chamfer_sdf(x0, y0, x1, y1, c) * SS, 0, 1)

    def chamfer_ring(self, x0, y0, x1, y1, c, width):
        inset = lambda v: max(0.0, v - width * (np.sqrt(2) - 1))
        ci = tuple(map(inset, c)) if isinstance(c, tuple) else inset(c)
        return np.clip(self.chamfer(x0, y0, x1, y1, c) - self.chamfer(x0 + width, y0 + width, x1 - width, y1 - width, ci), 0, 1)

    def hgrad(self, stops, x0, x1):
        t = np.clip((self.x - x0) / max(1e-6, x1 - x0), 0, 1)
        pos = [p for p, _ in stops]
        return np.dstack([np.interp(t, pos, [c[i] for _, c in stops]) for i in range(4)])

    def vgrad(self, stops, y0, y1):
        t = np.clip((self.y - y0) / max(1e-6, y1 - y0), 0, 1)
        pos = [p for p, _ in stops]
        return np.dstack([np.interp(t, pos, [c[i] for _, c in stops]) for i in range(4)])

    def paint(self, mask, color):
        """Alpha-over: color is an (h,w,4) array or an RGBA vector; mask scales its alpha."""
        c = color if np.ndim(color) == 3 else np.broadcast_to(color, self.px.shape)
        a = c[..., 3:4] * mask[..., None]
        out_a = a + self.px[..., 3:4] * (1 - a)
        self.px[..., :3] = np.where(out_a > 0, (c[..., :3] * a + self.px[..., :3] * self.px[..., 3:4] * (1 - a)) / np.maximum(out_a, 1e-6), 0)
        self.px[..., 3:4] = out_a

    def save(self, name):
        arr = self.px.reshape(self.h, SS, self.w, SS, 4).mean(axis=(1, 3))
        rgb = arr[..., :3] / np.maximum(arr[..., 3:4], 1e-6) * (arr[..., 3:4] > 0)   # un-premultiply the box filter
        Image.fromarray(np.dstack([rgb, arr[..., 3:4]]).clip(0, 1).__mul__(255).round().astype(np.uint8), 'RGBA').save(ART / f'{name}.png')


GOLD_RIM = [(0, _rgba('#e8cf8e')), (.5, _rgba('#b89150')), (1, _rgba('#7a5a2a'))]
GLASS = [(0, _rgba('#1b2038', .96)), (1, _rgba('#0a0c18', .96))]


def dark_plate(name, w, h, r, rim=1.0, sheen=True, stage=False):
    c = Canvas(w, h)
    c.paint(c.ring(0, 0, w, h, r, rim), c.vgrad(GOLD_RIM, 0, h))
    c.paint(c.cover(rim, rim, w - rim, h - rim, r - rim), c.vgrad(GLASS, 0, h))
    if stage:   # soft violet light behind the tower artwork
        d = np.hypot((c.x - w / 2) / (w * .42), (c.y - h * .47) / (h * .26))
        c.paint(np.clip(1 - d, 0, 1) ** 1.6 * c.cover(rim, rim, w - rim, h - rim, r - rim), _rgba('#5b3fb0', .42))
    if sheen:
        c.paint(c.cover(rim, rim, w - rim, h - rim, r - rim) * np.clip(1 - (c.y - rim) / (h * .22 if stage else min(h * .5, 14)), 0, 1), _rgba('#ffffff', .045))
    c.paint(c.ring(rim + 2.5, rim + 2.5, w - rim - 2.5, h - rim - 2.5, max(1, r - rim - 2.5), .6), _rgba('#ffffff', .05))
    c.save(name)


def gold_plate(name, w, h, r):
    c = Canvas(w, h)
    c.paint(c.cover(0, 0, w, h, r), _rgba('#4a3210'))
    c.paint(c.cover(2, 2, w - 2, h - 2, r - 2), c.vgrad([(0, _rgba('#fbe9b4')), (.42, _rgba('#e2ba68')), (.58, _rgba('#cf9f4a')), (1, _rgba('#a3772d'))], 2, h - 2))
    c.paint(c.ring(3, 3, w - 3, h - 3, r - 3, 1.6) * np.clip(1 - (c.y - 3) / (h * .45), 0, 1), _rgba('#fff8de', .85))
    c.paint(c.ring(3, 3, w - 3, h - 3, r - 3, 1.6) * np.clip((c.y - h * .55) / (h * .45), 0, 1), _rgba('#6e4c18', .55))
    c.save(name)


ENERGY = [(0, _rgba('#6fd6ff', .8)), (.5, _rgba('#8fb4ff', .5)), (1, _rgba('#b07cff', .75))]
GLASS_FX = [(0, _rgba('#161d3a', .95)), (.55, _rgba('#0d1126', .95)), (1, _rgba('#070912', .96))]


def fx_plate(name, w, h, cut, rim=1.5, stage=False, gold=False):
    """Futuristic HUD plate: cut corners, gold rim, a thin cyan-violet energy line inside it, bright gold corner
    brackets on the cuts, faint top sheen. Corner ornaments sit inside the nine-slice margins."""
    c = Canvas(w, h); cuts = cut if isinstance(cut, tuple) else (cut,) * 4
    c.paint(c.chamfer_ring(0, 0, w, h, cut, rim), c.vgrad(GOLD_RIM, 0, h))
    body = c.chamfer(rim, rim, w - rim, h - rim, tuple(max(0, k - rim * .41) for k in cuts))
    if gold:
        c.paint(body, c.vgrad([(0, _rgba('#fbe9b4')), (.42, _rgba('#e2ba68')), (.58, _rgba('#cf9f4a')), (1, _rgba('#a3772d'))], 0, h))
        c.paint(c.chamfer_ring(rim + 2, rim + 2, w - rim - 2, h - rim - 2, tuple(max(0, k - 3) for k in cuts), 1.4)
                * np.clip(1 - c.y / (h * .5), 0, 1), _rgba('#fff8de', .8))
    else:
        c.paint(body, c.vgrad(GLASS_FX, 0, h))
        if stage:
            d = np.hypot((c.x - w / 2) / (w * .42), (c.y - h * .47) / (h * .26))
            c.paint(np.clip(1 - d, 0, 1) ** 1.6 * body, _rgba('#5b3fb0', .42))
        c.paint(body * np.clip(1 - (c.y - rim) / min(h * .45, 16), 0, 1), _rgba('#bcd8ff', .05))
        e = rim + 2.5
        c.paint(c.chamfer_ring(e, e, w - e, h - e, tuple(max(0, k - e * .41) for k in cuts), 1.1), c.hgrad(ENERGY, 0, w))
    # gold brackets: a thicker rim along each cut corner and a short way down its edges
    near = np.zeros_like(c.x)
    for k, (sx, sy) in zip(cuts, ((0, 0), (1, 0), (1, 1), (0, 1))):
        if k <= 0: continue
        dx = np.abs(c.x - sx * w); dy = np.abs(c.y - sy * h)
        near = np.maximum(near, ((dx + dy) < k * 1.9).astype(float))
    c.paint(c.chamfer_ring(0, 0, w, h, cut, rim + 1.6) * near, _rgba('#f6dc9a'))
    c.save(name)


def fx_icons(size=192):
    """Crisp vector audio-panel icons for the futuristic style (gold glyph, cyan signal accents). Drawn 4x and
    downsampled; the audio code tints them grey when muted, so they are drawn bright."""
    from PIL import ImageDraw
    S = size * 4; GOLD = (246, 220, 154, 255); DEEP = (160, 118, 52, 255); CYAN = (127, 220, 255, 255)
    def canvas(): return Image.new('RGBA', (S, S)), None
    def k(v): return v * S / 96                                       # design on a 96-unit grid
    def finish(im, name):
        glow = im.getchannel('A').filter(ImageFilter.GaussianBlur(k(2.2))).point(lambda v: int(v * .35))
        base = Image.new('RGBA', (S, S), (127, 200, 255, 0)); base.putalpha(glow)
        base.alpha_composite(im); base.resize((size, size), Image.Resampling.LANCZOS).save(ART / f'{name}.png')
    def speaker(d, x0=14):
        d.polygon([(k(x0), k(37)), (k(x0 + 13), k(37)), (k(x0 + 31), k(21)), (k(x0 + 31), k(75)), (k(x0 + 13), k(59)), (k(x0), k(59))], fill=GOLD, outline=DEEP, width=int(k(1.6)))
    def waves(d, cx=50, n=2):
        for i in range(n):
            r = 13 + i * 11
            d.arc([k(cx - r), k(48 - r), k(cx + r), k(48 + r)], -48, 48, fill=CYAN, width=int(k(5)))
    im = Image.new('RGBA', (S, S)); d = ImageDraw.Draw(im); speaker(d); waves(d); finish(im, 'gp_icon_speaker')
    im = Image.new('RGBA', (S, S)); d = ImageDraw.Draw(im)                                   # music: beamed notes
    d.polygon([(k(36), k(26)), (k(74), k(16)), (k(74), k(26)), (k(36), k(36))], fill=GOLD)
    for x, y in ((36, 26), (74, 16)): d.rectangle([k(x - 4), k(y), k(x), k(y + 42 - (16 if x == 74 else 0) + (10 if x == 74 else 0))], fill=GOLD)
    for x, y in ((27, 70), (65, 62)): d.ellipse([k(x - 10), k(y - 7), k(x + 10), k(y + 7)], fill=GOLD, outline=DEEP, width=int(k(1.4)))
    d.line([k(42), k(31), k(70), k(23)], fill=CYAN, width=int(k(2.4))); finish(im, 'gp_icon_music')
    im = Image.new('RGBA', (S, S)); d = ImageDraw.Draw(im); speaker(d, 10)                  # sfx: speaker + spark burst
    for cx, cy, r in ((66, 46, 17), (82, 26, 8)):                                          # four-point sparkles
        d.polygon([(k(cx), k(cy - r)), (k(cx + r * .28), k(cy - r * .28)), (k(cx + r), k(cy)), (k(cx + r * .28), k(cy + r * .28)),
                   (k(cx), k(cy + r)), (k(cx - r * .28), k(cy + r * .28)), (k(cx - r), k(cy)), (k(cx - r * .28), k(cy - r * .28))], fill=CYAN)
    finish(im, 'gp_icon_sfx')
    im = Image.new('RGBA', (S, S)); d = ImageDraw.Draw(im)                                   # UI: stacked layers
    for i, col in enumerate((DEEP, GOLD, CYAN)):
        y = 62 - i * 14
        d.polygon([(k(48), k(y - 14)), (k(80), k(y)), (k(48), k(y + 14)), (k(16), k(y))], fill=None if i == 2 else col, outline=col, width=int(k(4)))
    finish(im, 'gp_icon_layers')
    im = Image.new('RGBA', (S, S)); d = ImageDraw.Draw(im)                                   # close: X
    for a, b in (((28, 28), (68, 68)), ((68, 28), (28, 68))): d.line([k(a[0]), k(a[1]), k(b[0]), k(b[1])], fill=GOLD, width=int(k(8)))
    finish(im, 'gp_icon_close')


def futuristic_plates():
    """'futuristic' style: same files, sizes and nine-slice margins as plates(); only the look changes."""
    fx_plate('gp_panel', 128, 128, 13, rim=1.5)
    fx_plate('gp_panel_s', 96, 96, 10, rim=1.5)
    fx_plate('gp_card', 168, 224, (16, 6, 16, 6), rim=2, stage=True)
    fx_plate('gp_button_dark', 276, 180, (30, 12, 30, 12), rim=3)
    fx_plate('gp_button_wide', 396, 84, 18, rim=2.5)
    fx_plate('gp_octagon', 96, 96, 28, rim=3)
    fx_plate('gp_button_gold', 276, 180, (30, 12, 30, 12), rim=3, gold=True)
    fx_icons()


def plates():
    """Crisp design-system plates. Sizes are 2-3x their largest on-screen size (UI scale 1.35); buttons and cards
    are drawn at their own aspect and stretched whole, panels are nine-sliced."""
    dark_plate('gp_panel', 128, 128, 12, rim=1.5)
    dark_plate('gp_panel_s', 96, 96, 9, rim=1.5)
    dark_plate('gp_card', 168, 224, 12, rim=2, stage=True)
    dark_plate('gp_button_dark', 276, 180, 22, rim=3)
    dark_plate('gp_button_wide', 396, 84, 16, rim=2.5)
    dark_plate('gp_octagon', 96, 96, 48, rim=3)              # round icon button (toggle / close)
    gold_plate('gp_button_gold', 276, 180, 22)
    gold_plate('gp_scroll_thumb', 24, 144, 12)
    c = Canvas(24, 192); c.paint(c.cover(4, 0, 20, 192, 8), _rgba('#05060d', .75)); c.paint(c.ring(4, 0, 20, 192, 8, 1), _rgba('#9aa0b8', .22)); c.save('gp_scroll_track')
    # Header divider: gold hairline fading out to both ends with a centre diamond.
    c = Canvas(320, 12); fade = np.clip(1 - np.abs(c.x - 160) / 160, 0, 1) ** .8
    c.paint(np.clip(1 - np.abs(c.y - 6) * 2.2, 0, 1) * fade, _rgba('#d8b874', .9))
    c.paint(np.clip((5.5 - (np.abs(c.x - 160) + np.abs(c.y - 6))) * 1.5, 0, 1), _rgba('#f1d896'))
    c.save('gp_divider')
    for old in ('gp_track.png',):
        if (ART / old).exists(): (ART / old).unlink()          # superseded by gp_divider (created in this task)
    heart = Image.open(ART / 'gp_icon_heart.png').convert('RGBA')
    a = heart.getchannel('A').filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))   # removes 1-2 px bevel spikes
    heart.putalpha(Image.fromarray(np.minimum(np.asarray(heart.getchannel('A')), np.asarray(a))))
    heart.save(ART / 'gp_icon_heart.png')


STYLE = 'futuristic'   # approved 2026-12-06; 'classic' = the earlier rounded plates and Blender-rendered audio icons


def build(style=STYLE):
    (futuristic_plates if style == 'futuristic' else plates)()
    if not (ROOT / FONT).exists(): shutil.copyfile(FONT_SOURCE, ROOT / FONT)
    project, scene = read('Tower Defense.json'), read('layouts/game-scene.json')
    resources = project['resources']['resources']
    resources[:] = [r for r in resources if not r['name'].startswith('assets/ui/gameplay/')]
    for f in sorted(ART.glob('*.png')):
        p = f.relative_to(ROOT).as_posix()
        resources.append({'name': p, 'file': p, 'kind': 'image', 'smoothed': True, 'userAdded': True, 'metadata': ''})
    if not any(r['name'] == FONT for r in resources):
        resources.append({'file': FONT, 'kind': 'font', 'metadata': '', 'name': FONT, 'userAdded': True})
    names = {r['name'] for r in resources}
    for p in (CAMPAIGN + 'ui_icon_gold.png', CAMPAIGN + 'ui_icon_waves.png', FONT): assert p in names, p
    objects = {o['name']: o for o in scene['objects']}

    def sprite_anim(name, image):
        a = copy.deepcopy(objects['AudioSpeaker']['animations'][0]); a['name'] = name
        a['directions'][0]['sprites'] = a['directions'][0]['sprites'][:1]; a['directions'][0]['sprites'][0]['image'] = image
        return a

    def set_anims(obj, pairs):
        """Replace images in place (instances may refer to animations by index), append new animation names."""
        anims = objects[obj]['animations']
        for n, image in pairs:
            hit = next((a for a in anims if a['name'] == n), None)
            if hit:
                for d in hit['directions']:
                    d['sprites'] = d['sprites'][:1]; d['sprites'][0]['image'] = image
            else: anims.append(sprite_anim(n, image))

    def panel(obj, image, l, t, r, b):
        objects[obj].update(texture=image, leftMargin=l, topMargin=t, rightMargin=r, bottomMargin=b, tiled=False)

    def new(name, template, **fields):
        o = copy.deepcopy(objects[template])
        o.update(name=name, persistentUuid=str(uuid.uuid5(uuid.NAMESPACE_URL, 'starfall-bastion/' + name)), variables=[], behaviors=[], effects=[], **fields)
        scene['objects'][:] = [x for x in scene['objects'] if x['name'] != name] + [o]
        objects[name] = o
        return o

    # Nine-slice plates (margins in texture pixels; ornaments sit inside them).
    panel('TowerShopBox', rel('gp_panel'), 20, 20, 20, 20)
    panel('ShopFooterFrame', rel('gp_panel_s'), 14, 14, 14, 14)
    panel('HUDPanel', rel('gp_panel_s'), 14, 14, 14, 14)
    panel('AudioPanel', rel('gp_panel_s'), 14, 14, 14, 14)
    panel('AssetCardPanel', rel('gp_card'), 0, 0, 0, 0)            # rendered at the card aspect: stretched whole
    panel('ShopIndexButton', rel('gp_button_dark'), 0, 0, 0, 0)     # 184x120 render for the 92x60 button
    panel('ShopPlayButton', rel('gp_button_gold'), 0, 0, 0, 0)
    panel('ShopHeaderPlaque', rel('gp_divider'), 0, 0, 0, 0)
    # Icons: the HUD keeps its animation names (Coin / Heart / Flag), only the art changes.
    set_anims('HUDIcon', [('Coin', CAMPAIGN + 'ui_icon_gold.png'), ('Heart', rel('gp_icon_heart')), ('Flag', CAMPAIGN + 'ui_icon_waves.png')])
    set_anims('ShopCoin', [('Coin', CAMPAIGN + 'ui_icon_gold.png')])
    set_anims('ShopPlayIcon', [('Play', rel('gp_icon_play')), ('Manual', rel('gp_icon_play')), ('Fast', rel('gp_icon_fast')), ('Auto', rel('gp_icon_auto'))])
    set_anims('Index_logo', [('Index', rel('gp_icon_archive'))])
    set_anims('AudioSpeaker', [('Bar', rel('gp_icon_speaker'))])
    set_anims('ShopScrollTrack', [('Track', rel('gp_scroll_track'))])
    set_anims('ShopScrollThumb', [('Track', rel('gp_scroll_thumb'))])
    # Presentation-only additions.
    new('UIOctagon', 'AudioSpeaker', animations=[sprite_anim('Frame', rel('gp_octagon'))])
    new('AudioIcon', 'AudioSpeaker', animations=[sprite_anim(n, rel(i)) for n, i in (('Master', 'gp_icon_speaker'), ('Music', 'gp_icon_music'),
                                                                                    ('SFX', 'gp_icon_sfx'), ('UI', 'gp_icon_layers'), ('Close', 'gp_icon_close'))])
    new('UISliderHandle', 'AudioSpeaker', animations=[sprite_anim('Handle', rel('gp_handle'))])
    new('AudioButtonFrame', 'AudioPanel', texture=rel('gp_button_wide'), leftMargin=0, topMargin=0, rightMargin=0, bottomMargin=0)
    new('ShopIndexLabel', 'ShopPlayLabel')
    # Selection outline (driven by the native placement events) in antique gold instead of cyan.
    for e in objects['TileType_Button'].get('effects', []):
        if e['name'] == 'Outline': e['stringParameters']['color'] = '241;214;150'; e['doubleParameters'].update(thickness=1.5, padding=2)
    # One clean modern typeface for every gameplay HUD / shop / audio label.
    for name in ('AssetPanelTitle', 'AssetPanelSubtitle', 'ShopPlayLabel', 'ShopSpeedBadge', 'ShopIndexLabel', 'MoneyText', 'LivesText', 'WaveText',
                 'AssetTowerLabel', 'AssetTowerPrice', 'AudioText'):
        o = objects[name]; o['font'] = FONT
        if isinstance(o.get('content'), dict): o['content']['font'] = FONT
    folder = next(f for f in scene['objectsFolderStructure']['children'] if f.get('folderName') == '02_UI') if any(f.get('folderName') == '02_UI' for f in scene['objectsFolderStructure']['children']) else None
    listed = set()

    def walk(f):
        if 'objectName' in f: listed.add(f['objectName'])
        for c in f.get('children', []): walk(c)
    walk(scene['objectsFolderStructure'])
    extra = [{'objectName': n} for n in ('UIOctagon', 'AudioIcon', 'UISliderHandle', 'AudioButtonFrame', 'ShopIndexLabel') if n not in listed]
    if extra:
        (folder['children'] if folder else scene['objectsFolderStructure']['children']).extend(extra)
    # Wave banner sits under the HUD: account for the UI layer scale (HUD height is in UI units).
    old = 'const screenX=(right-width)/2,screenY=16+get("HUDPanel")[0].getHeight()+8;'
    for ev in scene['events']:
        for child in ev.get('events', []):
            for sub in child.get('events', []):
                code = sub.get('inlineCode')
                if isinstance(code, list) and old in code:
                    code[code.index(old)] = 'const screenX=(right-width)/2,screenY=16+get("HUDPanel")[0].getHeight()*ui.getCameraZoom()+8;'
    # Runtime: presentation layer right after the native shop refresh.
    mapping = read('tools/source-mapping.json'); file = 'gameplay-ui-runtime.js'
    if not any(m[2] == file for m in mapping):
        group = scene['events'][12]; group['events'].append({'type': 'BuiltinCommonInstructions::JsCode', 'parameterObjects': '', 'useStrict': True, 'inlineCode': []})
        mapping.append([12, [len(group['events']) - 1], file])
    for index, children, name in mapping:
        if name != file: continue
        event = scene['events'][index]
        for c in children: event = event['events'][c]
        event['inlineCode'] = (ROOT / 'tools' / file).read_text(encoding='utf-8-sig').splitlines()
    save('Tower Defense.json', project); save('layouts/game-scene.json', scene); save('tools/source-mapping.json', mapping)
    print('gameplay UI registered:', len(list(ART.glob('*.png'))), 'images')


if __name__ == '__main__':
    import sys
    if '--plates-only' in sys.argv:          # restyle the PNGs only (no project changes): --style futuristic | classic
        style = sys.argv[sys.argv.index('--style') + 1] if '--style' in sys.argv else STYLE
        (futuristic_plates if style == 'futuristic' else plates)(); print('plates:', style)
    else:
        build()
