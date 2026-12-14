"""JACK, THE UNDEAD COMMANDER drawn as original pixel art (user, 2026-12-14). Used by tools/build-jack.py.

Laid out on the grid of Warden, Astra and Command, but rasterised twice as fine by tools/boss_rig.py (user: bosses cooler and
less pixelated than the characters, still pixel art): one Warden pixel is 2 x 2 Jack pixels. Hard edges, light from the upper left.

He is a posed rig, not free-hand frames: every frame draws the same armour parts from the same tables, so the armour cannot
change between frames and the feet stay on one ground line. Cells are 96x96 native, ground contact at (48, 84).

Two pictures per frame: the colour frame, and a glow frame with only the burning cracks, eyes and flames. The game adds the
glow frame on top with a pulsing strength (tools/jack-runtime.js), so the lava breathes without redrawing anything.

    python tools/jack_pixel_art.py OUT_DIR     contact sheets for review only
"""
import importlib.util, math, sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from boss_rig import FineRig
_s = importlib.util.spec_from_file_location('prologue_art', ROOT / 'tools/build-prologue-art.py'); _art = importlib.util.module_from_spec(_s); _s.loader.exec_module(_art)
LINE = _art.C['line']
W, H, GX, GY, SCALE = 96, 96, 48, 84, 2

COAL, GUN, ASH, SILVER, SHINE = (40, 38, 47), (64, 64, 75), (95, 95, 107), (138, 140, 150), (190, 192, 200)
VOID, SKIN = (15, 11, 17), (24, 19, 24)
CLOAK, CLOAK_H, CLOAK_S = (34, 26, 36), (54, 41, 54), (22, 16, 24)
RED, CRIM, ORANGE, AMBER, HOT = (112, 16, 22), (186, 30, 26), (246, 98, 28), (255, 178, 64), (255, 238, 170)
BONE = (84, 72, 76)

DIRS = ['Down', 'Left', 'Right', 'Up']
# mode -> frames. Loop: Idle, Move, Kneel and the tail of PortalCast (tools/jack-config.json Animations has the timing).
MODES = {'Idle': 6, 'Move': 8, 'Entrance': 8, 'Attack': 8, 'Cast': 8, 'Summon': 8, 'Hit': 2, 'Phase': 8, 'Defeat': 8, 'Kneel': 4, 'PortalCast': 8, 'Rise': 4}


class Rig(_art.Canvas):
    """Canvas that remembers which pixels burn. Painting armour over a crack puts it out."""
    def __init__(self, w=W, h=H):
        super().__init__(w, h); self.glow = {}

    def set(self, x, y, c):
        x, y = math.floor(x + .5), math.floor(y + .5)
        if 0 <= x < self.w and 0 <= y < self.h and c is not None: self.px[y][x] = c; self.glow.pop((x, y), None)

    def burn(self, x, y, c):
        x, y = math.floor(x + .5), math.floor(y + .5)
        if 0 <= x < self.w and 0 <= y < self.h: self.px[y][x] = c; self.glow[(x, y)] = c

    def poly(self, pts, c):
        m = Image.new('1', (self.w, self.h)); ImageDraw.Draw(m).polygon([(round(x), round(y)) for x, y in pts], fill=1, outline=1); p = m.load()
        for y in range(self.h):
            for x in range(self.w):
                if p[x, y]: self.set(x, y, c)

    def line(self, a, b, c, w=1, burn=False):
        n = max(1, int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))))
        for i in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            for k in range(w):
                for j in range(w if w > 1 else 1):
                    (self.burn if burn else self.set)(x + k - (w - 1) / 2, y + j - (w - 1) / 2, c)

    def glow_image(self, scale):
        im = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0)); p = im.load()
        for (x, y), c in self.glow.items(): p[x, y] = (*c, 255)
        return im.resize((self.w * scale, self.h * scale), Image.NEAREST)

    def flipped(self):
        m = Rig(self.w, self.h); m.px = [list(reversed(r)) for r in self.px]; m.glow = {(self.w - 1 - x, y): c for (x, y), c in self.glow.items()}; return m


def crack(cv, pts, phase, heat):
    """A lava crack: a hot bead travels along the line each loop; heat 0..1 lifts the whole ramp."""
    if isinstance(cv, FineRig): return cv.vein(pts, phase, heat, [(62, 12, 18), RED, CRIM, ORANGE, AMBER, HOT])
    ramp = [RED, CRIM, ORANGE, AMBER, HOT]; path = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(round(max(abs(b[0] - a[0]), abs(b[1] - a[1])))))
        path += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    path.append(pts[-1]); L = max(6, len(path))
    for i, (x, y) in enumerate(path):
        d = abs(((i / L - phase + .5) % 1) - .5) * 2            # 0 at the bead, 1 far from it
        v = 1.25 + (1 - d) * 1.7 + heat * 1.5 - (.6 if i in (0, len(path) - 1) else 0)
        cv.burn(x, y, ramp[max(0, min(4, int(v)))])


def limb(cv, a, b, r0, r1, c, lit, dark):
    """Plated limb: tapered, lit on its left edge, shaded on its right."""
    if isinstance(cv, FineRig): return cv.taper(a, b, r0, r1, c, lit, dark)
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) * 1.6))
    for i in range(n + 1):
        t = i / n; x, y, r = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, r0 + (r1 - r0) * t
        for dy in range(-int(r), int(r) + 1):
            for dx in range(-int(r), int(r) + 1):
                if dx * dx + dy * dy <= r * r + .6: cv.set(x + dx, y + dy, lit if dx < -r * .35 and dy < r * .5 else dark if dx > r * .45 else c)


def elbow(a, b, bend):
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy) or 1
    return mx - dy / n * bend, my + dx / n * bend


def sword(cv, hand, ang, heat, phase, trail=0):
    """Greatsword of dark metal. ang in degrees: 0 up, 90 right, 180 down."""
    r = math.radians(ang); u = (math.sin(r), -math.cos(r)); v = (-u[1], u[0])
    at = lambda l, s: (hand[0] + u[0] * l + v[0] * s, hand[1] + u[1] * l + v[1] * s)
    if trail:                                                  # swing arc behind the blade
        done = {}
        for k in range(1, 140):
            a = math.radians(ang - trail * k * .5); q = (math.sin(a), -math.cos(a)); f = k / 140
            for l in range(int(14 + 14 * f), int(36 - 3 * f)): done.setdefault((math.floor(hand[0] + q[0] * l + .5), math.floor(hand[1] + q[1] * l + .5)), f + (36 - l) * .02)
        for (xx, yy), f in done.items(): cv.burn(xx, yy, HOT if f < .14 else AMBER if f < .32 else ORANGE if f < .6 else CRIM if f < .85 else RED)
    cv.line(at(-6, 0), at(3, 0), BONE, 2); cv.poly([at(-8, -1), at(-6, -1.6), at(-6, 1.6), at(-8, 1)], SILVER)
    cv.poly([at(6, -2.6), at(30, -2.2), at(36, .4), at(30, 2.4), at(6, 2.6)], GUN)
    cv.line(at(6, -2), at(30, -1.8), SILVER); cv.line(at(7, 2), at(31, 1.8), COAL); cv.set(*at(34, 0), SHINE); cv.line(at(22, -2), at(29, -1.8), SHINE)
    crack(cv, [at(7, 0), at(13, .6), at(17, -.6), at(24, .5), at(28, 0)], phase, heat - .2)
    cv.poly([at(3.4, -6), at(5.8, -5), at(5.8, 5), at(3.4, 6), at(4, 0)], ASH); cv.line(at(5, -5), at(5, 5), SILVER); cv.burn(*at(4.6, 0), ORANGE if heat < .5 else AMBER)


