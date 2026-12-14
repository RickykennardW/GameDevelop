"""QUEEN, KING, ACE and JOKER drawn as original pixel art (user, 2026-12-14: redo all the bosses like Jack, cooler and finer than
the characters but still pixel art). Same posed-rig idea as tools/jack_pixel_art.py on the fine canvas tools/boss_rig.py. Used by
tools/build-queen.py, build-king.py, build-ace.py and build-joker.py.

Layout units are Warden pixels, cells are 112 x 112 units (224 x 224 image pixels), ground contact at (56, 98), 8 frames per mode.
Views: Down, Left, Up are drawn; Right is the mirrored Left.

    python tools/boss_pixel_art.py OUT_DIR [Queen|King|Ace|Joker]     contact sheets for review only
"""
import math, sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boss_rig import FineRig, blend, tone

W = H = 112
GX, GY, SCALE, COLS = 56, 98, 2, 8
LINE = (14, 10, 22)
TAU = math.tau
MODES = {
    'Queen': ['Idle', 'Move', 'Prep', 'Cast', 'Recover', 'Hit', 'Death'],
    'King': ['Idle', 'Move', 'Attack', 'Slam', 'Prep', 'Cast', 'Recover', 'Hit', 'Death'],
    'Ace': ['Idle', 'Move', 'Attack', 'Ready', 'HailPrep', 'HailCast', 'RainPrep', 'RainCast', 'Recover', 'Hit', 'Death'],
    'Joker': ['Idle', 'Move', 'Cards', 'JackPrep', 'QueenPrep', 'KingPrep', 'HailPrep', 'RainPrep', 'Cast', 'Transition', 'Recover', 'Hit', 'Death'],
}


# ---------------------------------------------------------------- pose helpers
def mix(a, b, t):
    out = dict(a)
    for k, v in b.items():
        u = a[k]; out[k] = tuple(x + (y - x) * t for x, y in zip(u, v)) if isinstance(v, tuple) else u + (v - u) * t
    return out


def key(keys, i):
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if a <= i <= b: t = (i - a) / max(1, b - a); return mix(p, q, t * t * (3 - 2 * t))
    return keys[-1][1]


def pose(base, **k):
    p = dict(bob=0, lean=0, drop=0, head=(0, 0), fl=(0, 0), fr=(0, 0), hand=(-14, 11), ang=0, free=(13, 12), sway=0, power=0., eyes=1., jaw=0, fade=0., kneel=0.); p.update(base); p.update(k); return p


def stride(i, side, reach, lift):
    """Walk cycle over 8 frames: the planted foot slides back evenly, the other swings forward."""
    st, up = [], []
    for off in (0, .5):
        t = (i / 8 + off) % 1
        if t < .5: st.append(reach - 4 * reach * t); up.append(0)
        else: st.append(-reach + 4 * reach * (t - .5)); up.append(lift * math.sin((t - .5) * TAU))
    return ((-st[0], up[0]), (-st[1], up[1])) if side else ((0, up[0]), (0, up[1]))


def elbow(a, b, bend):
    dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy) or 1; return (a[0] + b[0]) / 2 - dy / n * bend, (a[1] + b[1]) / 2 + dx / n * bend


def at(o, ang):
    """Frame along a held object: f(l, s) = point l units toward the tip, s units to its side. ang 0 = up, 90 = right."""
    r = math.radians(ang); u = (math.sin(r), -math.cos(r)); v = (-u[1], u[0]); return lambda l, s=0: (o[0] + u[0] * l + v[0] * s, o[1] + u[1] * l + v[1] * s)


def wave(x0, y0, x1, y1, n, amp, ph, seed=0):
    """Torn or flowing hem points from (x0, y0) to (x1, y1)."""
    return [(x0 + (x1 - x0) * k / (n - 1), y0 + (y1 - y0) * k / (n - 1) + math.sin(k * 2.3 + seed + ph * TAU) * amp - (k % 2) * amp) for k in range(n)]


def motes(cv, cx, cy, rx, ry, n, ph, cols, seed=0, rise=10):
    """Little lights drifting upward: element energy round the body."""
    for k in range(n):
        a = k * 2.399 + seed; q = (ph + k * .37) % 1; x, y = cx + math.cos(a) * rx * (.6 + .4 * math.sin(k * 5.1)), cy + math.sin(a) * ry - q * rise
        if q < .85:
            X, Y = int(x * 2), int(y * 2); cv.dot(X, Y, cols[k % len(cols)])
            if k % 3 == 0: cv.dot(X + 1, Y, cols[0]); cv.dot(X, Y + 1, cols[0])


def spark(cv, x, y, r, c0, c1):
    """Four-point star."""
    for k in range(int(r * 2) + 1):
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)): cv.dot(x * 2 + sx * k, y * 2 + sy * k, c0 if k < r else c1)
    for sx in (-1, 1):
        for sy in (-1, 1): cv.dot(x * 2 + sx, y * 2 + sy, c1)


def gem(cv, x, y, r, dark, mid, lite, power=0):
    cv.poly([(x, y - r - 1), (x + r, y), (x, y + r + 1), (x - r, y)], blend(mid, lite, min(1, max(0, power * .6))))
    cv.line((x - r * .5, y - r * .3), (x, y - r), lite); cv.dot(x * 2 - 1, y * 2 - 2, (255, 255, 255)); cv.dot(x * 2 + 1, y * 2 + 2, dark)


def dissolve(cv, amount, cols):
    """Boss death: the body breaks into drifting pixels from the top down."""
    if amount <= 0: return
    import numpy as np
    h, w = cv.px.shape[:2]; r = np.random.default_rng(7).random((h, w)); rows = np.nonzero(cv.px[..., 3].any(1))[0]
    if not len(rows): return
    top, bot = rows[0], rows[-1]; prog = amount * 1.5 - (np.arange(h)[:, None] - top) / max(1, bot - top) * .5
    gone = (r < prog) & (cv.px[..., 3] > 0); ys, xs = np.nonzero(gone); cv.px[gone] = 0
    for y, x in list(zip(ys, xs))[::9]: cv.dot(x + int((r[y, x] - .5) * 20 * amount), y - 4 - int(r[y, x] * 46 * amount), cols[(x + y) % len(cols)])


def foot(cv, x, y, side, c, l, d, s=1., point=False):
    if side:
        cv.poly([(x - (8 if point else 6.5) * s, y), (x - 5 * s, y - 2 * s), (x - 2 * s, y - 4 * s), (x + 3 * s, y - 4 * s), (x + 3 * s, y)], c)
        cv.line((x - 5 * s, y - 2 * s), (x - 1.5 * s, y - 3.5 * s), l); cv.line((x - 6 * s, y), (x + 3 * s, y), d)
    else:
        cv.poly([(x - 4 * s, y), (x - 3 * s, y - 4 * s), (x + 3 * s, y - 4 * s), (x + 4 * s, y), (x, y + (1.5 if point else 0))], c)
        cv.line((x - 3 * s, y - 2 * s), (x - 1.5 * s, y - 4 * s), l); cv.line((x - 3.5 * s, y), (x + 3.5 * s, y), d)


class Boss:
    """Shared frame logic: where shoulders, hips, hands and head are for a pose. Subclasses draw the parts."""
    HIP, CHEST, HEAD, OW, HX = 20, 16, 9, 10, 1.5

    def joints(self, view, p):
        side = view == 'Left'; hip = GY - self.HIP + p['drop'] + p['bob'] * .4; sh = hip - self.CHEST + p['bob'] * .6; sx = GX + p['lean']; m = -1 if view == 'Up' else 1
        return dict(side=side, m=m, hip=hip, sh=sh, sx=sx, hx=sx + p['head'][0] - (self.HX if side else 0), hy=sh - self.HEAD + p['head'][1],
                    hand=(sx + m * p['hand'][0], sh + p['hand'][1]), free=(sx + m * p['free'][0], sh + p['free'][1]), ow=0 if side else self.OW)