def gauntlet(cv, p, side=0):
    cv.ellipse(p[0], p[1], 2.7, 2.5, GUN, COAL, ASH); cv.set(p[0] - 1, p[1] - 1, SILVER)


def arm(cv, sh, hand, bend, phase, heat, far=False):
    e = elbow(sh, hand, bend); base, lit, dark = (COAL, GUN, VOID) if far else (GUN, ASH, COAL)
    limb(cv, sh, e, 2.2, 1.9, SKIN, COAL, VOID); limb(cv, e, hand, 2.5, 2.8, base, lit, dark)
    cv.set(e[0], e[1], SILVER); cv.set(e[0] - 1, e[1], ASH)
    crack(cv, [(sh[0], sh[1] + 1), (e[0] + .6, e[1] - 1), (e[0] - .4, e[1] + 1), (hand[0], hand[1] - 2)], phase, heat)
    gauntlet(cv, hand)


def pauldron(cv, x, y, s, phase, heat, back=False):
    """Layered shoulder plate with one upswept spike; s = -1 left, +1 right."""
    cv.poly([(x + s * 3, y - 4), (x + s * 8, y - 10), (x + s * 7, y - 3)], ASH); cv.set(x + s * 7.4, y - 9, SHINE)
    cv.ellipse(x, y, 7, 5.4, GUN, COAL, ASH)
    cv.line((x - 5, y - 2), (x - 1, y - 5), SILVER); cv.line((x - 6, y + 3), (x + 6, y + 3), COAL); cv.line((x - 5, y + 4), (x + 5, y + 4), ASH); cv.line((x - 4, y + 5), (x + 4, y + 5), COAL)
    if not back:
        crack(cv, [(x - s * 5, y - 2), (x - s * 2, y), (x + s * 1, y - 2), (x + s * 4, y + 1)], phase, heat); cv.burn(x - s * 1, y + 2, CRIM)
    else: crack(cv, [(x - s * 4, y + 1), (x, y - 1), (x + s * 3, y + 1)], phase, heat - .3)


def boot(cv, x, y, side, lift=0, far=False):
    y -= lift; c, l, d = (COAL, GUN, VOID) if far else (GUN, ASH, COAL)
    if side: cv.poly([(x - 6, y), (x - 5, y - 2), (x - 2, y - 4), (x + 3, y - 4), (x + 3, y)], c); cv.line((x - 4, y - 2), (x - 1, y - 3), l); cv.line((x - 6, y), (x + 3, y), d)
    else: cv.poly([(x - 4, y), (x - 3, y - 4), (x + 3, y - 4), (x + 4, y)], c); cv.line((x - 3, y - 2), (x - 1, y - 4), l); cv.line((x - 4, y), (x + 4, y), d); cv.line((x, y - 3), (x, y - 1), d)


def leg(cv, hip, foot, lift, side, phase, heat, far=False, bend=0):
    y = foot[1] - lift; k = elbow(hip, (foot[0], y - 3), bend); c, l, d = (COAL, GUN, VOID) if far else (GUN, ASH, COAL)
    limb(cv, hip, k, 2.9, 2.6, SKIN if far else COAL, GUN, VOID); limb(cv, k, (foot[0], y - 3), 2.8, 2.5, c, l, d)
    cv.ellipse(k[0], k[1], 2.8, 2.4, c, d, SILVER if not far else ASH)
    boot(cv, foot[0], foot[1], side, lift, far)
    crack(cv, [(k[0] + 1, k[1]), (k[0] - 1, k[1] + 3), (foot[0] + 1, y - 5), (foot[0], y - 2)], phase, heat - (.3 if far else 0))


def cloak(cv, kind, o, sway, phase, heat, low):
    """Heavy torn cloak with a burning hem. kind: front (seen behind him), back, side."""
    x, y = o; hem = GY - low
    if kind == 'side':
        top = [(x - 1, y - 2), (x + 6, y - 1)]; far, n = 15 + sway * 2.4, 8
        pts = [(x + 2 + (far - 2) * k / (n - 1), hem - 1 - abs(math.sin(k * 2.1 + 1)) * 6 - k * .5 * max(0, sway)) for k in range(n)]
        cv.poly([top[0], *pts[:1], *pts[1:], (x + 11 + sway, y + 12), top[1]], CLOAK)
        cv.poly([(x + 3, y), (x + 6, y), (x + 10 + sway, y + 14), (x + 9 + sway * 1.6, hem - 8), (x + 6, hem - 9)], CLOAK_H)
        cv.line((x + 8, y + 6), (x + 12 + sway * 1.7, hem - 6), CLOAK_S)
    else:
        w0, w1, n = 11, 17, 10
        pts = [(x - w1 + 2 * w1 * k / (n - 1) + sway * (1 if kind == 'front' else 1.3), hem - 1 - (k * 37 % 5) * 1.3 - abs(k - 4.5) * .5) for k in range(n)]
        cv.poly([(x - w0, y), *pts, (x + w0, y)], CLOAK)
        if kind == 'back':
            for k, c in ((-8, CLOAK_H), (-3, CLOAK_S), (2, CLOAK_H), (7, CLOAK_S)): cv.poly([(x + k, y + 2), (x + k + 1, y + 2), (x + k * 1.45 + 2 + sway, hem - 9), (x + k * 1.45 + sway, hem - 9)], c)
            crack(cv, [(x - 4, y + 7), (x - 6, y + 13), (x - 4 + sway * .5, y + 18), (x - 7 + sway, hem - 9)], phase, heat - .2)
            crack(cv, [(x + 6, y + 10), (x + 5, y + 15), (x + 8 + sway, hem - 10)], phase + .4, heat - .3)
    for k, p in enumerate(pts):                                # burning hem: embers creep along the torn edge
        q = math.sin(k * 1.9 + phase * math.tau)
        if q > -.35 - heat * .5:
            cv.burn(p[0], p[1], AMBER if q > .72 else ORANGE if q > .2 else CRIM); cv.burn(p[0] + (1 if k % 2 else -1), p[1] - 1, CRIM if q > .2 else RED)
            if q > .6: cv.burn(p[0], p[1] - 2, ORANGE); cv.burn(p[0] + sway * .5, p[1] - 5 - int(phase * 6) % 3, CRIM)