# ---------------------------------------------------------------- QUEEN, THE DROWNED SOVEREIGN
class Queen(Boss):
    HIP, CHEST, HEAD, OW = 25, 14, 10, 9
    DEEP, NAVY, BLUE, TEAL, SEA, CYAN, FOAM = (9, 20, 44), (17, 40, 78), (24, 72, 116), (22, 112, 142), (52, 164, 186), (92, 232, 250), (216, 252, 255)
    SILV_D, SILV, SILV_L = (92, 112, 146), (160, 182, 208), (226, 238, 248)
    HAIR_D, HAIR, HAIR_L = (104, 120, 168), (160, 178, 216), (212, 224, 246)
    SKIN, SKIN_D, LIP = (206, 226, 240), (146, 174, 206), (72, 92, 150)
    RAMP = [(14, 60, 92), (20, 104, 138), (34, 156, 186), CYAN, FOAM]
    MOTES = [CYAN, FOAM, (130, 110, 240)]
    BASE = dict(hand=(-15, 8), ang=-3, free=(12, 13))

    def pose(self, m, i, side):
        w = TAU * i / 8; n = math.sin(w); B = dict(hand=(-11, 9), ang=-3, free=(-3, 13)) if side else self.BASE; P = lambda **k: pose(B, **k)
        if m == 'Idle': return P(bob=1 - math.cos(w), sway=n * 1.6, power=.12 + .12 * n)
        if m == 'Move': return P(bob=abs(n) * 1.2, lean=-1.5 if side else n, sway=2.5 + n * 2.2, hand=(B['hand'][0], B['hand'][1] - abs(n)), ang=-3 - n * 3, power=.15)
        up = P(hand=(-11, -9) if side else (-14, -10), ang=-4, free=(-9, 3) if side else (16, 2), head=(0, -1), power=1.1, eyes=1.8, sway=3)
        if m == 'Prep': return dict(key([(0, P()), (3, mix(P(), up, .9)), (7, up)], i), sway=2 + 2 * math.sin(i * 1.7), bob=-i * .25)
        if m == 'Cast': burst = dict(up, power=1.8, free=(-13, -4) if side else (18, -6), drop=1); return dict(key([(0, up), (2, burst), (7, burst)], i), sway=5 * math.sin(i * 1.3 + 1), bob=-2)
        if m == 'Recover': return key([(0, up), (7, P())], i)
        if m == 'Hit': return P(lean=[2, 3, 3, 2, 2, 1, 1, 0][i], head=(1.5, 1.5), sway=-3, power=.5, free=(6, 8) if side else (9, 7))
        low = P(drop=13, lean=-2, head=(-2, 4), hand=(-15, 12), ang=-58, free=(-2, 10) if side else (8, 8), power=-.4, eyes=.2, kneel=1.)
        return dict(key([(0, P(lean=3, head=(2, 1), power=.6)), (4, low), (7, low)], i), fade=max(0, (i - 3.5) / 4.5))

    def scepter(self, cv, hand, ang, p, ph):
        f = at(hand, ang); tip = 25; pw = p['power']
        cv.line(f(-24), f(tip - 4), self.SILV_D, 1.6); cv.line(f(-24, -.5), f(tip - 4, -.5), self.SILV_L)
        for l in (-18, -8, 8): cv.line(f(l, -1.6), f(l, 1.6), self.CYAN)
        cv.poly([f(-27), f(-24, -1.2), f(-24, 1.2)], self.SILV)
        for s in (-1, 1):                                                    # crescent of a coral crown holding the pearl
            q = [f(tip - 6, s * 1), f(tip - 3, s * 4), f(tip + 2, s * 6.4), f(tip + 8, s * 5), f(tip + 4, s * 4), f(tip - 1, s * 2.6)]
            cv.poly(q, self.SILV if s < 0 else self.SILV_D); cv.line(q[1], q[2], self.SILV_L)
        c = f(tip + 1); r = 3.5 + max(0, pw) * .7; cv.ellipse(c[0], c[1], r, r, self.CYAN, self.TEAL, self.FOAM)
        if pw > .7:
            for k in range(10): a = k * TAU / 10 + ph * TAU; r = 7.5 + (k % 2) * 2.2; cv.dot((c[0] + math.cos(a) * r) * 2, (c[1] + math.sin(a) * r) * 2, self.FOAM if k % 2 else self.CYAN)
            spark(cv, c[0], c[1], 2 + pw * 1.6, (255, 255, 255), self.CYAN)

    def gown(self, cv, view, x, top, p, ph):
        """A tide for a skirt: deep panels over teal water, foam for a hem."""
        s = p['sway']; side = view == 'Left'; g = GY; wd = 19 + p['kneel'] * 5; x2 = x + s * .25; tw = 5.5 if side else 7
        L, R = x2 - wd * (.62 if side else 1), x2 + wd * (1.05 if side else 1) + (max(0, s) if side else 0); hem = wave(L, g - 2, R, g - 2, 15, 1.1, ph)
        edge = lambda t, yy: (x - tw + 2 * tw * t) + ((L + (R - L) * t) - (x - tw + 2 * tw * t)) * max(0, (yy - top) / (g - 2 - top)) ** 1.25
        ys = [top + (g - 3 - top) * j / 6 for j in range(7)]
        cv.poly([(edge(0, yy), yy) for yy in ys] + hem + [(edge(1, yy), yy) for yy in reversed(ys)], self.TEAL)
        for k in range(7):                                                   # folds
            a, b = k / 7, (k + .52) / 7
            cv.poly([(edge(a, yy), yy) for yy in ys] + [(edge(b, yy), yy) for yy in reversed(ys)], (self.BLUE, self.NAVY, self.SEA if k % 2 else self.TEAL)[k % 3])
        for k in (1, 3, 5):                                                  # currents running down the water
            cv.vein([(edge(k / 6 + math.sin(j * 1.8 + ph * TAU + k) * .02, yy), yy) for j in range(1, 6) for yy in [top + 2 + (g - 8 - top) * j / 5]], ph + k * .2, p['power'] - .2, self.RAMP)
        for k, (a, b) in enumerate(zip(hem, hem[1:])):
            cv.line(a, b, self.FOAM, 1.4); cv.line((a[0], a[1] - 2), (b[0], b[1] - 2), self.CYAN)
            if k % 2: cv.ellipse(a[0], a[1] + .5, 1.5, 1.1, self.FOAM, self.CYAN)
        if view != 'Up':                                                     # front panel
            o = x - (2.5 if side else 0); k = s * .2
            cv.poly([(o - 3.5, top), (o + 3.5, top), (o + 5.5 + k, g - 13), (o + s * .3, g - 6), (o - 5.5 + k, g - 13)], self.DEEP)
            cv.line((o - 3.5, top + 1), (o - 5.5 + k, g - 13), self.SILV); cv.line((o + 3.5, top + 1), (o + 5.5 + k, g - 13), self.SILV_D); cv.line((o - 5.5 + k, g - 13), (o + s * .3, g - 6), self.SILV_L); cv.line((o + s * .3, g - 6), (o + 5.5 + k, g - 13), self.SILV)
            for j in range(3):
                yy = top + 5 + j * 4.4
                if yy < g - 10: cv.poly([(o, yy - 1.6), (o + 1.6, yy), (o, yy + 1.6), (o - 1.6, yy)], self.CYAN if j % 2 == 0 else self.SILV)
        cv.poly([(x - tw - .5, top - 1), (x + tw + .5, top - 1), (x + tw + 1.5, top + 2), (x, top + 4), (x - tw - 1.5, top + 2)], self.SILV); cv.line((x - tw, top), (x + tw, top), self.SILV_L)

    def cape(self, cv, view, x, y, p, ph):
        s = p['sway']; b = GY - 8
        if view == 'Left':
            cv.poly([(x, y - 1), (x + 5, y), (x + 11 + s * .7, y + 14), *reversed(wave(x + 4, b, x + 22 + s * 2, b - 5, 7, 1.4, ph)), (x + 1, y + 12)], self.SEA)
            cv.poly([(x + 3, y + 1), (x + 5, y + 2), (x + 13 + s, b - 12), (x + 9 + s, b - 8)], self.TEAL); cv.line((x + 5, y), (x + 11 + s * .7, y + 14), self.FOAM); return
        cv.poly([(x - 9, y), *wave(x - 22 + s, b - 2, x + 22 + s, b - 2, 11, 1.6, ph), (x + 9, y)], self.SEA)
        for k in (-3, -1, 1, 3): cv.poly([(x + k * 2.4 - .6, y + 2), (x + k * 2.4 + 1, y + 2), (x + k * 5.4 + 2 + s, b - 5), (x + k * 5.4 - 1 + s, b - 5)], self.TEAL if k < 0 else self.BLUE)
        if view == 'Up':
            cv.vein([(x, y + 14), (x - 2 + s * .3, y + 24), (x + 1 + s * .6, y + 34), (x - 1 + s, b - 5)], ph, p['power'], self.RAMP)
            for k in range(3): cv.line((x - 12 - k * 2 + s * .5, b - 12 + k * 4), (x + 12 + k * 2 + s * .5, b - 12 + k * 4), self.SILV_L if k == 2 else self.CYAN)

    def crown(self, cv, x, y, p, view):
        lit = self.CYAN if p['power'] > -.2 else self.SILV_D
        for k, hgt in ((-2, 9), (2, 9), (-1, 12), (1, 12), (0, 17)):
            o = x + k * 3.2; tip = (o + k * .55 - .3, y - hgt)
            cv.poly([(o - 1.4, y), tip, (o + 1.6, y)], self.SILV if k <= 0 else self.SILV_D); cv.line((o - .8, y - 1), (tip[0], tip[1] + 1), self.SILV_L); cv.burn(tip[0], tip[1] - .5, lit)
        cv.poly([(x - 8, y - 1), (x, y + 1.5), (x + 8, y - 1), (x + 8, y + 1.5), (x, y + 4), (x - 8, y + 1.5)], self.SILV); cv.line((x - 8, y - .5), (x, y + 2), self.SILV_L)
        if view != 'Up': gem(cv, x - (4 if view == 'Left' else 0), y + 1.5, 2, self.TEAL, self.CYAN, self.FOAM, p['power'])

    def head(self, cv, view, x, y, p, ph):
        glow = self.FOAM if p['eyes'] > .6 else self.SKIN_D; sw = p['sway']
        if view == 'Up':
            cv.poly([(x - 8, y - 5), (x - 5, y - 9), (x + 5, y - 9), (x + 8, y - 5), (x + 9, y + 12), (x + 4, y + 21), (x - 1, y + 18), (x - 6, y + 22), (x - 9, y + 11)], self.HAIR)
            for k in (-6, -3, 0, 3, 6): cv.line((x + k * .8, y - 7), (x + k * 1.1 + sw * .2, y + 17 - abs(k)), self.HAIR_L if k < 0 else self.HAIR_D)
        elif view == 'Down':
            cv.ellipse(x, y, 6.4, 7.4, self.SKIN, self.SKIN_D, (236, 246, 252)); cv.poly([(x - 3.5, y + 5), (x + 3.5, y + 5), (x, y + 9)], self.SKIN)
            for s in (-1, 1):
                cv.poly([(x + s * 7, y - 6), (x + s * 2, y - 7), (x + s * 5, y - 1), (x + s * 5.8, y + 8), (x + s * 8.5, y + 18), (x + s * 10.5, y + 8), (x + s * 9, y - 2)], self.HAIR if s < 0 else self.HAIR_D)
                cv.line((x + s * 6.6, y - 3), (x + s * 8.2, y + 12), self.HAIR_L if s < 0 else self.HAIR)
                cv.line((x + s * 1.4, y - .1), (x + s * 4.6, y - 1.1), self.DEEP, 1.2); cv.line((x + s * 1.8, y + 1), (x + s * 4.2, y + .6), self.CYAN, burn=True); cv.burn(x + s * 2.8, y + .7, glow)
                cv.line((x + s * 3, y + 3), (x + s * 3.4, y + 5.5), self.CYAN)     # a tear of the tide
            cv.line((x - 1.3, y + 5.2), (x + 1.3, y + 5.2), self.LIP)
        else:
            cv.ellipse(x - .5, y, 6, 7.2, self.SKIN, self.SKIN_D, (236, 246, 252)); cv.poly([(x - 6.4, y), (x - 8, y + 2.4), (x - 5.6, y + 3)], self.SKIN); cv.poly([(x - 5, y + 4), (x - 1, y + 5), (x - 4, y + 8.4)], self.SKIN)
            cv.poly([(x - 3, y - 8), (x + 5, y - 8), (x + 9, y - 2), (x + 11 + sw * .3, y + 10), (x + 9 + sw, y + 22), (x + 5, y + 12), (x + 1, y + 4), (x + .5, y - 3)], self.HAIR); cv.line((x + 4, y - 6), (x + 8 + sw * .4, y + 14), self.HAIR_L); cv.line((x + 2, y - 3), (x + 5, y + 10), self.HAIR_D)
            cv.line((x - 5.6, y - .9), (x - 2.2, y - .2), self.DEEP, 1.2); cv.line((x - 5.2, y + .8), (x - 2.6, y + 1), self.CYAN, burn=True); cv.burn(x - 4.6, y + .7, glow); cv.line((x - 3.6, y + 3), (x - 3.2, y + 5), self.CYAN); cv.line((x - 5.6, y + 5), (x - 3.8, y + 5.2), self.LIP)
        self.crown(cv, x, y - 6.5, p, view)

    def bodice(self, cv, view, x, y, p, ph):
        if view == 'Left':
            cv.poly([(x - 5, y), (x + 4, y - .5), (x + 4.5, y + 7), (x + 4, y + 15), (x - 4.5, y + 15), (x - 6.5, y + 6)], self.NAVY); cv.poly([(x - 5, y + 1), (x - 2, y + 1), (x - 3, y + 13), (x - 5.6, y + 6)], self.BLUE); cv.vein([(x - 5, y + 2), (x - 3, y + 8), (x - 4.5, y + 14)], ph, p['power'], self.RAMP); return
        cv.poly([(x - 9, y), (x + 9, y), (x + 8, y + 7), (x + 5.5, y + 15), (x - 5.5, y + 15), (x - 8, y + 7)], self.NAVY)
        if view == 'Up': return
        cv.poly([(x - 8, y + 1), (x - 1, y + 2), (x - 1, y + 13), (x - 5, y + 13), (x - 7, y + 7)], self.BLUE); cv.poly([(x - 4, y), (x + 4, y), (x, y + 5)], self.SKIN); cv.line((x - 4, y), (x, y + 5), self.SILV_L); cv.line((x + 4, y), (x, y + 5), self.SILV)
        for s in (-1, 1): cv.vein([(x + s * 7.5, y + 2), (x + s * 3, y + 7), (x + s * 5, y + 14)], ph + (s + 1) * .25, p['power'], self.RAMP)
        gem(cv, x, y + 7.5, 2.6, self.TEAL, self.CYAN, self.FOAM, p['power'])

    def shoulder(self, cv, x, y, s):
        for k, (a, b) in enumerate(((9, -11), (11, -6), (10, -1))): cv.poly([(x + s * 1, y - 3 + k * 2), (x + s * a, y + b), (x + s * 5, y + 2 + k)], self.SILV if k % 2 == 0 else self.SEA); cv.line((x + s * 2, y - 3 + k * 2), (x + s * a, y + b), self.SILV_L)      # fin plates
        cv.ellipse(x, y, 5.6, 4.4, self.BLUE, self.DEEP, self.SEA); cv.line((x - 4.5, y + 2.4), (x + 4.5, y + 2.4), self.SILV)

    def arm(self, cv, sh, hand, bend, p, ph, far=False):
        e = elbow(sh, hand, bend); s = p['sway']; cv.taper(sh, e, 2.1, 1.8, self.SKIN_D if far else self.SKIN, self.FOAM, self.SKIN_D)
        cv.poly([(e[0] - 1.5, e[1]), (hand[0], hand[1] - 1), (hand[0] + 3 + s * .5, hand[1] + 10), (e[0] + 4 + s * .4, e[1] + 13)], self.TEAL if far else self.SEA); cv.line((hand[0] + 3 + s * .5, hand[1] + 10), (e[0] + 4 + s * .4, e[1] + 13), self.FOAM)
        cv.taper(e, hand, 2.2, 1.7, self.BLUE, self.SEA, self.DEEP); cv.ellipse(hand[0], hand[1], 2.1, 2, self.SKIN, self.SKIN_D)

    def draw(self, cv, view, p, ph):
        j = self.joints(view, p); x, sx, sh, m, ow = GX, j['sx'], j['sh'], j['m'], j['ow']; A = (p, ph)
        sc = lambda: (self.scepter(cv, j['hand'], p['ang'] * m, *A), self.arm(cv, (sx - m * ow, sh + 2), j['hand'], 2 * m, *A)); fr = lambda: self.arm(cv, (sx + m * (ow or 2), sh + 2), j['free'], -2 * m, *A, j['side'])
        neck = lambda: cv.rect(j['hx'] - 1.6, sh - 4, j['hx'] + 1.6, sh + 1, self.SKIN_D); gown = lambda: self.gown(cv, view, x, j['hip'], *A); bod = lambda: self.bodice(cv, view, sx, sh, *A); cape = lambda: self.cape(cv, view, sx, sh, *A); head = lambda: self.head(cv, view, j['hx'], j['hy'], *A)
        if view == 'Up': fr(); sc(); gown(); bod(); cape(); [self.shoulder(cv, sx + s * 10, sh + 1, s) for s in (-1, 1)]; head()
        elif j['side']: fr(); cape(); gown(); bod(); neck(); head(); self.shoulder(cv, sx + 1.5, sh + 1, 1); sc()
        else: cape(); gown(); bod(); neck(); fr(); [self.shoulder(cv, sx + s * 10, sh + 1, s) for s in (1, -1)]; head(); sc()
        if p['kneel'] > .3: cv.cut_below(GY + 3)
        self.aura = (x, GY - 22, 24, 22, 5 + int(max(0, p['power']) * 12), self.MOTES)

    def bust(self, cv):
        S = self; x, y = 32, 29
        cv.poly([(2, 63), (8, 46), (22, 40), (42, 40), (56, 46), (62, 63)], S.SEA); cv.poly([(9, 48), (14, 45), (12, 63), (5, 63)], S.TEAL)
        cv.poly([(x - 12, y - 8), (x, y - 15), (x + 12, y - 8), (x + 17, y + 12), (x + 15, y + 33), (x - 15, y + 33), (x - 17, y + 12)], S.HAIR_D)
        cv.poly([(18, 63), (20, 46), (28, 43), (36, 43), (44, 46), (46, 63)], S.NAVY); cv.poly([(21, 47), (29, 45), (31, 63), (20, 63)], S.BLUE); cv.poly([(26, 43), (38, 43), (32, 54)], S.SKIN); cv.poly([(33, 43), (38, 43), (32, 54)], S.SKIN_D); cv.line((26, 43), (32, 54), S.SILV_L, 1.4); cv.line((38, 43), (32, 54), S.SILV, 1.4)
        cv.rect(29, 36, 35, 45, S.SKIN_D); cv.rect(27.5, 42, 36.5, 43.5, S.SILV); gem(cv, 32, 57, 4, S.TEAL, S.CYAN, S.FOAM, .6)
        for s in (-1, 1):
            X = 32 + s * 19; cv.vein([(x + s * 10, 48), (x + s * 5, 55), (x + s * 8, 63)], .4 + s * .2, .6, S.RAMP)
            for k, (a, b) in enumerate(((10, -20), (13, -11), (13, -3))): cv.poly([(X - s * 3, 49 + k * 3), (X + s * a, 52 + b), (X + s * 6, 56 + k * 2)], S.SILV if k % 2 == 0 else S.SEA); cv.line((X - s * 2, 49 + k * 3), (X + s * a, 52 + b), S.SILV_L)
            cv.ellipse(X, 56, 9.5, 7.5, S.BLUE, S.DEEP, S.SEA); cv.line((X - 8, 60), (X + 8, 60), S.SILV, 1.4); cv.line((X - 8, 62), (X + 8, 62), S.CYAN)
        cv.poly([(x - 11, y - 8), (x + 11, y - 8), (x + 11.5, y + 4), (x + 7, y + 12), (x, y + 17), (x - 7, y + 12), (x - 11.5, y + 4)], S.SKIN)
        cv.poly([(x + 5, y - 7), (x + 11, y - 8), (x + 11.5, y + 4), (x + 7, y + 12), (x + 1, y + 16.5), (x + 6, y + 6)], S.SKIN_D); cv.poly([(x - 9, y + 5), (x - 5, y + 7), (x - 6, y + 11)], blend(S.SKIN, S.SKIN_D, .5))
        for s in (-1, 1):
            cv.poly([(x + s * 2.5, y - 2), (x + s * 6, y - 4.6), (x + s * 10, y - 4), (x + s * 9, y - 1), (x + s * 5, y + .6), (x + s * 2.6, y)], S.DEEP)
            cv.poly([(x + s * 3.4, y - 1.4), (x + s * 6, y - 3.2), (x + s * 8.6, y - 2.8), (x + s * 7.8, y - 1.2), (x + s * 5, y - .4)], S.CYAN); cv.burn(x + s * 5.6, y - 2.2, (255, 255, 255)); cv.line((x + s * 2, y - 5.6), (x + s * 9.6, y - 7.6), S.HAIR_D, 1.4)
            cv.line((x + s * 6, y + 1.6), (x + s * 6.8, y + 9), S.CYAN); cv.burn(x + s * 6.8, y + 9.5, S.FOAM)
        cv.poly([(x, y - 2), (x + 1.6, y + 5), (x - 1, y + 5)], S.SKIN_D); cv.line((x - 3, y + 10), (x + 3, y + 10), (60, 78, 140), 1.6); cv.line((x - 1.6, y + 12), (x + 1.6, y + 12), S.SKIN_D)
        for s in (-1, 1):
            cv.poly([(x + s * 1, y - 14), (x + s * 9, y - 12), (x + s * 14.5, y - 2), (x + s * 17, y + 14), (x + s * 14, y + 33), (x + s * 10.5, y + 20), (x + s * 11.5, y + 4), (x + s * 8, y - 6)], S.HAIR if s < 0 else blend(S.HAIR, S.HAIR_D, .5))
            for k in range(3): cv.line((x + s * (8 + k * 2), y - 10 + k * 3), (x + s * (12.5 + k * 1.3), y + 20 + k * 2), S.HAIR_L if s < 0 else S.HAIR)
        for k, h in ((-3, 8), (3, 8), (-2, 12), (2, 12), (-1, 14), (1, 14), (0, 20)):
            o = x + k * 4; b = y - 8; t = (o + k * .8 - .4, b - h); cv.poly([(o - 2.2, b), t, (o + 2.4, b)], S.SILV if k <= 0 else S.SILV_D); cv.line((o - 1.4, b - 1), (t[0], t[1] + 1), S.SILV_L); cv.burn(t[0], t[1] - .6, S.CYAN)
        cv.poly([(x - 14, y - 10), (x, y - 6), (x + 14, y - 10), (x + 13.5, y - 6), (x, y - 1.6), (x - 13.5, y - 6)], S.SILV); cv.line((x - 14, y - 9.6), (x, y - 5.6), S.SILV_L); gem(cv, x, y - 5.4, 3, S.TEAL, S.CYAN, S.FOAM, .7)
        for k in (-9, 9): cv.burn(x + k, y - 6.6, S.CYAN)