def horns(cv, x, y, kind):
    if kind == 'side':
        for dx, c, l in ((2, COAL, GUN), (0, GUN, SILVER)):
            cv.poly([(x + dx, y - 6), (x + dx + 4, y - 9), (x + dx + 12, y - 13), (x + dx + 16, y - 18), (x + dx + 14, y - 11), (x + dx + 5, y - 5)], c); cv.line((x + dx + 2, y - 8), (x + dx + 12, y - 13), l)
        cv.poly([(x - 3, y - 7), (x - 1, y - 13), (x + 2, y - 8)], ASH)
    else:
        for s in (-1, 1):
            cv.poly([(x + s * 4, y - 6), (x + s * 7, y - 10), (x + s * 9, y - 18), (x + s * 12, y - 10), (x + s * 8, y - 4)], GUN if s < 0 else COAL)
            cv.line((x + s * 7, y - 9), (x + s * 9, y - 17), SILVER if s < 0 else ASH); cv.set(x + s * 9, y - 18, SHINE)
        cv.poly([(x - 2, y - 7), (x, y - 14), (x + 2, y - 7)], ASH); cv.set(x, y - 13, SHINE)


def helmet(cv, view, x, y, phase, heat, jaw=0, eyes=1):
    """Long closed helm, sharp beaked visor, black hollow, burning eyes; the neck crack climbs into it."""
    eye = [RED, ORANGE, AMBER, HOT][max(0, min(3, int(round(eyes + heat))))]
    if view == 'Up':
        horns(cv, x, y, 'front'); cv.poly([(x - 7, y - 3), (x - 5, y - 8), (x, y - 10), (x + 5, y - 8), (x + 7, y - 3), (x + 6, y + 6), (x, y + 8), (x - 6, y + 6)], GUN)
        cv.poly([(x - 6, y - 3), (x - 4, y - 7), (x - 1, y - 9), (x - 1, y + 6), (x - 5, y + 5)], ASH); cv.line((x, y - 10), (x, y + 7), SILVER); cv.line((x - 6, y + 4), (x + 6, y + 4), COAL)
        crack(cv, [(x + 3, y + 8), (x + 2, y + 4), (x + 4, y), (x + 2, y - 4)], phase, heat - .1); return
    if view == 'Down':
        horns(cv, x, y, 'front')
        cv.poly([(x - 7, y - 3), (x - 5, y - 8), (x, y - 10), (x + 5, y - 8), (x + 7, y - 3), (x + 7, y + 4), (x + 4, y + 8), (x - 4, y + 8), (x - 7, y + 4)], GUN)
        cv.poly([(x - 6, y - 3), (x - 4, y - 7), (x - 1, y - 9), (x - 1, y - 3)], ASH); cv.line((x - 5, y - 5), (x - 2, y - 8), SILVER); cv.poly([(x + 4, y - 7), (x + 7, y - 3), (x + 7, y + 4), (x + 5, y + 6), (x + 5, y - 2)], COAL)
        cv.poly([(x - 6, y - 2), (x - 1, y), (x + 1, y), (x + 6, y - 2), (x + 5, y + 2), (x + 1, y + 3), (x - 1, y + 3), (x - 5, y + 2)], VOID)          # face hollow
        cv.poly([(x - 5, y + 3), (x - 1, y + 2), (x - 1, y + 7 + jaw)], ASH); cv.poly([(x + 5, y + 3), (x + 1, y + 2), (x + 1, y + 7 + jaw)], COAL)
        if jaw: cv.rect(x - 3, y + 6, x + 3, y + 6 + jaw, VOID); cv.burn(x - 1, y + 6 + jaw, CRIM); cv.burn(x + 1, y + 6 + jaw, ORANGE)
        cv.poly([(x - 1, y - 1), (x + 1, y - 1), (x + 1, y + 8), (x, y + 11), (x - 1, y + 8)], ASH); cv.line((x, y - 9), (x, y + 8), SILVER); cv.set(x, y + 10, SHINE)   # ridge and beak
        for s in (-1, 1):
            cv.burn(x + s * 3, y + 1, eye); cv.burn(x + s * 4, y, eye)
            if eyes + heat > .6: cv.burn(x + s * 2, y + 1, ORANGE); cv.burn(x + s * 5, y - 1, CRIM)
        crack(cv, [(x + 4, y + 8), (x + 5, y + 5), (x + 3, y + 4), (x + 6, y + 1), (x + 5, y - 3), (x + 3, y - 5), (x + 4, y - 8)], phase, heat)
        crack(cv, [(x - 4, y + 8), (x - 5, y + 5), (x - 4, y + 4)], phase + .3, heat); crack(cv, [(x - 3, y - 4), (x - 4, y - 7)], phase + .6, heat - .2); return
    horns(cv, x, y, 'side')                                    # Left profile
    cv.poly([(x - 6, y - 4), (x - 3, y - 9), (x + 3, y - 9), (x + 7, y - 5), (x + 7, y + 4), (x + 4, y + 8), (x - 3, y + 7), (x - 6, y + 3)], GUN)
    cv.poly([(x - 5, y - 4), (x - 3, y - 8), (x + 2, y - 8), (x - 1, y - 4)], ASH); cv.line((x - 4, y - 6), (x + 1, y - 8), SILVER); cv.poly([(x + 4, y - 4), (x + 7, y - 4), (x + 7, y + 4), (x + 4, y + 7)], COAL)
    cv.poly([(x - 7, y - 3), (x - 1, y - 2), (x - 1, y + 2), (x - 6, y + 2)], VOID)
    if jaw: cv.poly([(x - 7, y + 4), (x - 1, y + 3), (x - 1, y + 6 + jaw), (x - 6, y + 5 + jaw)], VOID); cv.burn(x - 4, y + 5 + jaw, ORANGE)
    cv.poly([(x - 8, y - 2), (x - 5, y - 3), (x - 7, y + 2), (x - 11, y + 6)], ASH); cv.line((x - 7, y - 1), (x - 11, y + 5), SILVER); cv.set(x - 11, y + 6, SHINE)   # beak
    cv.poly([(x - 8, y + 3), (x - 1, y + 2), (x + 1, y + 6 + jaw), (x - 5, y + 7 + jaw)], GUN); cv.line((x - 7, y + 4), (x - 2, y + 3), ASH)
    cv.burn(x - 4, y, eye); cv.burn(x - 3, y - 1, eye); cv.burn(x - 2, y - 1, ORANGE if eyes + heat > .6 else RED)
    crack(cv, [(x + 2, y + 8), (x + 1, y + 5), (x + 3, y + 3), (x + 1, y + 1), (x + 3, y - 2), (x + 1, y - 5), (x + 3, y - 8)], phase, heat); crack(cv, [(x + 5, y + 5), (x + 4, y + 2), (x + 6, y - 1)], phase + .4, heat - .2)