# ---------------------------------------------------------------- KING, THE CONQUEROR
class King(Boss):
    HIP, CHEST, HEAD, OW, HX = 17, 19, 8, 15, 3
    BLACK, IRON, STEEL, LITE, VOID = (24, 20, 28), (50, 46, 56), (84, 80, 92), (136, 132, 144), (18, 10, 26)
    BARK_D, BARK, BARK_L = (50, 32, 28), (92, 62, 44), (144, 106, 72)
    MOSS_D, MOSS, MOSS_L = (36, 64, 32), (70, 112, 46), (128, 168, 74)
    ROBE_D, ROBE, ROBE_L = (46, 22, 82), (86, 42, 144), (130, 78, 196)
    GOLD_D, GOLD, GOLD_L = (120, 84, 38), (194, 148, 66), (244, 212, 130)
    VIO, VIO_L = (172, 96, 255), (232, 202, 255)
    RAMP = [(58, 22, 96), (98, 44, 160), (146, 74, 230), (190, 126, 255), VIO_L]
    MOTES = [VIO, VIO_L, (120, 220, 96)]
    BASE = dict(hand=(-21, 13), ang=-10, free=(19, 15))

    def pose(self, m, i, side):
        w = TAU * i / 8; n = math.sin(w); B = dict(hand=(-13, 13), ang=-24, free=(5, 16)) if side else self.BASE; P = lambda **k: pose(B, **k)
        if m == 'Idle': return P(bob=1 - math.cos(w), sway=n, power=.12 + .12 * n)
        if m == 'Move': fl, fr = stride(i, side, 6, 4); return P(fl=fl, fr=fr, bob=1.4 * abs(math.cos(w)), lean=-2 if side else 1.6 * math.sin(w + .6), sway=2 + n * 1.5, hand=(B['hand'][0] + (fr[0] * -.2 if side else 0), B['hand'][1] - abs(n) * .8), power=.15)
        wind = P(hand=(6, -13) if side else (-17, -14), ang=48 if side else -16, free=(-8, 6) if side else (15, 4), lean=3 if side else -1.5, sway=-1, power=.6, head=(0, -1), fl=(2, 0), fr=(2, 0))
        smash = P(hand=(-18, 12) if side else (-7, 12), ang=-118 if side else 160, free=(4, 8) if side else (18, 8), lean=-5 if side else 2, drop=5, sway=5, power=1., jaw=1, head=(-1, 2), fl=(-5, 0) if side else (-2, 0), fr=(3, 0))
        if m == 'Attack': return key([(0, P()), (2, wind), (4, smash), (5, smash), (7, P())], i)
        if m == 'Slam': return key([(0, wind), (2, dict(wind, hand=(2, -17) if side else (-12, -18), ang=20 if side else 4)), (4, smash), (7, smash)], i)
        hold = P(hand=(-11, -4) if side else (-18, -6), ang=-2, free=(-14, -2) if side else (20, -2), head=(0, -1), power=1.2, eyes=1.8, jaw=1, sway=2)
        if m == 'Prep': return dict(key([(0, P()), (4, hold), (7, hold)], i), sway=2 + 2 * math.sin(i * 1.6), bob=i % 2 * .5)
        if m == 'Cast': plant = P(hand=(-14, 8) if side else (-18, 7), ang=0, free=(-15, 7) if side else (22, 6), drop=5, power=1.8, eyes=2, jaw=2, head=(0, 1)); return dict(key([(0, hold), (1, plant), (7, plant)], i), sway=4 * math.sin(i * 1.4), bob=i % 2)
        if m == 'Recover': return key([(0, P(drop=5, power=.8, hand=(-14, 8) if side else (-18, 7), ang=0)), (7, P())], i)
        if m == 'Hit': return P(lean=[2, 3, 3, 2, 2, 1, 1, 0][i], head=(1, 1.5), sway=-2, power=.5, hand=(B['hand'][0] + 2, 10))
        low = P(drop=12, lean=-2, head=(-1, 6), hand=(-14, 4) if side else (-19, 3), ang=0, free=(2, 13) if side else (14, 14), power=-.5, eyes=.2, kneel=1.)
        return dict(key([(0, P(lean=3, head=(2, 0), power=.8)), (2, P(lean=-3, drop=4, head=(0, 3))), (5, low), (7, low)], i), fade=max(0, (i - 4.5) / 3.6))

    def mace(self, cv, hand, ang, p, ph):
        """A war mace grown from a root: a knot of wood gripping a violet heart."""
        f = at(hand, ang); pw = p['power']; cv.line(f(-17), f(20), self.BARK, 3.4); cv.line(f(-16, -.9), f(19, -.9), self.BARK_L); cv.line(f(-14, 1.2), f(18, 1.2), self.BARK_D)
        for l in (-13, -5, 5): cv.line(f(l, -2.2), f(l + 1.6, 2.2), self.GOLD, 1.4)
        c = f(24); cv.ellipse(c[0], c[1], 7, 7, self.BARK, self.BARK_D, self.BARK_L)
        for k in range(8):
            g = at(c, ang + k * 45 + 10); t = g(11 + (k % 2) * 2.4, (k % 3 - 1) * 1.4); cv.poly([g(4, -2.4), t, g(4, 2.4)], self.BARK if k % 2 else self.BARK_L); cv.burn(*t, self.VIO if pw > -.3 else self.BARK_D)
        gem(cv, c[0], c[1], 3.4, self.ROBE, self.VIO, self.VIO_L, pw + .2); cv.vein([f(17), f(8, .6), f(0, -.8), f(-9, .5)], ph, pw - .2, self.RAMP)
        if pw > .7: spark(cv, c[0], c[1], 3 + pw * 1.5, (255, 255, 255), self.VIO_L)

    def arm(self, cv, sh, hand, bend, p, ph, far=False):
        e = elbow(sh, hand, bend); cv.taper(sh, e, 3.6, 3.2, *((self.BLACK, self.IRON, self.BLACK) if far else (self.IRON, self.STEEL, self.BLACK))); cv.taper(e, hand, 3.6, 4.3, *((self.IRON, self.STEEL, self.BLACK) if far else (self.STEEL, self.LITE, self.IRON)))
        cv.ellipse(e[0], e[1], 2.8, 2.6, self.GOLD_D, self.BARK_D, self.GOLD); cv.vein([(e[0], e[1] + 1), (hand[0] - 1, hand[1] - 3)], ph, p['power'] - .3, self.RAMP); cv.ellipse(hand[0], hand[1], 4, 3.7, self.IRON, self.BLACK, self.LITE)
        for k in (-2, 0, 2): cv.line((hand[0] + k, hand[1] + .5), (hand[0] + k, hand[1] + 2.8), self.BLACK)

    def leg(self, cv, hip, ft, side, far=False, knee=0):
        y = ft[1]; k = elbow(hip, (ft[0], y - 4), knee); c = (self.IRON, self.STEEL, self.BLACK) if far else (self.STEEL, self.LITE, self.IRON)
        cv.taper(hip, k, 4.4, 3.8, self.IRON, self.STEEL, self.BLACK); cv.taper(k, (ft[0], y - 3), 3.8, 3.6, *c); cv.poly([(k[0] - 4, k[1] - 1), (k[0], k[1] - 4), (k[0] + 4, k[1] - 1), (k[0], k[1] + 3.4)], self.GOLD_D if far else self.GOLD)
        foot(cv, ft[0], y, side, c[0], c[1], self.BLACK, 1.25); cv.ellipse(ft[0] + 2, y - 7, 2, 1.4, self.MOSS, self.MOSS_D, self.MOSS_L)

    def cape(self, cv, view, x, y, p):
        s = p['sway']; b = GY - 3
        if view == 'Left':
            cv.poly([(x + 1, y - 2), (x + 8, y), (x + 14 + s * .6, y + 18), *reversed(wave(x + 4, b, x + 19 + s * 2, b - 4, 7, 1.6, 0, 1)), (x + 2, y + 14)], self.ROBE); cv.poly([(x + 5, y + 1), (x + 8, y + 2), (x + 15 + s, b - 10), (x + 11 + s, b - 6)], self.ROBE_D); cv.line((x + 8, y), (x + 14 + s * .6, y + 18), self.GOLD); return
        cv.poly([(x - 14, y), *wave(x - 23 + s, b, x + 23 + s, b, 12, 1.6, 0, 2), (x + 14, y)], self.ROBE)
        for k in (-4, -2, 0, 2, 4): cv.poly([(x + k * 2.7 - .8, y + 2), (x + k * 2.7 + 1.2, y + 2), (x + k * 4.6 + 2.2 + s, b - 4), (x + k * 4.6 - .8 + s, b - 4)], self.ROBE_D if k % 4 else self.ROBE_L)
        if view == 'Up':                                                     # the club sigil of his card, grown in gold
            o = x + s * .4
            for dx, dy in ((0, 14), (-4.4, 20), (4.4, 20)): cv.ellipse(o + dx, y + dy, 3.8, 3.8, self.GOLD, self.GOLD_D, self.GOLD_L)
            cv.poly([(o - 1, y + 20), (o + 1, y + 20), (o + 3.4, y + 28), (o - 3.4, y + 28)], self.GOLD)

    def torso(self, cv, view, x, y, p, ph):
        S = self; pw = p['power']
        if view == 'Left':
            cv.poly([(x - 8, y - 1), (x + 8, y - 2), (x + 9, y + 10), (x + 6, y + 18), (x - 7, y + 18), (x - 11, y + 9)], S.IRON); cv.poly([(x - 8, y), (x - 1, y - 1), (x - 2, y + 11), (x - 10, y + 10)], S.STEEL); gem(cv, x - 8, y + 6, 2.6, S.ROBE, S.VIO, S.VIO_L, pw); cv.vein([(x - 7, y + 8), (x - 4, y + 12), (x - 6, y + 17)], ph, pw, S.RAMP); cv.rect(x - 8, y + 16, x + 7, y + 18, S.GOLD); return
        cv.poly([(x - 15, y), (x + 15, y), (x + 14, y + 10), (x + 9, y + 18), (x - 9, y + 18), (x - 14, y + 10)], S.IRON)
        if view == 'Up': return
        cv.poly([(x - 14, y + 1), (x - 1, y + 2), (x - 1, y + 10), (x - 8, y + 12), (x - 13, y + 9)], S.STEEL); cv.poly([(x + 1, y + 2), (x + 14, y + 1), (x + 13, y + 9), (x + 8, y + 12), (x + 1, y + 10)], S.IRON); cv.line((x - 13, y + 1.5), (x - 2, y + 2.5), S.LITE)
        for k in range(2): cv.line((x - 8 + k, y + 13 + k * 2), (x + 8 - k, y + 13 + k * 2), S.STEEL, 1.3)
        cv.line((x - 14, y + 1), (x, y + 5), S.GOLD, 1.4); cv.line((x + 14, y + 1), (x, y + 5), S.GOLD_D, 1.4)
        for a in (((-4, 9), (-9, 8), (-13, 4)), ((4, 9), (9, 10), (12, 5)), ((-2, 11), (-5, 14), (-4, 17)), ((2, 11), (4, 13), (3, 17))): cv.vein([(x + dx, y + dy) for dx, dy in a], ph, pw, S.RAMP)
        cv.ellipse(x, y + 7.5, 5, 5, S.BARK, S.BARK_D, S.BARK_L); gem(cv, x, y + 7.5, 3.4, S.ROBE, S.VIO, S.VIO_L, pw + .1); cv.rect(x - 9, y + 16, x + 9, y + 18.5, S.GOLD); cv.poly([(x - 3, y + 15), (x + 3, y + 15), (x + 2, y + 20), (x - 2, y + 20)], S.GOLD_L)
        for dx, dy, r in ((-11, 10, 2), (-9, 12, 1.5), (12, 8, 1.8)): cv.ellipse(x + dx, y + dy, r, r * .7, S.MOSS, S.MOSS_D, S.MOSS_L)

    def tabard(self, cv, view, x, y, p):
        s = p['sway']
        for k in ((-1, 1) if view != 'Left' else (0,)): cv.poly([(x + k * 9 - 4, y), (x + k * 9 + 4, y), (x + k * 11 + 4.5, y + 9), (x + k * 11, y + 11), (x + k * 11 - 4.5, y + 9)], self.IRON if k else self.STEEL); cv.line((x + k * 11 - 4.5, y + 8.6), (x + k * 11 + 4.5, y + 8.6), self.GOLD_D, 1.3)
        if view == 'Down':
            a, b, c = (x - 5 + s * .3, y + 12), (x + s * .5, min(y + 17, GY - 1)), (x + 5 + s * .3, y + 12); cv.poly([(x - 4.5, y), (x + 4.5, y), c, b, a], self.ROBE); cv.line((x - 4.5, y + 1), a, self.GOLD); cv.line(a, b, self.GOLD_L); cv.line(b, c, self.GOLD); gem(cv, x + s * .3, y + 8, 2, self.ROBE_D, self.GOLD, self.GOLD_L)

    def pauldron(self, cv, x, y, s, p, ph):
        for k, (a, b, t) in enumerate(((6, -13, 2), (11, -8, 2.2), (2, -11, 1.8))): cv.poly([(x + s * (a * .4 - t), y - 3), (x + s * a, y + b), (x + s * (a * .4 + t), y - 2)], self.BARK if k % 2 else self.BARK_L); cv.burn(x + s * a, y + b, self.VIO)
        cv.ellipse(x, y, 9, 7, self.STEEL, self.BLACK, self.LITE); cv.line((x - 7, y + 3), (x + 7, y + 3), self.GOLD, 1.5); cv.line((x - 6.4, y + 5.4), (x + 6.4, y + 5.4), self.IRON, 1.3); cv.vein([(x - 6, y), (x - 2, y - 2), (x + 1, y + 1), (x + 5, y - 1)], ph, p['power'] - .1, self.RAMP)
        for dx, dy, r in ((-3, -5, 2.4), (0, -6, 2), (3 * s, -4.4, 2.2)): cv.ellipse(x + dx, y + dy, r, r * .7, self.MOSS, self.MOSS_D, self.MOSS_L)

    def roots(self, cv, x, y, z, tip):
        """Crown of thorn-roots: tapered, fanned out like antlers, forked, lit at the tips."""
        for k, h in ((-3, 10), (3, 10), (-2, 14), (2, 14), (-1, 14), (1, 14), (0, 19)):
            o = x + k * 2.5 * z; tx, ty = o + k * 1.9 * z, y - h * z; mx, my = o + k * .4 * z, y - h * .5 * z; w = (1.9 if abs(k) % 2 == 0 else 1.5) * z; c = self.BARK if k <= 0 else tone(self.BARK, .78)
            cv.poly([(o - w, y + z), (mx - w * .75, my), (tx, ty), (mx + w * .75, my), (o + w, y + z)], c); cv.line((o - w * .5, y), (mx - w * .3, my), self.BARK_L); cv.line((mx - w * .3, my), (tx, ty + z), self.BARK_L)
            if k:
                s = 1 if k > 0 else -1; cv.poly([(mx - w * .5, my + z), (mx + s * 4.2 * z, my - 4.6 * z), (mx + w * .5, my - z)], self.BARK_D if abs(k) == 1 else c)
            cv.burn(tx - .3, max(0, ty - .4), tip)

    def head(self, cv, view, x, y, p, ph):
        S = self; hot = S.VIO_L if p['eyes'] > .6 else S.ROBE; r = 8.5; beard = (S.BARK_L, S.BARK, S.MOSS)
        self.roots(cv, x, y - 7, 1., S.VIO_L if p['power'] > .6 else S.VIO)
        if view == 'Up':
            cv.ellipse(x, y, 8, 8, S.IRON, S.BLACK, S.STEEL); cv.poly([(x - 7, y + 1), (x + 7, y + 1), (x + 8, y + 9), (x - 8, y + 9)], S.STEEL)
            for k in (-4, 0, 4): cv.line((x + k, y - 5), (x + k, y + 8), S.BLACK)
        elif view == 'Down':
            cv.poly([(x - 8, y - 6), (x + 8, y - 6), (x + 8, y + 4), (x + 5, y + 8), (x - 5, y + 8), (x - 8, y + 4)], S.STEEL); cv.poly([(x - 6, y - 4), (x + 6, y - 4), (x + 5.5, y + 5), (x - 5.5, y + 5)], S.VOID)
            cv.poly([(x - 1.4, y - 6), (x + 1.4, y - 6), (x + 1, y + 2), (x, y + 4), (x - 1, y + 2)], S.LITE)
            for s in (-1, 1):
                cv.line((x + s * 2, y - .6), (x + s * 5.4, y - 2), S.VIO, 1.8, True); cv.burn(x + s * 3.4, y - 1.2, hot)
                cv.poly([(x + s * 8, y - 2), (x + s * 5, y + 1), (x + s * 5, y + 9), (x + s * 8, y + 6)], S.IRON if s > 0 else S.STEEL); cv.line((x + s * 7.6, y - 1), (x + s * 7.6, y + 6), S.GOLD)
            for k in range(-4, 5): cv.line((x + k * 1.25, y + 4 + (p['jaw'] if abs(k) < 3 else 0)), (x + k * 1.05 + math.sin(k + ph * TAU) * .5, y + 14 - abs(k) * .9 + (k % 2) * 1.6), beard[(k + 9) % 3], 1.5)      # beard of roots
            if p['jaw'] > .6: cv.line((x - 2, y + 4), (x + 2, y + 4), S.VIO, 1.6, True)
        else:
            cv.poly([(x - 6, y - 6), (x + 7, y - 6), (x + 8, y + 5), (x + 4, y + 9), (x - 3, y + 7), (x - 6, y + 2)], S.STEEL); cv.poly([(x - 6.6, y - 3), (x - .6, y - 3), (x - 1, y + 4), (x - 6, y + 4)], S.VOID); cv.poly([(x - 8, y - 1), (x - 6, y - 5), (x - 5, y + 3)], S.LITE)
            cv.line((x - 5.4, y - 1.4), (x - 2, y - .6), S.VIO, 1.8, True); cv.burn(x - 4.4, y - 1.2, hot); cv.line((x, y - 4), (x, y + 6), S.GOLD)
            for k in range(6): cv.line((x - 6 + k * 1.5, y + 4.4), (x - 8 + k * 1.5 + math.sin(k + ph * TAU) * .5, y + 13 - k * .9), beard[k % 3], 1.5)
        cv.poly([(x - r, y - 8), (x + r, y - 8), (x + r - .5, y - 4.4), (x, y - 3), (x - r + .5, y - 4.4)], S.GOLD); cv.line((x - r, y - 7.6), (x + r, y - 7.6), S.GOLD_L)

    def draw(self, cv, view, p, ph):
        j = self.joints(view, p); x, sx, sh, hip, m, ow = GX, j['sx'], j['sh'], j['hip'], j['m'], j['ow']; A = (p, ph); kn = p['kneel']
        def legs():
            if j['side']: self.leg(cv, (x + 3, hip), (x + 4 + p['fr'][0] + kn * 8, GY - p['fr'][1]), True, True, 1 + p['fr'][1] * .5 + p['drop'] * .3); self.leg(cv, (x - 3, hip), (x - 3 + p['fl'][0] - kn * 6, GY - p['fl'][1]), True, False, 1 + p['fl'][1] * .5 - p['drop'] * .3)
            else:
                for s, f in ((-1, p['fl']), (1, p['fr'])): self.leg(cv, (x + s * 6, hip), (x + s * (9 + p['drop'] * .3) + f[0], GY - f[1]), False, False, -s * p['drop'] * .35)
        wp = lambda: (self.mace(cv, j['hand'], p['ang'] * m, *A), self.arm(cv, (sx - m * ow, sh + 3), j['hand'], 3 * m, *A)); fr = lambda: self.arm(cv, (sx + m * (ow or 4), sh + 3), j['free'], -3 * m, *A, j['side'])
        cape = lambda: self.cape(cv, view, sx, sh, p); tor = lambda: self.torso(cv, view, sx, sh, *A); head = lambda: self.head(cv, view, j['hx'], j['hy'], *A); pd = lambda s: self.pauldron(cv, sx + s * 17, sh + 1, s, *A); tab = lambda: self.tabard(cv, view, x + p['lean'] * .4, hip - 1, p)
        if view == 'Up': fr(); wp(); legs(); tor(); cape(); pd(-1); pd(1); head()
        elif j['side']: fr(); cape(); legs(); tab(); tor(); head(); wp(); self.pauldron(cv, sx + 2, sh + 2, 1, *A)
        else: cape(); legs(); tab(); tor(); fr(); pd(1); wp(); pd(-1); head()
        self.aura = (x, GY - 18, 27, 18, 4 + int(max(0, p['power']) * 12), self.MOTES)

    def bust(self, cv):
        S = self; x, y = 32, 30; ph = .35
        cv.poly([(1, 63), (7, 46), (20, 40), (44, 40), (57, 46), (63, 63)], S.ROBE); cv.poly([(14, 63), (17, 46), (47, 46), (50, 63)], S.IRON); cv.poly([(16, 62), (19, 48), (31, 50), (31, 63)], S.STEEL); cv.line((17, 47), (32, 54), S.GOLD, 2); cv.line((47, 47), (32, 54), S.GOLD_D, 2)
        cv.ellipse(32, 58, 7, 6.4, S.BARK, S.BARK_D, S.BARK_L); gem(cv, 32, 58, 4.6, S.ROBE, S.VIO, S.VIO_L, .5); cv.vein([(26, 57), (21, 53), (17, 56)], ph, .6, S.RAMP); cv.vein([(38, 57), (43, 54), (47, 57)], ph + .4, .6, S.RAMP)
        for s in (-1, 1):
            X = 32 + s * 21
            for k, (a, b, t) in enumerate(((5, -22, 3), (11, -14, 3), (-2, -17, 2.6))): cv.poly([(X + s * (a * .4 - t), 48), (X + s * a, 54 + b), (X + s * (a * .4 + t), 50)], S.BARK if k % 2 else S.BARK_L); cv.burn(X + s * a, 53.6 + b, S.VIO_L)
            cv.ellipse(X, 56, 12, 9, S.STEEL, S.BLACK, S.LITE); cv.line((X - 10, 60), (X + 10, 60), S.GOLD, 2); cv.vein([(X - 8, 55), (X - 3, 52), (X + 2, 56), (X + 7, 53)], ph, .5, S.RAMP)
            for dx, dy, r in ((-4, -7, 3.2), (0, -8, 3), (4, -6, 3)): cv.ellipse(X + dx, 56 + dy, r, r * .65, S.MOSS, S.MOSS_D, S.MOSS_L)
        self.roots(cv, x, y - 11, .97, S.VIO_L)
        cv.poly([(x - 14, y - 10), (x + 14, y - 10), (x + 14, y + 8), (x + 9, y + 15), (x - 9, y + 15), (x - 14, y + 8)], S.STEEL); cv.poly([(x + 9, y - 10), (x + 14, y - 10), (x + 14, y + 8), (x + 9, y + 15)], S.IRON)
        cv.poly([(x - 11, y - 6), (x + 11, y - 6), (x + 10, y + 9), (x - 10, y + 9)], S.VOID); cv.poly([(x - 11, y - 6), (x - 2, y - 2), (x - 2, y + 1), (x - 10, y - 2)], S.LITE); cv.poly([(x + 11, y - 6), (x + 2, y - 2), (x + 2, y + 1), (x + 10, y - 2)], S.STEEL)
        cv.poly([(x - 2.4, y - 9), (x + 2.4, y - 9), (x + 2, y + 4), (x, y + 8), (x - 2, y + 4)], S.LITE); cv.line((x, y - 8), (x, y + 6), (206, 202, 214))
        for s in (-1, 1):
            cv.poly([(x + s * 3.4, y + 1.6), (x + s * 9.6, y - 1), (x + s * 8.6, y + 2.4), (x + s * 5, y + 3.6)], S.VIO); cv.line((x + s * 4.4, y + 2), (x + s * 8.4, y + .4), S.VIO_L, burn=True); cv.burn(x + s * 6, y + 1.2, (255, 255, 255)); cv.line((x + s * 13, y - 8), (x + s * 13, y + 9), S.GOLD, 1.6); cv.vein([(x + s * 12, y + 8), (x + s * 9, y + 5), (x + s * 10, y + 1)], ph, .4, S.RAMP)
        for k in range(-7, 8): cv.line((x + k * 1.45, y + 8), (x + k * 1.3 + math.sin(k * 2) * 1.2, y + 27 - abs(k) * 1.5 + (k % 3) * 2), (S.BARK_L, S.BARK, S.BARK_D, S.MOSS)[(k + 8) % 4], 2)
        cv.poly([(x - 15, y - 12), (x + 15, y - 12), (x + 14, y - 7), (x, y - 4.6), (x - 14, y - 7)], S.GOLD); cv.line((x - 15, y - 11.4), (x + 15, y - 11.4), S.GOLD_L); gem(cv, x, y - 8.6, 2.8, S.ROBE, S.VIO, S.VIO_L, .6)


# ---------------------------------------------------------------- ACE, THE FROST EXECUTIONER
class Ace(Boss):
    HIP, CHEST, HEAD, OW = 21, 16, 9.5, 9.5
    BLACK, NAVY, STEEL, LITE = (10, 14, 28), (26, 40, 74), (50, 78, 124), (104, 142, 190)
    CAPE_D, CAPE, CAPE_L = (16, 34, 76), (30, 64, 128), (58, 108, 180)
    ICE_D, ICE, ICE_L, WHITE = (62, 126, 190), (124, 198, 240), (204, 236, 252), (248, 254, 255)
    RAMP = [(22, 54, 110), (38, 100, 172), (76, 166, 226), (150, 218, 250), WHITE]
    MOTES = [WHITE, ICE, ICE_L]
    BASE = dict(hand=(-14, 14), ang=-158, free=(12, 14))

    def pose(self, m, i, side):
        w = TAU * i / 8; n = math.sin(w); B = dict(hand=(-8, 14), ang=-142, free=(3, 14)) if side else self.BASE; P = lambda **k: pose(B, **k)
        if m == 'Idle': return P(bob=.8 * (1 - math.cos(w)), sway=n * 1.4, power=.1 + .12 * n)
        if m == 'Move': fl, fr = stride(i, side, 7, 4.5); return P(fl=fl, fr=fr, bob=1.2 * abs(math.cos(w)), lean=-2 if side else math.sin(w + .6), sway=3 + n * 1.8, hand=(B['hand'][0] + (n * 2 if side else 0), B['hand'][1] - abs(n) * .7), power=.12)
        wind = P(hand=(9, -10) if side else (14, -8), ang=70 if side else 52, free=(-5, 6) if side else (10, 2), lean=3 if side else 1.5, sway=-1, power=.6, fl=(1, 0), fr=(4, 0) if side else (2, 0))
        cut = P(hand=(-16, 5) if side else (-15, 6), ang=-96 if side else -112, free=(7, 5) if side else (14, 4), lean=-5 if side else -2, drop=4, sway=7, power=1., fl=(-7, 0) if side else (-4, 0), fr=(5, 0) if side else (3, 0))
        if m == 'Attack': return key([(0, P()), (2, wind), (4, cut), (5, cut), (7, P())], i)
        ready = P(hand=(-9, 5) if side else (-5, 8), ang=-6 if side else 0, free=(-7, 8) if side else (1, 10), power=.6, eyes=1.5)
        if m == 'Ready': return dict(key([(0, P()), (4, ready), (7, ready)], i), sway=2 * n)
        hail = P(hand=(-8, -13) if side else (-11, -14), ang=-6, free=(-6, 6) if side else (15, 3), head=(0, -1.5), power=1.2, eyes=1.8, sway=3)
        if m == 'HailPrep': return dict(key([(0, ready), (4, hail), (7, hail)], i), sway=3 + 2 * math.sin(i * 1.7))
        if m == 'HailCast': point = P(hand=(-17, 0) if side else (-17, -2), ang=-78 if side else -54, free=(5, 3) if side else (16, -4), lean=-3 if side else -1, power=1.7, eyes=2, drop=2, sway=5); return dict(key([(0, hail), (2, point), (7, point)], i), sway=5 + 3 * math.sin(i * 1.5))
        kneel = P(hand=(-10, 2) if side else (0, 4), ang=180, free=(-8, 3) if side else (3, 4), drop=9, head=(0, 3), power=1., eyes=1.4, kneel=1.)
        if m == 'RainPrep': return dict(key([(0, dict(ready, ang=180)), (3, dict(hail, ang=180)), (5, kneel), (7, kneel)], i), sway=2 * math.sin(i))
        if m == 'RainCast': rise = P(hand=(-11, -4) if side else (-18, -10), ang=-20 if side else -34, free=(-12, -9) if side else (18, -11), head=(0, -2), power=1.9, eyes=2, bob=-2); return dict(key([(0, dict(kneel, ang=-160)), (2, rise), (7, rise)], i), sway=6 * math.sin(i * 1.4))
        if m == 'Recover': return key([(0, P(power=.7, drop=3, head=(0, 1))), (7, P())], i)
        if m == 'Hit': return P(lean=[2, 3, 3, 2, 2, 1, 1, 0][i], head=(1.5, 1), sway=-3, power=.5, free=(5, 8) if side else (9, 7))
        low = P(hand=(-10, 2) if side else (-12, 2), ang=-180, free=(3, 12) if side else (9, 13), drop=10, head=(-1, 6), power=-.5, eyes=.2, kneel=1.)
        return dict(key([(0, P(lean=3, head=(2, 0), power=.8)), (2, P(lean=-2, drop=3, head=(0, 3))), (5, low), (7, low)], i), fade=max(0, (i - 4.5) / 3.6))

    def sword(self, cv, hand, ang, p, ph):
        f = at(hand, ang); pw = p['power']; cv.line(f(-9), f(4), self.STEEL, 1.8)
        for l in (-7, -4, -1): cv.line(f(l, -1), f(l + 1, 1), self.LITE)
        gem(cv, *f(-10.5), 1.8, self.NAVY, self.ICE, self.WHITE, pw)
        for l, s in ((13, -1), (19, 1), (25, -1)): cv.poly([f(l, s * 2.2), f(l + 4, s * 5.8), f(l + 5, s * 2)], self.ICE_L if s < 0 else self.ICE)     # frozen barbs
        cv.poly([f(8, -2.8), f(20, -3.4), f(31, -2.2), f(40, .6), f(33, 1.6), f(20, 3), f(8, 2.8)], self.ICE); cv.poly([f(8, .2), f(39, .6), f(32, 1.8), f(20, 3), f(8, 2.8)], self.ICE_D); cv.line(f(8, -2.4), f(30, -2), self.WHITE); cv.line(f(8, 0), f(37, .4), self.ICE_L)
        cv.poly([f(4, -2), f(6, -8.5), f(8, -3), f(9, 0), f(8, 3), f(6, 8.5), f(4, 2)], self.STEEL); cv.line(f(5.4, -7), f(5, 0), self.LITE); gem(cv, *f(6), 1.8, self.NAVY, self.ICE_L, self.WHITE, pw); cv.vein([f(9), f(18, .5), f(28, -.4), f(36, .3)], ph, pw, self.RAMP)
        if pw > .8: spark(cv, *f(39), 2 + pw, self.WHITE, self.ICE)

    def arm(self, cv, sh, hand, bend, p, ph, far=False):
        e = elbow(sh, hand, bend); cv.taper(sh, e, 2.3, 2, self.NAVY, self.STEEL, self.BLACK); cv.taper(e, hand, 2.6, 2.4, *((self.NAVY, self.STEEL, self.BLACK) if far else (self.STEEL, self.LITE, self.NAVY)))
        cv.poly([(e[0] - 1.5, e[1] + 1), (e[0] + (3 if bend < 0 else -3), e[1] - 4), (e[0] + 1.5, e[1] - 1)], self.ICE); cv.ellipse(hand[0], hand[1], 2.5, 2.3, self.NAVY, self.BLACK, self.LITE)

    def leg(self, cv, hip, ft, side, far=False, knee=0):
        y = ft[1]; k = elbow(hip, (ft[0], y - 3), knee); c = (self.NAVY, self.STEEL, self.BLACK) if far else (self.STEEL, self.LITE, self.NAVY)
        cv.taper(hip, k, 3, 2.4, self.NAVY, self.STEEL, self.BLACK); cv.taper(k, (ft[0], y - 3), 2.7, 2.1, *c); cv.poly([(k[0] - 2.4, k[1]), (k[0], k[1] - 5), (k[0] + 2.4, k[1]), (k[0], k[1] + 3)], self.ICE_D if far else self.ICE); foot(cv, ft[0], y, side, c[0], c[1], self.BLACK, .95, True)

    def cape(self, cv, view, x, y, p):
        s = p['sway']; b = GY - 5
        if view == 'Left':
            tips = wave(x + 3, b, x + 17 + s * 2.2, b - 5, 8, 2.2, 0, 1); cv.poly([(x, y - 1), (x + 5, y), (x + 10 + s * .8, y + 16), *reversed(tips), (x + 1, y + 14)], self.CAPE); cv.poly([(x + 4, y + 2), (x + 6, y + 4), (x + 13 + s * 1.3, b - 10), (x + 8 + s, b - 7)], self.CAPE_D); cv.line((x + 5, y), (x + 10 + s * .8, y + 16), self.CAPE_L)
        else:
            tips = wave(x - 17 + s, b, x + 17 + s, b, 11, 2.6, 0, 3); cv.poly([(x - 10, y), *tips, (x + 10, y)], self.CAPE)
            for k in (-3, -1, 1, 3): cv.poly([(x + k * 2.6 - .7, y + 2), (x + k * 2.6 + .9, y + 2), (x + k * 4.6 + 1.6 + s, b - 5), (x + k * 4.6 - 1 + s, b - 5)], self.CAPE_D if k % 3 else self.CAPE_L)
            if view == 'Up':                                                 # the Ace's diamond
                o = x + s * .3
                for r, q, c in ((6, 9, self.ICE_D), (3.6, 6, self.ICE_L)): cv.poly([(o, y + 18 - q), (o + r, y + 18), (o, y + 18 + q), (o - r, y + 18)], c)
        for t in tips[::2]: cv.poly([(t[0] - 1.4, t[1] - 3), (t[0] + 1.4, t[1] - 3), (t[0], t[1] + 2.6)], self.ICE_L)          # icicles on the hem

    def torso(self, cv, view, x, y, p, ph):
        S = self; pw = p['power']
        if view == 'Left':
            cv.poly([(x - 5.5, y), (x + 5, y - 1), (x + 5, y + 9), (x + 3.6, y + 16), (x - 4, y + 16), (x - 7, y + 7)], S.NAVY); cv.poly([(x - 5, y + 1), (x - 1, y), (x - 2, y + 9), (x - 6.2, y + 7)], S.STEEL); cv.vein([(x - 5, y + 3), (x - 3, y + 8), (x - 4, y + 14)], ph, pw, S.RAMP); gem(cv, x - 5, y + 6, 1.8, S.NAVY, S.ICE_L, S.WHITE, pw); cv.rect(x - 5, y + 14, x + 4.5, y + 15.6, S.LITE); return
        cv.poly([(x - 10, y), (x + 10, y), (x + 8.5, y + 8), (x + 5, y + 16), (x - 5, y + 16), (x - 8.5, y + 8)], S.NAVY)
        if view == 'Up': return
        cv.poly([(x - 9, y + 1), (x - .5, y + 2), (x - .5, y + 10), (x - 7, y + 8)], S.STEEL); cv.line((x - 9, y + 1), (x - 1, y + 3), S.LITE)
        for k in range(2): cv.line((x - 5.4 + k * .3, y + 10.6 + k * 2), (x + 5.4 - k * .3, y + 10.6 + k * 2), S.STEEL, 1.2)
        for q, d in (((-2, 8, -5, 5, -8, 3), 0), ((2, 8, 5, 6, 8, 2), .4), ((0, 9, 1.5, 12, -.5, 15), .7)): cv.vein([(x + q[k], y + q[k + 1]) for k in (0, 2, 4)], ph + d, pw, S.RAMP)
        gem(cv, x, y + 6, 3, S.ICE_D, S.ICE, S.WHITE, pw + .2); cv.rect(x - 5.6, y + 14.5, x + 5.6, y + 16, S.LITE)

    def tassets(self, cv, view, x, y, p):
        s = p['sway'] * .3
        for k in ((-1, 1) if view != 'Left' else (0,)): cv.poly([(x + k * 5 - 2.8, y), (x + k * 5 + 2.8, y), (x + k * 7.4 + 2.6 + s, y + 9), (x + k * 7 + s, y + 13), (x + k * 6.4 - 2.6 + s, y + 9)], self.STEEL if k <= 0 else self.NAVY); cv.line((x + k * 6.4 - 2.6 + s, y + 9), (x + k * 7 + s, y + 13), self.ICE_L)
        if view == 'Down': cv.poly([(x - 2.2, y), (x + 2.2, y), (x + 2.6 + s, y + 12), (x + s, y + 18), (x - 2.6 + s, y + 12)], self.CAPE); cv.line((x - 2.2, y + 1), (x - 2.6 + s, y + 12), self.CAPE_L); cv.line((x - 2.6 + s, y + 12), (x + s, y + 18), self.ICE_L)

    def spikes(self, cv, x, y, s, z=1.):
        for k, (a, b, t) in enumerate(((4, -14, 1.8), (10, -11, 2), (12, -4, 1.8))): t0 = (x + s * a * z, y + b * z); cv.poly([(x + s * (a * .25 - t) * z, y + (k - 2) * z), t0, (x + s * (a * .25 + t) * z, y + (k - 1) * z)], (self.ICE, self.ICE_L, self.ICE_D)[k]); cv.line((x + s * (a * .25 - t * .5) * z, y + (k - 2) * z), t0, self.WHITE)

    def pauldron(self, cv, x, y, s): self.spikes(cv, x, y, s); cv.ellipse(x, y, 5.8, 4.6, self.STEEL, self.NAVY, self.LITE); cv.line((x - 4.6, y + 2.6), (x + 4.6, y + 2.6), self.ICE, 1.2)

    def crown(self, cv, x, y, z=1.):
        for k, h in ((-2, 10), (2, 10), (-1, 14), (1, 13), (0, 19)): o = x + k * 3 * z; t = (o + k * 1.1 * z - .6, y - h * z); cv.poly([(o - 1.7 * z, y), t, (o + 1.9 * z, y)], self.ICE if k <= 0 else self.ICE_D); cv.poly([(o - 1.7 * z, y), t, (o - .2, y)], self.ICE_L); cv.dot(t[0] * 2, t[1] * 2, self.WHITE)

    def head(self, cv, view, x, y, p, ph):
        S = self; hot = S.WHITE if p['eyes'] > .6 else S.ICE_D; self.crown(cv, x, y - 5)
        if view == 'Up': cv.ellipse(x, y, 6.6, 7.4, S.NAVY, S.BLACK, S.STEEL); cv.line((x, y - 7), (x, y + 7), S.LITE); cv.poly([(x - 6, y + 2), (x + 6, y + 2), (x + 7, y + 8), (x - 7, y + 8)], S.STEEL); return
        if view == 'Down':
            cv.poly([(x - 6.6, y - 5), (x, y - 8), (x + 6.6, y - 5), (x + 6.4, y + 3), (x + 3, y + 8), (x, y + 10), (x - 3, y + 8), (x - 6.4, y + 3)], S.STEEL); cv.poly([(x + 1, y - 7), (x + 6.6, y - 5), (x + 6.4, y + 3), (x + 3, y + 8), (x + 1, y + 9)], S.NAVY); cv.poly([(x - 5.6, y - 2.6), (x, y - .6), (x + 5.6, y - 2.6), (x + 4.6, y + 2), (x, y + 3.6), (x - 4.6, y + 2)], S.BLACK)
            cv.line((x, y - 7), (x, y + 9), S.LITE)
            for s in (-1, 1): cv.line((x + s * 1.6, y + 1), (x + s * 4.8, y - .6), S.ICE, 1.4, True); cv.burn(x + s * 3, y, hot); cv.line((x + s * 3, y + 5), (x + s * 2, y + 8), S.BLACK)
            for k in (-1.6, 0, 1.6): cv.poly([(x + k - .8, y + 8), (x + k + .8, y + 8), (x + k, y + 13 - abs(k))], S.ICE_L)                                        # frozen breath
        else:
            cv.poly([(x - 6, y - 4), (x - 1, y - 8), (x + 6, y - 5), (x + 6.5, y + 4), (x + 2, y + 8), (x - 4, y + 9), (x - 6.4, y + 4)], S.STEEL); cv.poly([(x + 1, y - 7), (x + 6, y - 5), (x + 6.5, y + 4), (x + 2, y + 8)], S.NAVY); cv.poly([(x - 7, y - 2.6), (x - .6, y - 1.4), (x - 1, y + 2.4), (x - 6.4, y + 2)], S.BLACK)
            cv.line((x - 5.8, y - .4), (x - 2.4, y + .4), S.ICE, 1.4, True); cv.burn(x - 4.8, y - .2, hot); cv.poly([(x - 7, y + 2), (x - 3, y + 3), (x - 5, y + 10)], S.LITE); cv.poly([(x - 5.6, y + 8), (x - 3.4, y + 8), (x - 5.4, y + 13)], S.ICE_L)
        cv.poly([(x - 7, y - 6), (x, y - 4.4), (x + 7, y - 6), (x + 6.6, y - 3.6), (x, y - 1.8), (x - 6.6, y - 3.6)], S.LITE)
        if view == 'Down': gem(cv, x, y - 3.6, 1.7, S.ICE_D, S.ICE, S.WHITE, p['power'])

    def draw(self, cv, view, p, ph):
        j = self.joints(view, p); x, sx, sh, hip, m, ow = GX, j['sx'], j['sh'], j['hip'], j['m'], j['ow']; A = (p, ph); kn = p['kneel']
        def legs():
            if j['side']: self.leg(cv, (x + 2, hip), (x + 2 + p['fr'][0] + kn * 7, GY - p['fr'][1]), True, True, 1.2 + p['fr'][1] * .5 + kn * 4); self.leg(cv, (x - 1, hip), (x - 1 + p['fl'][0] - kn * 6, GY - p['fl'][1]), True, False, 1.2 + p['fl'][1] * .5 - kn * 4)
            else:
                for s, f in ((-1, p['fl']), (1, p['fr'])): self.leg(cv, (x + s * 3.6, hip), (x + s * (5 + p['drop'] * .4) + f[0], GY - f[1]), False, view == 'Down' and s > 0, -s * p['drop'] * .3)
        wp = lambda: (self.sword(cv, j['hand'], p['ang'] * m, *A), self.arm(cv, (sx - m * ow, sh + 2.5), j['hand'], 2.4 * m, *A)); fr = lambda: self.arm(cv, (sx + m * (ow or 2.5), sh + 2.5), j['free'], -2.4 * m, *A, j['side'])
        cape = lambda: self.cape(cv, view, sx, sh, p); tor = lambda: self.torso(cv, view, sx, sh, *A); head = lambda: self.head(cv, view, j['hx'], j['hy'], *A); pd = lambda s: self.pauldron(cv, sx + s * 10.5, sh + 1, s); tas = lambda: self.tassets(cv, view, x + p['lean'] * .4, hip - 1, p)
        if view == 'Up': fr(); wp(); legs(); tor(); cape(); pd(-1); pd(1); head()
        elif j['side']: fr(); cape(); legs(); tas(); tor(); head(); wp(); self.pauldron(cv, sx + 1.5, sh + 1.5, 1)
        else: cape(); legs(); tas(); tor(); fr(); pd(1); pd(-1); head(); wp()
        if abs(p['ang']) > 170: cv.cut_below(GY + 1)                           # the blade is planted in the ground
        self.aura = (x, GY - 26, 22, 24, 5 + int(max(0, p['power']) * 12), self.MOTES)

    def bust(self, cv):
        S = self; x, y = 32, 32; ph = .4
        cv.poly([(4, 63), (9, 47), (22, 42), (42, 42), (55, 47), (60, 63)], S.CAPE); cv.poly([(17, 63), (19, 47), (45, 47), (47, 63)], S.NAVY); cv.poly([(19, 62), (21, 49), (31, 51), (31, 63)], S.STEEL); cv.line((20, 48), (31, 52), S.LITE, 1.4); cv.vein([(29, 59), (25, 55), (21, 53)], ph, .7, S.RAMP); cv.vein([(35, 59), (39, 56), (44, 52)], ph + .4, .7, S.RAMP); gem(cv, 32, 58, 4.4, S.ICE_D, S.ICE, S.WHITE, .5)
        for s in (-1, 1): X = 32 + s * 20; self.spikes(cv, X, 54, s, 1.6); cv.ellipse(X, 56, 9.6, 7.8, S.STEEL, S.NAVY, S.LITE); cv.line((X - 8, 60), (X + 8, 60), S.ICE, 1.6); cv.vein([(X - 6, 55), (X - 2, 52), (X + 2, 55), (X + 6, 53)], ph, .4, S.RAMP)
        self.crown(cv, x, y - 8, 1.45); cv.rect(26, 42, 38, 50, S.BLACK)
        cv.poly([(x - 12, y - 8), (x, y - 14), (x + 12, y - 8), (x + 12, y + 5), (x + 6, y + 14), (x, y + 18), (x - 6, y + 14), (x - 12, y + 5)], S.STEEL); cv.poly([(x + 1, y - 13), (x + 12, y - 8), (x + 12, y + 5), (x + 6, y + 14), (x + 1, y + 17)], S.NAVY)
        cv.poly([(x - 10.4, y - 4.6), (x - 1.6, y - .6), (x + 1.6, y - .6), (x + 10.4, y - 4.6), (x + 9, y + 3), (x + 2, y + 5.6), (x - 2, y + 5.6), (x - 9, y + 3)], S.BLACK)
        for s in (-1, 1):
            cv.poly([(x + s * 2.6, y + 2.4), (x + s * 8.8, y - 1), (x + s * 8, y + 1.8), (x + s * 4.6, y + 3.4)], S.ICE); cv.line((x + s * 3.6, y + 2.4), (x + s * 8, y), S.WHITE, burn=True); cv.burn(x + s * 5.4, y + 1.2, S.WHITE); cv.vein([(x + s * 11, y + 5), (x + s * 8, y + 7), (x + s * 9, y + 10)], ph, .4, S.RAMP)
            for k in range(3): cv.line((x + s * (4 + k * 2), y + 9 - k), (x + s * (3.4 + k * 1.6), y + 13 - k), S.BLACK, 1.2)
        cv.poly([(x - 1.6, y - 2), (x + 1.6, y - 2), (x + 2, y + 10), (x, y + 18), (x - 2, y + 10)], S.LITE); cv.line((x, y), (x, y + 16), S.ICE_L)
        for k in (-4, -2, 0, 2, 4): cv.poly([(x + k * 1.2 - 1.2, y + 13.5 - abs(k) * .7), (x + k * 1.2 + 1.2, y + 13.5 - abs(k) * .7), (x + k * 1.1, y + 23 - abs(k) * 1.5)], S.ICE_L if k % 4 else S.ICE)
        cv.poly([(x - 13, y - 11), (x, y - 8), (x + 13, y - 11), (x + 12.4, y - 6.6), (x, y - 3), (x - 12.4, y - 6.6)], S.LITE); cv.line((x - 13, y - 10.6), (x, y - 7.6), S.ICE_L); gem(cv, x, y - 6.4, 2.8, S.ICE_D, S.ICE, S.WHITE, .6)