def torso(cv, view, x, y, phase, heat):
    """y = shoulder line; chest 15 high."""
    if view in ('Left', 'Right'):
        cv.poly([(x - 6, y), (x + 5, y - 1), (x + 5, y + 10), (x + 4, y + 15), (x - 4, y + 15), (x - 7, y + 7)], GUN); cv.poly([(x - 5, y + 1), (x - 1, y), (x - 2, y + 9), (x - 6, y + 7)], ASH); cv.line((x - 5, y + 1), (x - 6, y + 6), SILVER)
        cv.rect(x - 5, y + 11, x + 4, y + 12, COAL); cv.rect(x - 5, y + 14, x + 5, y + 15, COAL); cv.set(x - 5, y + 14, SILVER)
        crack(cv, [(x - 2, y + 13), (x - 4, y + 9), (x - 2, y + 7), (x - 4, y + 4), (x - 2, y + 1), (x - 1, y - 3)], phase, heat); crack(cv, [(x - 4, y + 4), (x - 6, y + 3)], phase + .5, heat); return
    cv.poly([(x - 10, y), (x + 10, y), (x + 9, y + 8), (x + 6, y + 15), (x - 6, y + 15), (x - 9, y + 8)], GUN)
    if view == 'Up': cv.line((x, y), (x, y + 14), COAL); return
    cv.poly([(x - 9, y + 1), (x - 1, y + 1), (x - 1, y + 9), (x - 7, y + 8)], ASH); cv.line((x - 9, y + 1), (x - 2, y + 1), SILVER); cv.line((x - 9, y + 2), (x - 8, y + 6), SILVER); cv.poly([(x + 5, y + 2), (x + 9, y + 1), (x + 8, y + 8), (x + 4, y + 9)], COAL)
    cv.line((x, y + 1), (x, y + 10), COAL); cv.line((x - 7, y + 9), (x - 1, y + 10), COAL); cv.line((x + 1, y + 10), (x + 7, y + 9), COAL)
    cv.line((x - 6, y + 11), (x + 6, y + 11), ASH); cv.line((x - 6, y + 12), (x + 6, y + 12), COAL)                      # plated waist
    cv.rect(x - 6, y + 14, x + 6, y + 15, COAL); cv.rect(x - 1, y + 13, x + 1, y + 16, SILVER); cv.burn(x, y + 14, ORANGE)
    cv.set(x - 5, y + 5, SILVER); cv.set(x - 4, y + 4, SILVER); cv.set(x - 4, y + 6, COAL)                                # old engraving
    # main fracture: heart -> breast -> collar -> neck (the helmet continues it), with branches to both shoulders and the waist
    crack(cv, [(x + 2, y + 8), (x + 1, y + 6), (x + 3, y + 4), (x + 2, y + 2), (x + 3, y - 1), (x + 4, y - 4)], phase, heat + .15)
    crack(cv, [(x + 1, y + 6), (x - 2, y + 5), (x - 3, y + 3), (x - 6, y + 2), (x - 9, y)], phase + .25, heat); crack(cv, [(x + 3, y + 4), (x + 6, y + 5), (x + 8, y + 2)], phase + .5, heat)
    crack(cv, [(x + 2, y + 8), (x, y + 10), (x + 2, y + 12), (x - 1, y + 13)], phase + .75, heat); crack(cv, [(x - 2, y + 5), (x - 4, y + 8), (x - 3, y + 11)], phase + .6, heat - .15)
    cv.burn(x + 2, y + 7, AMBER); cv.burn(x + 1, y + 7, ORANGE); cv.burn(x + 2, y + 6, HOT if heat > .4 else AMBER)


def skirt(cv, view, x, y, phase, heat):
    if view in ('Left', 'Right'): cv.poly([(x - 5, y), (x + 5, y), (x + 6, y + 7), (x + 1, y + 9), (x - 5, y + 7)], COAL); cv.line((x - 4, y + 1), (x - 4, y + 6), GUN); cv.line((x + 1, y + 1), (x + 1, y + 8), GUN); crack(cv, [(x - 1, y + 1), (x - 2, y + 4), (x, y + 7)], phase, heat); return
    cv.poly([(x - 7, y), (x - 2, y), (x - 3, y + 8), (x - 8, y + 6)], GUN); cv.poly([(x + 2, y), (x + 7, y), (x + 8, y + 6), (x + 3, y + 8)], COAL); cv.poly([(x - 2, y), (x + 2, y), (x + 2, y + 7), (x, y + 10), (x - 2, y + 7)], CLOAK)
    cv.line((x - 7, y + 1), (x - 7, y + 5), ASH)
    if view == 'Down': crack(cv, [(x - 5, y + 1), (x - 6, y + 3), (x - 4, y + 6)], phase, heat); crack(cv, [(x + 5, y + 1), (x + 4, y + 4), (x + 6, y + 6)], phase + .5, heat)
    cv.burn(x, y + 9, CRIM)


def flames(cv, x, y, n, size, phase, seed=0):
    """Small pixel flames (aura, palm fire)."""
    for k in range(n):
        a = k * 2.4 + seed; h = size * (.55 + .45 * math.sin(a * 3 + phase * math.tau)); px = x + math.cos(a) * size * .8
        for j in range(int(h) + 1):
            t = j / max(1, h); cv.burn(px + math.sin(phase * math.tau + j + k) * .8, y - j, HOT if t < .25 else AMBER if t < .5 else ORANGE if t < .8 else CRIM)


def fireball(cv, x, y, r, phase):
    for yy in range(int(y - r - 2), int(y + r + 3)):
        for xx in range(int(x - r - 2), int(x + r + 3)):
            d = math.hypot(xx - x, yy - y) + .4 * math.sin(math.atan2(yy - y, xx - x) * 7 + phase * math.tau)
            if d <= r: cv.burn(xx, yy, HOT if d < r * .4 else AMBER if d < r * .66 else ORANGE if d < r * .88 else CRIM)


# ---------------------------------------------------------------- poses
def pose(**k):
    """hand = sword hand, free = empty hand (both from the shoulder-line centre); drop lowers hips and shoulders (kneeling)."""
    p = dict(bob=0, lean=0, drop=0, head=(0, 0), fl=(0, 0), fr=(0, 0), hand=(-15, 12), ang=-124, free=(13, 12), sway=0, heat=0., eyes=1, jaw=0, kneel=0, trail=0, palm=0, aura=0, swordin=False); p.update(k); return p