# ---------------------------------------------------------------- JOKER, THE FINAL CONDUCTOR
class Joker(Boss):
    HIP, CHEST, HEAD, OW, HX = 23, 15, 10.5, 8.5, 1
    BLACK, INK, PLUM, VIOLET, LILAC = (14, 8, 22), (34, 18, 52), (66, 30, 98), (112, 50, 162), (170, 106, 220)
    RED_D, RED, RED_L = (92, 16, 48), (158, 30, 70), (206, 64, 100)
    GOLD_D, GOLD, GOLD_L = (116, 80, 34), (206, 158, 66), (252, 222, 136)
    MASK, MASK_D, MASK_L = (228, 218, 224), (158, 136, 172), (252, 248, 246)
    MAG, MAG_L = (236, 62, 232), (255, 198, 255)
    RAMP = [(76, 14, 98), (136, 28, 168), (204, 48, 220), (246, 116, 246), MAG_L]
    MOTES = [LILAC, GOLD_L, MAG]
    BASE = dict(hand=(-15, 10), ang=-38, free=(14, 11))

    def __init__(self, corrupt=False): self.corrupt = corrupt

    def pose(self, m, i, side):
        w = TAU * i / 8; n, c = math.sin(w), math.cos(w); sd = side; B = dict(hand=(-12, 8), ang=-62, free=(4, 13)) if sd else self.BASE; P = lambda **k: pose(B, **k)
        if m == 'Idle': return P(bob=.8 * (1 - c), sway=n * 1.8, head=(n * .8, 0), hand=(B['hand'][0], B['hand'][1] + c * .8), ang=B['ang'] + n * 8, power=.1 + .12 * n)
        if m == 'Move': fl, fr = stride(i, sd, 7, 5); return P(fl=fl, fr=fr, bob=1.6 * abs(c), lean=-1.5 if sd else 1.4 * math.sin(w + .6), sway=3 + n * 2, head=(math.sin(w + 1) * 1.2, 0), hand=(B['hand'][0], B['hand'][1] - 1 + n), ang=B['ang'] + n * 12, power=.12)
        if m == 'Cards': return P(hand=(-11, 2) if sd else (-16, 1), ang=-30, free=(-12, 4) if sd else (17, -2 + n), head=(0, -1), power=.7, eyes=1.5, jaw=1, sway=2 * n)
        up = P(hand=(-9, -11) if sd else (-14, -12), ang=-10 + 14 * n, free=(-7, 5) if sd else (16, 2), head=(0, -1), power=1., eyes=1.7, jaw=1)
        tgt = {'JackPrep': dict(up, free=(-12, 12) if sd else (17, 12), drop=3), 'QueenPrep': up, 'KingPrep': dict(up, hand=(-15, 12) if sd else (-17, 13), ang=-150 + 6 * n, free=(-10, 10) if sd else (17, 13), drop=6, head=(0, 2)),
               'HailPrep': dict(up, free=(-11, -8) if sd else (17, -9), ang=-40), 'RainPrep': dict(up, hand=(-7, -15) if sd else (-8, -17), ang=0, free=(-3, -13) if sd else (8, -17), head=(0, -2))}
        if m in tgt: return dict(key([(0, P()), (3, tgt[m]), (7, tgt[m])], i), sway=3 * math.sin(i * 1.5))
        if m == 'Cast': return P(hand=(-17, 2) if sd else (-19, -3 * n), ang=-84 if sd else -62 + 16 * c, free=(6, 2) if sd else (20, -3 + 3 * n), lean=-2 if sd else 0, power=1.6, eyes=2, jaw=2, sway=6 * math.sin(i * 1.4), bob=-1)
        if m == 'Transition': return P(hand=(-14, 0) if sd else (-19, -3 + c), ang=-60, free=(8, 2) if sd else (19, -3 - c), head=(n * 1.4, -2), power=1.7, eyes=2, jaw=3, bob=-2 + n, sway=6 * math.sin(i * 1.9))
        if m == 'Recover': return key([(0, P(drop=3, head=(0, 2), power=.7)), (7, P())], i)
        if m == 'Hit': return P(lean=[2, 3, 3, 2, 2, 1, 1, 0][i], head=(-1.5, 1), sway=-3, power=.5, free=(7, 6) if sd else (12, 5))
        bow = P(drop=9, lean=-3, head=(-3, 7), hand=(-13, 10) if sd else (-16, 12), ang=-110, free=(-3, 8) if sd else (3, 8), power=-.3, eyes=.3, jaw=2, kneel=.8)      # a last bow
        return dict(key([(0, P(lean=3, head=(2, 0), power=1.)), (2, P(lean=-2, head=(-1, 1), hand=(-12, 0), free=(8, 0) if sd else (18, 0), jaw=3, power=1.4)), (5, bow), (7, bow)], i), fade=max(0, (i - 4.5) / 3.6))

    def baton(self, cv, hand, ang, p, ph):
        f = at(hand, ang); pw = p['power']; cv.line(f(-5), f(3), self.GOLD, 2); cv.ellipse(*f(-6), 1.8, 1.8, self.GOLD, self.GOLD_D, self.GOLD_L); cv.line(f(3), f(22), self.MASK, 1.1); spark(cv, *f(23), 1.2 + max(0, pw) * 1.4, (255, 255, 255), self.MAG if self.corrupt or pw > .6 else self.GOLD_L)
        if pw > .8:                                                             # a ribbon of light follows the baton
            for k in range(16): a = math.radians(ang + 14 + k * 5); r = 23 - k * .25; cv.dot((hand[0] + math.sin(a) * r) * 2, (hand[1] - math.cos(a) * r) * 2, self.MAG_L if k < 4 else self.MAG if k < 10 else self.VIOLET)

    def arm(self, cv, sh, hand, bend, p, ph, far=False):
        e = elbow(sh, hand, bend); cv.taper(sh, e, 2.3, 1.9, self.INK if far else self.PLUM, self.VIOLET, self.BLACK); cv.taper(e, hand, 2, 1.9, self.INK, self.PLUM, self.BLACK); q = elbow(e, hand, 0)
        cv.poly([(q[0] - 2.6, q[1] - 1), (q[0] + 2.6, q[1] - 1), (hand[0] + 3.4, hand[1] - .5), (hand[0] - 3.4, hand[1] - .5)], self.PLUM); cv.line((hand[0] - 3.2, hand[1] - .6), (hand[0] + 3.2, hand[1] - .6), self.GOLD, 1.2); cv.ellipse(hand[0], hand[1] + .6, 2, 2, self.MASK, self.MASK_D, self.MASK_L)
        if self.corrupt: cv.vein([sh, e, (hand[0], hand[1] - 2)], ph, p['power'], self.RAMP)

    def leg(self, cv, hip, ft, side, knee=0, red=False):
        y = ft[1]; k = elbow(hip, (ft[0], y - 3), knee); a = (self.RED, self.RED_L, self.RED_D) if red else (self.INK, self.PLUM, self.BLACK); cv.taper(hip, k, 2.3, 1.9, *a); cv.taper(k, (ft[0], y - 3), 1.9, 1.5, *a); cv.poly([(k[0] - 1.6, k[1]), (k[0], k[1] - 2.4), (k[0] + 1.6, k[1]), (k[0], k[1] + 2.4)], self.GOLD)
        d = -1 if side or ft[0] < GX else 1; X = ft[0]; cv.poly([(X - d * 2.4, y), (X - d * 2, y - 3.6), (X + d * 2, y - 3.2), (X + d * 6, y - 2), (X + d * 8, y - 6), (X + d * 8, y - 1), (X + d * 4, y)], self.PLUM); cv.ellipse(X + d * 8, y - 6.4, 1.2, 1.2, self.GOLD, self.GOLD_D, self.GOLD_L)     # curled, belled shoes

    def tails(self, cv, view, x, y, p, ph):
        """Conductor's coat: long split tails lined with violet."""
        s = p['sway']; b = GY - 6
        if view == 'Left':
            cv.poly([(x, y), (x + 5, y), (x + 9 + s, y + 18), (x + 14 + s * 2.2, b), (x + 8 + s * 1.4, b - 7), (x + 6 + s * 1.4, b + 2), (x + 1, y + 20)], self.INK); cv.poly([(x + 3, y + 4), (x + 5, y + 5), (x + 11 + s * 1.7, b - 5), (x + 7 + s, b - 10)], self.VIOLET); cv.line((x + 5, y), (x + 9 + s, y + 18), self.PLUM); cv.line((x + 9 + s, y + 18), (x + 14 + s * 2.2, b), self.GOLD); return
        front = view == 'Down'
        for k in (-1, 1):
            cv.poly([(x, y), (x + k * 9, y), (x + k * 14 + s * .6, y + 20), (x + k * 17 + s, b), (x + k * 10 + s, b - 8), (x + k * 7 + s, b + 1), (x + k * 1, y + 22)], self.INK if front else self.PLUM); cv.poly([(x + k * 3, y + 6), (x + k * 6, y + 5), (x + k * 13 + s, b - 6), (x + k * 8 + s, b - 10)], self.VIOLET if front else self.INK)
            cv.line((x + k * 14 + s * .6, y + 20), (x + k * 17 + s, b), self.GOLD); cv.line((x + k * 17 + s, b), (x + k * 10 + s, b - 8), self.GOLD_D)
        if not front:
            for j in range(3): yy = y + 10 + j * 8; r = 3 - j * .4; cv.poly([(x, yy - 4), (x + r, yy), (x, yy + 4), (x - r, yy)], self.GOLD if j == 1 else self.VIOLET)
            if self.corrupt: cv.vein([(x - 5, y + 3), (x - 3, y + 12), (x - 7, y + 20), (x - 6 + s, b - 10)], ph, p['power'] + .3, self.RAMP); cv.vein([(x + 6, y + 4), (x + 8, y + 14), (x + 6, y + 22)], ph + .5, p['power'] + .3, self.RAMP)

    def torso(self, cv, view, x, y, p, ph):
        S = self; pw = p['power'] + .35
        if view == 'Left':
            cv.poly([(x - 5, y), (x + 4, y - .5), (x + 4.5, y + 9), (x + 3, y + 16), (x - 4, y + 16), (x - 6.4, y + 7)], S.PLUM); cv.poly([(x - 5, y + 1), (x - 2, y + 2), (x - 3, y + 14), (x - 4.4, y + 14), (x - 6, y + 7)], S.RED)
            for k in range(3): cv.burn(x - 4.6, y + 4 + k * 3.6, S.GOLD_L)
            if S.corrupt: cv.vein([(x, y + 1), (x + 2, y + 6), (x - 1, y + 10), (x + 1, y + 15)], ph, pw, S.RAMP)
            return
        cv.poly([(x - 9, y), (x + 9, y), (x + 8, y + 7), (x + 5, y + 16), (x - 5, y + 16), (x - 8, y + 7)], S.PLUM)
        if view == 'Up': return
        cv.poly([(x - 4, y), (x + 4, y), (x + 3.4, y + 13), (x, y + 17), (x - 3.4, y + 13)], S.RED); cv.poly([(x + .5, y), (x + 4, y), (x + 3.4, y + 13), (x + .5, y + 16)], S.RED_D)
        for s in (-1, 1): cv.poly([(x + s * 3, y - 1), (x + s * 8.6, y), (x + s * 6, y + 6), (x + s * 3.4, y + 11)], S.VIOLET if s < 0 else S.PLUM); cv.line((x + s * 8.6, y), (x + s * 6, y + 6), S.GOLD); cv.line((x + s * 6, y + 6), (x + s * 3.4, y + 11), S.GOLD)
        for k in range(3): yy = y + 5.2 + k * 4; cv.poly([(x, yy - 1.2), (x + 1.2, yy), (x, yy + 1.2), (x - 1.2, yy)], S.GOLD_L)
        for dx, dy, c in ((-6.6, 9, (240, 66, 56)), (6.6, 9, (92, 232, 250)), (-5.4, 12.6, (110, 224, 110)), (5.4, 12.6, (170, 220, 255))): cv.burn(x + dx, y + dy, c)       # the four Archons, worn as pins
        if S.corrupt:
            for q, d in (((-1, 2, 2, 6, -2, 10, 1, 15), 0), ((2, 6, 6, 4, 8, 1), .4), ((-2, 10, -6, 8, -8, 4), .7)): cv.vein([(x + q[k], y + q[k + 1]) for k in range(0, len(q), 2)], ph + d, pw, S.RAMP)

    def ruff(self, cv, x, y, w):
        for k in range(9): a = math.pi * (k / 8); o = x + math.cos(a) * w; yy = y + math.sin(a) * 3; cv.poly([(x + math.cos(a) * w * .4, y - 1), (o - 1.5, yy - .5), (o, yy + 2.6), (o + 1.5, yy - .5)], self.MASK if k % 2 else self.VIOLET)
        cv.line((x - w * .8, y - .6), (x + w * .8, y - .6), self.GOLD, 1.2)

    def hat(self, cv, x, y, p, ph, view, z=1.):
        sw = math.sin(ph * TAU) * .8 + p['sway'] * .25
        for s, c, off in (((-1, self.PLUM, 0), (1, self.RED, 0)) if view != 'Left' else ((1, self.RED, 3), (-1, self.PLUM, -2))):
            o = x + off * z; q = [(o + s * 1 * z, y - 1 * z), (o + s * 4 * z, y - 10 * z), (o + s * 10 * z + sw, y - 15 * z), (o + s * 16 * z + sw, y - 11 * z), (o + s * 17.4 * z + sw, y - 6 * z), (o + s * 13.6 * z + sw, y - 9.4 * z), (o + s * 10 * z + sw * .5, y - 8.6 * z), (o + s * 7.4 * z, y)]
            cv.poly(q, c); cv.line(q[1], q[2], tone(c, 1.7)); cv.line(q[2], q[3], tone(c, 1.5)); b = q[4]; cv.ellipse(b[0], b[1] + 1.2 * z, 2 * z, 2 * z, self.GOLD, self.GOLD_D, self.GOLD_L)
            for t in (.35, .7): cx, cy = q[0][0] + (q[2][0] - q[0][0]) * t + s * 1.6 * z, q[0][1] + (q[2][1] - q[0][1]) * t; cv.poly([(cx, cy - 1.8 * z), (cx + 1.2 * z, cy), (cx, cy + 1.8 * z), (cx - 1.2 * z, cy)], self.GOLD)
        cv.poly([(x - 7 * z, y + 1 * z), (x - 6 * z, y - 4 * z), (x, y - 8 * z), (x + 6 * z, y - 4 * z), (x + 7 * z, y + 1 * z)], self.INK); cv.poly([(x, y - 8 * z), (x + 2.4 * z, y - 3.4 * z), (x, y + 1 * z), (x - 2.4 * z, y - 3.4 * z)], self.VIOLET)
        cv.line((x - 7 * z, y + .6 * z), (x + 7 * z, y + .6 * z), self.GOLD, 1.6 * z); cv.line((x - 7 * z, y), (x + 1, y), self.GOLD_L)

    def head(self, cv, view, x, y, p, ph):
        S = self; hot = p['eyes'] > .6; eye = S.MAG if S.corrupt else S.GOLD_L; pw = p['power'] + .4
        if view == 'Up': cv.ellipse(x, y, 6.6, 7.4, S.INK, S.BLACK, S.PLUM); cv.line((x, y - 5), (x, y + 6), S.GOLD_D)
        elif view == 'Down':
            cv.poly([(x - 6.4, y - 4), (x + 6.4, y - 4), (x + 6, y + 3), (x + 2.6, y + 8), (x, y + 10), (x - 2.6, y + 8), (x - 6, y + 3)], S.MASK); cv.poly([(x + 1, y - 4), (x + 6.4, y - 4), (x + 6, y + 3), (x + 2.6, y + 8), (x + .6, y + 9.6)], S.MASK_D)
            for s in (-1, 1):
                cv.poly([(x + s * 1.2, y), (x + s * 3.6, y - 2.6), (x + s * 5.6, y - 1.6), (x + s * 3.4, y + 1.4)], S.BLACK)
                if hot: cv.burn(x + s * 3.2, y - .8, eye)
            cv.line((x - 3.4, y + 2), (x - 3.4, y + 5), S.VIOLET, 1.2); cv.poly([(x + 3.4, y + 2), (x + 4.4, y + 3.4), (x + 3.4, y + 5), (x + 2.4, y + 3.4)], S.RED); j = p['jaw'] * .7
            cv.poly([(x - 4.6, y + 3.6), (x - 2, y + 5.8), (x + 2, y + 5.8), (x + 4.6, y + 3.6), (x + 2.4, y + 7 + j), (x - 2.4, y + 7 + j)], S.BLACK)
            for k in (-2, -1, 0, 1, 2): cv.dot((x + k) * 2, y * 2 + 12, S.GOLD_L)
            if S.corrupt: cv.vein([(x + 5, y - 4), (x + 2, y - 2), (x + 3, y + 2), (x + .6, y + 4)], ph, pw, S.RAMP)
        else:
            cv.ellipse(x + 2, y, 5.4, 7, S.INK, S.BLACK, S.PLUM); cv.poly([(x - 4, y - 4), (x + 1, y - 4), (x + 1.4, y + 4), (x - 2, y + 8), (x - 5, y + 8), (x - 5.4, y + 4), (x - 8.6, y + 2.4), (x - 5.6, y - .6)], S.MASK); cv.poly([(x - .6, y - 4), (x + 1, y - 4), (x + 1.4, y + 4), (x - 2, y + 8)], S.MASK_D)
            cv.poly([(x - 5, y - .6), (x - 3, y - 2.4), (x - 1, y - .8), (x - 3, y + 1)], S.BLACK); cv.line((x - 2.8, y + 1.6), (x - 2.8, y + 4), S.VIOLET, 1.2); cv.poly([(x - 5.4, y + 5), (x - 1, y + 3.4), (x - 2.4, y + 6.4 + p['jaw'] * .5), (x - 4.8, y + 6.6 + p['jaw'] * .5)], S.BLACK)
            if hot: cv.burn(x - 3.6, y - .9, eye)
            if S.corrupt: cv.vein([(x + .6, y - 4), (x - 1.6, y - 1), (x, y + 2), (x - 2.4, y + 4)], ph, pw, S.RAMP)
        self.hat(cv, x, y - 4, p, ph, view)

    def draw(self, cv, view, p, ph):
        j = self.joints(view, p); x, sx, sh, hip, m, ow, side = GX, j['sx'], j['sh'], j['hip'], j['m'], j['ow'], j['side']; A = (p, ph); kn = p['kneel']
        def legs():
            if side: self.leg(cv, (x + 2, hip), (x + 2 + p['fr'][0] + kn * 5, GY - p['fr'][1]), True, 1.4 + p['fr'][1] * .5 + p['drop'] * .4, True); self.leg(cv, (x - 1, hip), (x - 1 + p['fl'][0] - kn * 3, GY - p['fl'][1]), True, 1.4 + p['fl'][1] * .5 - p['drop'] * .3)
            else:
                for s, f in ((-1, p['fl']), (1, p['fr'])): self.leg(cv, (x + s * 3, hip), (x + s * (4 + p['drop'] * .3) + f[0], GY - f[1]), False, -s * p['drop'] * .4, s * m > 0)
        wp = lambda: (self.baton(cv, j['hand'], p['ang'] * m, *A), self.arm(cv, (sx - m * ow, sh + 2.4), j['hand'], 2.6 * m, *A)); fr = lambda: self.arm(cv, (sx + m * (ow or 2), sh + 2.4), j['free'], -2.6 * m, *A, side)
        def puffs():
            for s in ((0,) if side else (-1, 1)):
                X = sx + s * 9.5 + (1 if side else 0); cv.ellipse(X, sh + 1.6, 4.6, 4, self.VIOLET if s <= 0 else self.PLUM, self.INK, self.LILAC); cv.line((X - 3.6, sh + 4.4), (X + 3.6, sh + 4.4), self.GOLD, 1.3)
                for k in (-2, 1): cv.line((X + k, sh - 1.6), (X + k * 1.2, sh + 4), self.INK)
        tor = lambda: self.torso(cv, view, sx, sh, *A); head = lambda: self.head(cv, view, j['hx'], j['hy'], *A); tails = lambda dy: self.tails(cv, view, sx, sh + dy, *A); ruff = lambda w: self.ruff(cv, sx, sh - 1, w)
        if view == 'Up': fr(); wp(); legs(); tor(); tails(0); puffs(); ruff(8); head()
        elif side: fr(); tails(6); legs(); tor(); ruff(7); head(); wp(); puffs()
        else: tails(5); legs(); tor(); fr(); puffs(); ruff(8.5); head(); wp()
        self.aura = (x, GY - 26, 23, 22, 4 + int(max(0, p['power']) * 12) + (6 if self.corrupt else 0), [self.MAG, self.MAG_L, self.VIOLET] if self.corrupt else self.MOTES)

    def bust(self, cv):
        S = self; x, y = 32, 33
        cv.poly([(4, 63), (9, 49), (22, 44), (42, 44), (55, 49), (60, 63)], S.PLUM); cv.poly([(25, 46), (39, 46), (38, 63), (26, 63)], S.RED); cv.poly([(33, 46), (39, 46), (38, 63), (33, 63)], S.RED_D)
        for s in (-1, 1):
            cv.poly([(x + s * 6, 45), (x + s * 18, 47), (x + s * 13, 57), (x + s * 7, 63), (x + s * 6, 63)], S.VIOLET if s < 0 else S.PLUM); cv.line((x + s * 18, 47), (x + s * 13, 57), S.GOLD, 1.4); cv.line((x + s * 13, 57), (x + s * 7, 63), S.GOLD, 1.4)
            X = x + s * 22; cv.ellipse(X, 56, 8.6, 8, S.VIOLET if s < 0 else S.PLUM, S.INK, S.LILAC); cv.line((X - 7, 61), (X + 7, 61), S.GOLD, 2)
            for k in (-1, 0, 1): cv.line((X + k * 3, 49), (X + k * 3.6, 60), S.INK, 1.2)
        for k in range(3): yy = 54 + k * 4.6; cv.poly([(x, yy - 2), (x + 1.8, yy), (x, yy + 2), (x - 1.8, yy)], S.GOLD_L)
        for k in range(11): a = math.pi * k / 10; o = x + math.cos(a) * 16; yy = 46 + math.sin(a) * 4; cv.poly([(x + math.cos(a) * 7, 44), (o - 2.6, yy - 1), (o, yy + 4.6), (o + 2.6, yy - 1)], S.MASK if k % 2 else S.VIOLET)
        cv.line((x - 12, 45), (x + 12, 45), S.GOLD, 1.8)
        cv.poly([(x - 12, y - 8), (x + 12, y - 8), (x + 11.5, y + 3), (x + 6, y + 11), (x, y + 15), (x - 6, y + 11), (x - 11.5, y + 3)], S.MASK); cv.poly([(x + 1, y - 8), (x + 12, y - 8), (x + 11.5, y + 3), (x + 6, y + 11), (x + 1, y + 14.4), (x + 2.4, y + 2)], S.MASK_D)
        for s in (-1, 1): cv.poly([(x + s * 2.4, y), (x + s * 6.4, y - 4.8), (x + s * 10.6, y - 3.4), (x + s * 8.6, y + .6), (x + s * 5, y + 1.8)], S.BLACK); cv.poly([(x + s * 4.4, y - .6), (x + s * 6.6, y - 2.8), (x + s * 8.2, y - 1.6), (x + s * 6.4, y + .2)], S.GOLD); cv.burn(x + s * 6.2, y - 1.4, (255, 252, 226)); cv.line((x + s * 2.6, y - 5), (x + s * 8, y - 7.4), S.BLACK, 1.2)
        cv.poly([(x - 6.4, y + 2), (x - 5, y + 6), (x - 6.4, y + 11), (x - 7.6, y + 6)], S.VIOLET); cv.poly([(x + 6.6, y + 2), (x + 8.4, y + 4.6), (x + 6.6, y + 7), (x + 4.8, y + 4.6)], S.RED); cv.poly([(x, y - 1), (x + 1.4, y + 4), (x - 1, y + 4)], S.MASK_D)
        cv.poly([(x - 9.4, y + 4.4), (x - 4.4, y + 7.6), (x + 4.4, y + 7.6), (x + 9.4, y + 4.4), (x + 5, y + 10.6), (x, y + 12), (x - 5, y + 10.6)], S.BLACK)
        for k in range(-3, 4): cv.poly([(x + k * 1.9 - .8, y + 7.8 - abs(k) * .25), (x + k * 1.9 + .8, y + 7.8 - abs(k) * .25), (x + k * 1.8, y + 10.2 - abs(k) * .3)], S.GOLD_L)
        self.hat(cv, x, y - 8.4, pose({}), .3, 'Down', 1.5); gem(cv, x, y - 15, 2.6, S.VIOLET, S.MAG, S.MAG_L, .4)