def mix(a, b, t):
    out = dict(a)
    for k, v in b.items():
        u = a[k]; out[k] = tuple(x + (y - x) * t for x, y in zip(u, v)) if isinstance(v, tuple) else v if isinstance(v, bool) or k in ('trail', 'palm', 'aura') else u + (v - u) * t
    return out


def key(keys, i):
    """keys = [(frame, pose)]; linear in-between."""
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if a <= i <= b: return mix(p, q, (i - a) / max(1, b - a))
    return keys[-1][1]


STAND = pose()
READY = pose(hand=(-15, 8), ang=-24, free=(12, 9), fl=(-2, 0), fr=(2, 0), lean=0, heat=.1)
KNEEL = pose(drop=11, kneel=1, hand=(-14, 5), ang=-181, free=(11, 13), head=(1, 5), heat=-.6, eyes=.2, swordin=True)
GUARDHIGH = pose(hand=(-12, -12), ang=8, free=(12, 6), heat=.5, head=(0, -1), fl=(-2, 0), fr=(2, 0))


def frame_pose(mode, i, side):
    w = math.tau * i / MODES[mode]
    if mode == 'Idle': return pose(bob=[0, 0, 1, 1, 1, 0][i], sway=math.sin(w) * 1.2, heat=.12 * math.sin(w), hand=(-15, 12 + [0, 0, 0, 1, 0, 0][i]))
    if mode == 'Move':                                         # contact - down - pass - up, twice; the planted foot slides back evenly
        st, up = [], []
        for off in (0, .5):
            t = (i / 8 + off) % 1
            if t < .5: st.append(6 - 24 * t); up.append(0)
            else: st.append(-6 + 24 * (t - .5)); up.append(round(4 * math.sin((t - .5) * math.tau)))
        b = [1, 1, 0, 0, 1, 1, 0, 0][i]
        if side: return pose(bob=b, lean=-1, fl=(-st[0], up[0]), fr=(-st[1], up[1]), hand=(-9 + st[1] * .25, 10), ang=-58 + st[1], free=(4 + st[0] * .5, 12), sway=1.6 + math.sin(w * 2), heat=.1)
        return pose(bob=b, fl=(0, up[0] + (0 if up[0] else 0)), fr=(0, up[1]), lean=[1, 1, 0, -1, -1, -1, 0, 1][i], hand=(-15, 11 + [0, 1, 1, 0, 0, -1, -1, 0][i]), ang=-124, free=(13, 12 - [0, 1, 1, 0, 0, -1, -1, 0][i]), sway=math.sin(w) * 2, heat=.1)
    if mode == 'Entrance':
        a = pose(drop=5, lean=-1, head=(0, 5), hand=(-13, 6), ang=-134, free=(9, 14), heat=-.8, eyes=0, sway=-2)
        return key([(0, a), (2, dict(a, fl=(-5 if side else -3, 0), sway=2)), (4, pose(drop=1, head=(0, 2), heat=-.2, eyes=.6, sway=1)), (5, pose(heat=.3, eyes=1.4)), (7, pose(heat=.8, eyes=2, head=(0, -1), free=(14, 9), aura=1))], i)
    if mode == 'Attack':
        wind = pose(hand=(8, -11) if side else (-13, -10), ang=62 if side else -28, free=(-5, 8) if side else (10, 4), lean=2 if side else -1, sway=-1, heat=.5, fl=(2, 0), fr=(2, 0))
        hit = pose(hand=(-9, 8) if side else (4, 8), ang=-112 if side else 138, free=(6, 8) if side else (13, 8), lean=-2 if side else 1, sway=4, heat=.9, jaw=1, fl=(-5, 0) if side else (-2, 0), drop=3)
        if i == 3: return dict(mix(wind, hit, .62), trail=-1 if side else 1, jaw=1)
        if i == 4: return dict(hit, trail=-1 if side else 1)
        return key([(0, READY), (2, wind), (5, hit), (7, READY)], i)
    if mode == 'Cast':
        up = pose(free=(-11, -7) if side else (14, -12), hand=(6, 8) if side else (-15, 12), ang=-70 if side else -124, heat=.8, head=(0, -1), sway=1)
        if i <= 1: return key([(0, STAND), (2, up)], i)
        if i <= 4: return dict(up, palm=i - 1, heat=.5 + .15 * i, jaw=int(i == 4))
        if i == 5: return pose(free=(-16, 2) if side else (11, 6), hand=(7, 9) if side else (-14, 10), ang=-78 if side else -118, lean=-4 if side else 1, drop=2, heat=1, jaw=1, sway=4)
        return key([(5, pose(free=(-14, 4) if side else (11, 7), heat=.6, lean=-2)), (8, STAND)], i)
    if mode == 'Summon':
        raise_ = dict(GUARDHIGH, hand=(-4, -11) if side else (-12, -12), ang=-6 if side else 4, aura=1, heat=1.1)
        plant = pose(hand=(-10, 3) if side else (-11, 2), ang=-180, free=(3, 9) if side else (10, 5), drop=4, heat=1.4, jaw=1, aura=2, swordin=True, sway=3, head=(0, 1))
        return key([(0, STAND), (2, raise_), (4, dict(raise_, jaw=1)), (5, plant), (7, plant)], i)
    if mode == 'Hit': return pose(lean=[3, 1][i] if side else [2, 1][i], head=(1, 1), heat=.5, sway=-2, hand=(-13, 9), ang=-116, free=(11, 8), bob=1)
    if mode == 'Phase':
        crouch = pose(drop=6, head=(0, 5), hand=(-13, 5), ang=-130, free=(8, 12), heat=.2, eyes=.6)
        roar = pose(hand=(-19, 1), ang=-38, free=(18, 1), head=(0, -2), jaw=3, heat=1.6, eyes=2, aura=3, fl=(-3, 0), fr=(3, 0), sway=2)
        if side: roar = dict(roar, hand=(-13, 1), ang=-60, free=(10, 2))
        q = key([(0, STAND), (2, crouch), (4, roar), (7, roar)], i); q['sway'] = 3 * math.sin(i * 2.2); q['bob'] = i % 2 if i > 3 else 0; return q
    if mode == 'Defeat':
        return key([(0, pose(lean=3, head=(1, 1), hand=(-16, 5), ang=-96, heat=.6)), (1, pose(lean=-3, head=(-1, 2), hand=(-14, 9), ang=-128, free=(10, 8), heat=.3, sway=3)), (3, pose(lean=2, drop=2, head=(1, 4), hand=(-14, 5), ang=-146, free=(9, 11), heat=0, sway=-2)),
                    (5, dict(KNEEL, drop=9, kneel=.7, heat=-.2)), (6, dict(KNEEL, drop=12, sway=1)), (7, KNEEL)], i)
    if mode == 'Kneel': return dict(KNEEL, bob=[0, 0, 1, 1][i], heat=-.6 + .2 * math.sin(w), sway=math.sin(w))
    if mode == 'PortalCast':
        up = dict(KNEEL, free=(-13, -8) if side else (15, -9), head=(0, 0), heat=.7, eyes=2, palm=-1)
        if i < 3: return key([(0, KNEEL), (3, up)], i)
        return dict(up, jaw=[2, 1, 3, 1, 2][i - 3], bob=[0, 1, 0, 1, 0][i - 3], aura=1, sway=math.sin(i * 1.9) * 2)
    if i == 0: return KNEEL                                    # Rise
    return key([(0, dict(KNEEL, ang=-128, swordin=False)), (3, dict(STAND, heat=.4))], i)


def draw(view, mode, i):
    if view == 'Right': return draw('Left', mode, i).flipped()
    side = view == 'Left'; p = frame_pose(mode, i, side); cv = FineRig(W, H); ph = i / MODES[mode]; heat = p['heat']
    R = lambda v: math.floor(v + .5); x, lean = GX, R(p['lean']); hip = GY - 18 + R(p['drop'] + p['bob'] * .4); sh = hip - 14 + R(p['bob'] * .6); sx = x + lean
    hx, hy = sx + R(p['head'][0]) + (-2 if side else 0), sh - 9 + R(p['head'][1])
    hand, free = (sx + R(p['hand'][0]), sh + R(p['hand'][1])), (sx + R(p['free'][0]), sh + R(p['free'][1]))
    if view == 'Up': hand, free = (2 * sx - hand[0], hand[1]), (2 * sx - free[0], free[1])
    ang = p['ang'] if view != 'Up' else -p['ang']
    low = 2 if not p['kneel'] else 1; kn = p['kneel']; stomp = lambda f: (f[0], 0)

    def legs():
        if side:
            if kn:
                leg(cv, (x + 2, hip), (x + 9, GY), 0, True, ph + .2, heat, True, 6 * kn); leg(cv, (x - 1, hip), (x - 7, GY), 0, True, ph, heat, False, -4 * kn)
            else:
                leg(cv, (x + 2, hip), (x + 2 + p['fr'][0], GY), p['fr'][1], True, ph + .4, heat, True, 1.2 + p['fr'][1] * .5); leg(cv, (x - 1, hip), (x - 1 + p['fl'][0], GY), p['fl'][1], True, ph, heat, False, 1.2 + p['fl'][1] * .5)
        else:
            s = -1 if view == 'Up' else 1
            if kn:
                leg(cv, (x + s * 5, hip), (x + s * 10, GY), 0, False, ph + .3, heat, False, 2 * s)
                cv.ellipse(x - s * 5, GY - 3, 4.5, 3.4, GUN, COAL, ASH); cv.line((x - s * 5 - 2, GY - 5), (x - s * 5, GY - 5), SILVER); crack(cv, [(x - s * 7, GY - 4), (x - s * 5, GY - 2), (x - s * 3, GY - 3)], ph, heat)
            else:
                for k, f in ((-1, p['fl']), (1, p['fr'])): leg(cv, (x + k * 4, hip), (x + k * 6 + f[0], GY), f[1], False, ph + (.4 if k > 0 else 0), heat, False, 0)

    def swordarm():
        s = (sx + (1 if side else -11 if view == 'Down' else 11), sh + 3); sword(cv, hand, ang, heat, ph, p['trail']); arm(cv, s, hand, 2 if hand[0] < s[0] else -2, ph + .2, heat)

    def freearm():
        s = (sx + (3 if side else 11 if view == 'Down' else -11), sh + 3); arm(cv, s, free, -2 if not side else 2, ph + .6, heat, side)
        if p['palm'] > 0: fireball(cv, free[0] + (-3 if side else 1), free[1] - 5 - p['palm'], 1.6 + p['palm'] * 1.5, ph * 3)
        elif p['palm'] < 0:                                    # rift energy instead of fire
            for k in range(9):
                a = k * .7 + i * .8; cv.burn(free[0] + math.cos(a) * (3 + k % 3), free[1] - 3 + math.sin(a) * (3 + k % 2), [(120, 60, 210), (176, 110, 255), (232, 200, 255)][k % 3])

    neck = lambda: (cv.rect(hx - 3, sh - 5, hx + 3, sh + 1, SKIN), crack(cv, [(hx + (1 if side else 3), sh + 1), (hx + 2, sh - 2), (hx + 3, sh - 4)], ph, heat + .2))
    if view == 'Up':
        freearm(); swordarm(); legs(); torso(cv, view, sx, sh, ph, heat); pauldron(cv, sx - 12, sh + 1, -1, ph, heat, True); pauldron(cv, sx + 12, sh + 1, 1, ph, heat, True)
        cloak(cv, 'back', (sx, sh), p['sway'], ph, heat, low); helmet(cv, view, hx, hy, ph, heat)
    elif side:
        freearm() if p['palm'] == 0 else None
        cloak(cv, 'side', (sx, sh), p['sway'], ph, heat, low); legs(); skirt(cv, view, x + lean * .3, hip - 1, ph, heat); torso(cv, view, sx, sh, ph, heat); neck(); helmet(cv, view, hx, hy, ph, heat, int(round(p['jaw'])), p['eyes'])
        if p['palm'] != 0: freearm()
        swordarm(); pauldron(cv, sx + 2, sh + 2, 1, ph, heat)
    else:
        cloak(cv, 'front', (sx, sh), p['sway'], ph, heat, low); legs(); skirt(cv, view, x + lean * .4, hip - 1, ph, heat); torso(cv, view, sx, sh, ph, heat); neck()
        freearm(); pauldron(cv, sx + 12, sh + 1, 1, ph + .5, heat); swordarm(); pauldron(cv, sx - 12, sh + 1, -1, ph, heat); helmet(cv, view, hx, hy, ph, heat, int(round(p['jaw'])), p['eyes'])
    if p['swordin']:                                           # the blade is planted: nothing is drawn below the ground line
        cv.cut_below(GY + 2)
    cv.outline(LINE)
    if p['aura']:                                              # drawn after the outline so fire has no border
        for k in range(p['aura'] * 4):
            a = k * 2.399 + i * .9; r = 13 + (k * 7 % 9); yy = GY - 4 - (k * 13 + i * 5) % 46; xx = sx + math.cos(a) * r
            cv.burn(xx, yy, [ORANGE, AMBER, CRIM][k % 3]); cv.burn(xx, yy - 1, CRIM if k % 2 else ORANGE)
        if p['aura'] > 1: flames(cv, x - 13, GY, 3, 4 + p['aura'], ph * 2, i); flames(cv, x + 13, GY, 3, 4 + p['aura'], ph * 2 + .5, i + 1)
    return cv