BOSSES = {'Queen': Queen, 'King': King, 'Ace': Ace, 'Joker': Joker}


def draw(name, view, mode, i, corrupt=False):
    if view == 'Right': return draw(name, 'Left', mode, i, corrupt).flipped()
    b = BOSSES[name](corrupt) if name == 'Joker' else BOSSES[name](); p = b.pose(mode, i, view == 'Left'); cv = FineRig(W, H); ph = i / COLS
    b.draw(cv, view, p, ph); cv.outline(LINE); cx, cy, rx, ry, n, cols = b.aura
    if not p['fade']: motes(cv, cx, cy, rx, ry, n, ph, cols, i if mode not in ('Idle', 'Move') else 0)
    dissolve(cv, p['fade'], cols); return cv


def portrait(name):
    cv = FineRig(64, 64); b = BOSSES[name](); b.bust(cv); cv.outline(LINE)
    for k in range(9):
        ex, ey = (k * 23 + 5) % 62, (k * 37 + 7) % 40
        if cv.empty(ex, ey): cv.burn(ex, ey, b.MOTES[k % 3])
    return cv


def sheet(name, view, corrupt=False):
    """One row per mode (MODES order), eight columns; every cell W*SCALE x H*SCALE."""
    a = Image.new('RGBA', (W * SCALE * COLS, H * SCALE * len(MODES[name])), (0, 0, 0, 0))
    for r, m in enumerate(MODES[name]):
        for i in range(COLS): a.alpha_composite(draw(name, view, m, i, corrupt).image(SCALE), (i * W * SCALE, r * H * SCALE))
    return a


if __name__ == '__main__':
    out = Path(sys.argv[1]); bg = (64, 60, 74, 255); names = sys.argv[2:] or list(BOSSES); c = W * 2
    for n in names:
        b = Image.new('RGBA', (c * 8, c * 2), bg); b.alpha_composite(portrait(n).image(6), (0, 30))
        for k, v in enumerate(('Down', 'Left', 'Up')): b.alpha_composite(draw(n, v, 'Idle', 1).image(4), (c * 2 * (k + 1) - 20, 0))
        b.convert('RGB').save(out / f'{n}_look.png')
        rows = MODES[n]; s = Image.new('RGBA', (c * 8, c * len(rows)), bg)
        for r, m in enumerate(rows):
            for k, (v, i) in enumerate((('Down', 0), ('Down', 2), ('Down', 4), ('Down', 6), ('Left', 2), ('Left', 4), ('Left', 6), ('Up', 4))): s.alpha_composite(draw(n, v, m, i, n == 'Joker' and r % 2 == 1).image(2), (k * c, r * c))
        s.convert('RGB').save(out / f'{n}_modes.png')