# ---------------------------------------------------------------- dialogue portraits: 64 x 64 native, x4 like the others
EXPRESSIONS = ['neutral', 'angry', 'threatening', 'laugh', 'defeated', 'portal']


def portrait(expr):
    cv = FineRig(64, 64); heat = {'neutral': .25, 'angry': 1.1, 'threatening': .7, 'laugh': .9, 'defeated': -.7, 'portal': .8}[expr]; ph = {'neutral': .1, 'angry': .6, 'threatening': .35, 'laugh': .8, 'defeated': .2, 'portal': .5}[expr]
    dy = {'defeated': 4, 'laugh': -1, 'threatening': 2}.get(expr, 0); dx = {'threatening': 1, 'defeated': -1}.get(expr, 0); jaw = {'laugh': 5, 'angry': 3, 'portal': 1}.get(expr, 0)
    # cloak and shoulders
    cv.poly([(4, 63), (8, 48), (20, 42), (44, 42), (56, 48), (60, 63)], CLOAK); cv.line((9, 50), (6, 63), CLOAK_H)
    cv.poly([(16, 63), (19, 47), (45, 47), (48, 63)], GUN); cv.poly([(19, 62), (21, 49), (30, 50), (30, 63)], ASH); cv.line((21, 49), (30, 50), SILVER); cv.line((20, 50), (19, 60), SILVER); cv.poly([(39, 51), (45, 49), (47, 63), (40, 63)], COAL); cv.line((32, 52), (32, 63), COAL)
    for s, c, l, d in ((-1, GUN, SILVER, COAL), (1, GUN, ASH, COAL)):
        x = 32 + s * 20
        cv.poly([(x - s * 2, 48), (x + s * 6, 34), (x + s * 8, 50)], ASH); cv.line((x, 46), (x + s * 6, 35), l); cv.set(x + s * 6, 34, SHINE)
        cv.ellipse(x, 54, 10.5, 8.5, c, d, ASH); cv.line((x - 7, 50), (x - 1, 46), l); cv.line((x - 9, 57), (x + 9, 57), COAL); cv.line((x - 9, 58), (x + 9, 58), ASH); cv.line((x - 8, 61), (x + 8, 61), COAL)
        crack(cv, [(x - s * 8, 51), (x - s * 4, 54), (x - s * 1, 50), (x + s * 3, 53), (x + s * 6, 50)], ph, heat); crack(cv, [(x - s * 4, 54), (x - s * 5, 58), (x - s * 2, 62)], ph + .4, heat)
    cv.rect(25, 40, 39, 50, SKIN); cv.rect(23, 47, 41, 49, COAL); cv.line((23, 47), (33, 47), ASH)                          # neck and gorget
    crack(cv, [(37, 63), (35, 59), (38, 56), (35, 53), (37, 50), (36, 47), (38, 44), (37, 41)], ph, heat + .2); crack(cv, [(35, 59), (30, 57), (28, 54), (24, 53)], ph + .3, heat); crack(cv, [(38, 56), (42, 57), (44, 61)], ph + .6, heat); crack(cv, [(28, 49), (27, 45), (29, 42)], ph + .5, heat)
    cv.burn(34, 59, AMBER); cv.burn(35, 60, HOT); cv.burn(36, 59, AMBER)
    # helmet
    x, y = 32 + dx, 26 + dy
    for s in (-1, 1):
        cv.poly([(x + s * 10, y - 11), (x + s * 17, y - 15), (x + s * 20, y - 23), (x + s * 25, y - 14), (x + s * 21, y - 6), (x + s * 13, y - 4)], GUN if s < 0 else COAL)
        cv.line((x + s * 14, y - 12), (x + s * 18, y - 16), SILVER if s < 0 else ASH); cv.line((x + s * 18, y - 16), (x + s * 20, y - 22), SHINE if s < 0 else ASH); cv.line((x + s * 15, y - 7), (x + s * 22, y - 12), COAL if s < 0 else VOID)
        cv.poly([(x + s * 12, y + 2), (x + s * 19, y - 1), (x + s * 13, y + 7)], ASH if s < 0 else GUN)
    cv.poly([(x - 14, y - 4), (x - 11, y - 14), (x - 4, y - 19), (x + 4, y - 19), (x + 11, y - 14), (x + 14, y - 4), (x + 13, y + 9), (x + 7, y + 18), (x - 7, y + 18), (x - 13, y + 9)], GUN)
    cv.poly([(x - 13, y - 5), (x - 10, y - 13), (x - 3, y - 18), (x - 2, y - 5), (x - 6, y - 3)], ASH); cv.line((x - 11, y - 10), (x - 4, y - 17), SILVER); cv.line((x - 12, y - 6), (x - 11, y - 10), SILVER)
    cv.poly([(x + 8, y - 15), (x + 14, y - 4), (x + 13, y + 9), (x + 8, y + 17), (x + 9, y - 3)], COAL)
    brow = {'angry': 3, 'threatening': 2, 'defeated': -1}.get(expr, 1)
    cv.poly([(x - 12, y - 4), (x - 2, y - 1 + brow), (x + 2, y - 1 + brow), (x + 12, y - 4), (x + 11, y + 4), (x + 3, y + 7), (x - 3, y + 7), (x - 11, y + 4)], VOID)
    cv.line((x - 12, y - 5), (x - 2, y - 2 + brow), SILVER); cv.line((x + 2, y - 2 + brow), (x + 12, y - 5), ASH)
    # cheek plates, jaw, beak
    if jaw: cv.poly([(x - 8, y + 11), (x + 8, y + 11), (x + 5, y + 17 + jaw), (x - 5, y + 17 + jaw)], VOID)
    cv.poly([(x - 11, y + 6), (x - 3, y + 7), (x - 3, y + 13), (x - 7, y + 16)], ASH); cv.line((x - 11, y + 6), (x - 8, y + 14), SILVER); cv.poly([(x + 11, y + 6), (x + 3, y + 7), (x + 3, y + 13), (x + 7, y + 16)], GUN)
    for k in range(3): cv.line((x - 9 + k * 2, y + 9 + k), (x - 9 + k * 2, y + 12 + k), COAL); cv.line((x + 9 - k * 2, y + 9 + k), (x + 9 - k * 2, y + 12 + k), VOID)
    if jaw:
        cv.poly([(x - 8, y + 15 + jaw), (x, y + 19 + jaw), (x + 8, y + 15 + jaw), (x + 4, y + 20 + jaw), (x - 4, y + 20 + jaw)], GUN); cv.line((x - 7, y + 15 + jaw), (x, y + 18 + jaw), SILVER)
        for k in range(-4, 5): cv.burn(x + k, y + 15 + jaw - abs(k) // 2, AMBER if abs(k) < 2 else ORANGE if abs(k) < 4 else CRIM)
        for k in (-5, -2, 2, 5): cv.poly([(x + k - 1, y + 12), (x + k + 1, y + 12), (x + k, y + 14)], SILVER)
    cv.poly([(x - 3, y - 3 + brow), (x + 3, y - 3 + brow), (x + 4, y + 8), (x, y + 19), (x - 4, y + 8)], ASH); cv.poly([(x + 1, y - 3 + brow), (x + 3, y - 3 + brow), (x + 4, y + 8), (x + 1, y + 17)], COAL)
    cv.line((x, y - 19), (x, y + 17), SILVER); cv.line((x, y + 4), (x, y + 16), SHINE); cv.poly([(x - 2, y - 17), (x, y - 23), (x + 2, y - 17)], ASH); cv.set(x, y - 22, SHINE)
    # eyes
    for s in (-1, 1):
        if expr == 'laugh': pts = [(5, 2), (6, 1), (7, 0), (8, 0), (9, 1)]
        elif expr == 'defeated': pts = [(6, 3), (7, 3), (8, 3)]
        elif expr == 'threatening': pts = [(5, 3), (6, 3), (7, 2), (8, 2), (9, 1)]
        else: pts = [(5, 3), (6, 2), (7, 1), (8, 0), (9, -1), (6, 3), (7, 2), (8, 1)]
        for k, (a, b) in enumerate(pts): cv.burn(x + s * a, y + b, (CRIM if k % 2 else RED) if expr == 'defeated' else HOT if k in (1, 2, 6) else AMBER if k < 5 else ORANGE)
        if expr in ('angry', 'portal'): cv.burn(x + s * 10, y - 2, ORANGE); cv.burn(x + s * 11, y - 4, CRIM); cv.burn(x + s * 6, y + 1, AMBER)
        if expr not in ('defeated',): cv.burn(x + s * 10, y, CRIM)
    # fractures climbing from the neck over the helmet
    crack(cv, [(x + 6, y + 17), (x + 8, y + 13), (x + 6, y + 10), (x + 10, y + 7), (x + 12, y + 3), (x + 11, y - 4), (x + 8, y - 7), (x + 10, y - 11), (x + 6, y - 14), (x + 7, y - 17)], ph, heat)
    crack(cv, [(x + 8, y - 7), (x + 5, y - 9), (x + 3, y - 7)], ph + .4, heat); crack(cv, [(x - 8, y + 16), (x - 10, y + 12), (x - 8, y + 8), (x - 12, y + 4)], ph + .2, heat); crack(cv, [(x - 4, y - 18), (x - 6, y - 13), (x - 3, y - 10), (x - 7, y - 7)], ph + .7, heat)
    if expr == 'portal':                                       # raised gauntlet wrapped in rift light
        cv.poly([(5, 63), (7, 48), (14, 48), (19, 63)], GUN); cv.line((7, 49), (6, 62), SILVER); cv.poly([(13, 49), (14, 48), (19, 63), (16, 63)], COAL)
        cv.poly([(5, 46), (15, 46), (17, 49), (4, 49)], ASH); cv.line((5, 46), (14, 46), SILVER)                                # cuff
        cv.poly([(6, 46), (4, 38), (7, 35), (14, 35), (16, 39), (14, 46)], GUN); cv.poly([(6, 44), (5, 38), (8, 36), (9, 44)], ASH)
        for a0, b0, c0 in (((5, 38), (1, 33), (2, 27)), ((8, 35), (6, 29), (7, 22)), ((11, 35), (12, 28), (13, 22)), ((14, 36), (18, 31), (19, 25))): cv.line(a0, b0, GUN, 2); cv.line(b0, c0, ASH, 2); cv.set(*b0, SILVER); cv.set(c0[0], c0[1] - 1, SHINE)
        cv.line((15, 41), (20, 39), GUN, 2); cv.set(21, 38, SHINE)
        crack(cv, [(11, 62), (9, 55), (12, 49), (9, 43), (11, 38)], ph, heat)
    cv.outline(LINE)
    if expr == 'portal':
        for k in range(40):
            a = k * .42; r = 4 + k * .28; cv.burn(10 + math.cos(a) * r * .75, 16 + math.sin(a) * r * .85, [(96, 44, 180), (150, 84, 240), (206, 156, 255), (240, 220, 255)][k % 4])
    for k in range({'neutral': 6, 'angry': 16, 'threatening': 9, 'laugh': 14, 'defeated': 3, 'portal': 8}[expr]):              # embers
        ex, ey = (k * 23 + 5) % 62, (k * 37 + 9) % 44
        if cv.empty(ex, ey): cv.burn(ex, ey, [ORANGE, CRIM, AMBER][k % 3]); (k % 3 == 2) and ey and cv.burn(ex, ey - 1, CRIM)
    return cv


def sheets():
    """{dir: (colour atlas, glow atlas)} with one row per mode and eight columns; every cell is W*SCALE x H*SCALE."""
    out = {}
    for d in DIRS:
        a = Image.new('RGBA', (W * SCALE * 8, H * SCALE * len(MODES)), (0, 0, 0, 0)); g = a.copy()
        for r, (m, n) in enumerate(MODES.items()):
            for i in range(n):
                cv = draw(d, m, i); at = (i * W * SCALE, r * H * SCALE); a.alpha_composite(cv.image(SCALE), at); g.alpha_composite(cv.glow_image(SCALE), at)
        out[d] = (a, g)
    return out


if __name__ == '__main__':
    out = Path(sys.argv[1]); bg = (58, 50, 62, 255)
    for d, (a, g) in sheets().items():
        b = Image.new('RGBA', a.size, bg); b.alpha_composite(a); b.save(out / f'jack_{d}.png')
    p = Image.new('RGBA', (256 * 6, 256), bg)
    for k, e in enumerate(EXPRESSIONS): p.alpha_composite(portrait(e).image(4), (k * 256, 0))
    p.save(out / 'jack_portraits.png')
    b = Image.new('RGBA', (1500, 720), bg)
    for k, (f, box) in enumerate((('warden', (0, 0, 64, 80)), ('astra', (0, 0, 64, 80)), ('command', (0, 0, 64, 80)))):
        im = Image.open(ROOT / f'assets/prologue/characters/{f}_sheet.png').convert('RGBA').crop(box); b.alpha_composite(im.resize((256, 320), Image.NEAREST), (k * 200, 180 + 4))
    for k, d in enumerate(('Down', 'Left', 'Up')): b.paste(draw(d, 'Idle', 1).image(8), (330 + k * 370, -62), draw(d, 'Idle', 1).image(8))
    b.save(out / 'jack_compare.png')
