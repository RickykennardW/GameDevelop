"""Original pixel-art for the Prologue: Warden, Astra (sprites + dialogue portraits) and the Cinder Construct.

    python tools/build-prologue-art.py

Drawn procedurally (PIL only) on small native grids, outlined, then scaled with nearest-neighbour so the pixels stay
crisp (resources are registered with smoothed=false by tools/build-prologue.py).

assets/prologue/characters/warden_sheet.png, astra_sheet.png
    4 rows (Down, Left, Right, Up) x 8 columns (Idle0, Idle1, Walk0..3, Talk0, Talk1); cell 32x40 native, x2 -> 64x80.
assets/prologue/portraits/<who>_<expression>.png
    64x64 native, x4 -> 256x256. Warden: happy, neutral, worried, surprised. Astra: happy, teasing, neutral, worried, surprised.
assets/prologue/cinder/<Mode>_<Dir>_<i>.png
    32x32 native, x4 -> 128x128 (the Enemy object's frame size). Idle 4 (core pulse), Move 4 (waddle), Hit 2 (flash),
    Death 6 (cracks, core shutdown, rock debris).
Style: cute chibi, Cosmic Purple / Celestial Gold / Ivory / Magma Orange / Obsidian. Not copied from any other game.
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets/prologue'

# ---------------------------------------------------------------- palette
C = dict(
    line=(26, 16, 38), skin=(255, 218, 186), skin_s=(232, 178, 150), blush=(255, 150, 160),
    w_hair=(44, 40, 74), w_hair_h=(84, 78, 132), w_coat=(244, 240, 228), w_coat_s=(196, 192, 206), w_blue=(36, 52, 112), w_blue_h=(64, 92, 170),
    gold=(240, 196, 92), gold_s=(178, 128, 48), glove=(40, 56, 120), boot=(34, 30, 52), eye=(46, 58, 120), eye_a=(120, 84, 170), white=(255, 255, 255),
    a_hair=(206, 186, 236), a_hair_s=(150, 124, 196), a_hair_h=(236, 226, 252), a_dress=(250, 244, 230), a_dress_s=(214, 204, 196), lav=(170, 130, 230), lav_s=(118, 84, 176),
    bag=(146, 92, 60), bag_s=(104, 62, 40), flower=(255, 210, 120), mouth=(150, 60, 70),
    obs=(34, 28, 44), obs_h=(70, 60, 88), obs_s=(18, 14, 24), core=(255, 168, 52), core_h=(255, 236, 150), core_d=(150, 70, 30), rune=(240, 196, 92), dead=(90, 80, 88),
)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h; self.px = [[None] * w for _ in range(h)]

    def set(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h and c is not None: self.px[y][x] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1): self.set(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c, shade=None, light=None):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                dx, dy = (x - cx) / max(rx, .1), (y - cy) / max(ry, .1)
                if dx * dx + dy * dy <= 1.0:
                    col = c
                    if shade and dx * .55 + dy * .75 > .45: col = shade
                    if light and dx * .6 + dy * .8 < -.55: col = light
                    self.set(x, y, col)

    def outline(self, color=C['line']):
        add = []
        for y in range(self.h):
            for x in range(self.w):
                if self.px[y][x] is None and any(0 <= x + dx < self.w and 0 <= y + dy < self.h and self.px[y + dy][x + dx] not in (None, color)
                                                 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    add.append((x, y))
        for x, y in add: self.px[y][x] = color

    def image(self, scale, alpha=255, tint=None):
        im = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0)); p = im.load()
        for y in range(self.h):
            for x in range(self.w):
                c = self.px[y][x]
                if c is None: continue
                if tint: c = tuple(int(a + (b - a) * tint[1]) for a, b in zip(c, tint[0]))
                p[x, y] = (*c, alpha)
        return im.resize((self.w * scale, self.h * scale), Image.NEAREST)

    def mirrored(self):
        m = Canvas(self.w, self.h); m.px = [list(reversed(r)) for r in self.px]; return m


# ---------------------------------------------------------------- chibi bodies (32 x 40 cell)
def legs(cv, who, frame, side):
    """Walk frame 0..3 alternate legs; -1 standing."""
    boot = C['boot']
    pants = C['w_blue'] if who == 'warden' else C['a_dress_s']
    off = [0, 1, 0, -1][frame] if frame >= 0 else 0
    if side:
        cv.rect(14 - off, 32, 16 - off, 36, pants); cv.rect(13 - off, 37, 17 - off, 38, boot)
        cv.rect(16 + off, 32, 18 + off, 36, pants); cv.rect(15 + off, 37, 19 + off, 38, boot)
    else:
        lift = [0, 1, 0, 0][frame] if frame >= 0 else 0; lift2 = [0, 0, 0, 1][frame] if frame >= 0 else 0
        cv.rect(12, 32, 14, 36 - lift, pants); cv.rect(11, 37 - lift, 14, 38 - lift, boot)
        cv.rect(17, 32, 19, 36 - lift2, pants); cv.rect(17, 37 - lift2, 20, 38 - lift2, boot)


def warden_body(cv, d, frame, bob):
    side = d in ('Left', 'Right')
    legs(cv, 'warden', frame, side)
    y = 21 + bob
    # white technician coat with dark-blue trim and gold star
    cv.rect(10, y, 21, y + 11, C['w_coat']); cv.rect(10, y + 8, 21, y + 11, C['w_coat_s'])
    cv.rect(9, y + 9, 22, y + 12, C['w_coat'])
    if not side:
        cv.rect(15, y, 16, y + 12, C['w_blue'] if d == 'Down' else C['w_coat_s'])
        if d == 'Down':
            for k in range(3): cv.set(14, y + 3 + 3 * k, C['gold'])
            cv.set(19, y + 3, C['gold']); cv.set(18, y + 3, C['gold_s']); cv.set(20, y + 3, C['gold_s']); cv.set(19, y + 2, C['gold_s']); cv.set(19, y + 4, C['gold_s'])
        cv.rect(10, y + 11, 21, y + 11, C['w_blue'])
        cv.rect(10, y - 1, 21, y, C['w_blue'])   # collar
    else:
        cv.rect(10, y - 1, 21, y, C['w_blue']); cv.rect(10, y + 11, 21, y + 11, C['w_blue'])
    # arms with technician gloves
    sw = [0, 1, 0, -1][frame] if frame >= 0 else 0
    if side:
        cv.rect(15 + sw, y + 1, 17 + sw, y + 7, C['w_coat_s']); cv.rect(15 + sw, y + 8, 17 + sw, y + 10, C['glove']); cv.set(16 + sw, y + 8, C['gold'])
    else:
        cv.rect(7, y + 1 + sw, 9, y + 7 + sw, C['w_coat_s']); cv.rect(7, y + 8 + sw, 9, y + 10 + sw, C['glove']); cv.rect(7, y + 8 + sw, 9, y + 8 + sw, C['gold'])
        cv.rect(22, y + 1 - sw, 24, y + 7 - sw, C['w_coat_s']); cv.rect(22, y + 8 - sw, 24, y + 10 - sw, C['glove']); cv.rect(22, y + 8 - sw, 24, y + 8 - sw, C['gold'])


def astra_body(cv, d, frame, bob):
    side = d in ('Left', 'Right')
    legs(cv, 'astra', frame, side)
    y = 21 + bob
    # ivory dress with gold hem, lavender sash, small bag
    cv.rect(11, y, 20, y + 6, C['a_dress'])
    for k in range(6):
        cv.rect(10 - k // 2, y + 6 + k, 21 + k // 2, y + 6 + k, C['a_dress'] if k < 4 else C['a_dress_s'])
    cv.rect(8, y + 11, 23, y + 11, C['gold'])
    cv.rect(11, y + 5, 20, y + 6, C['lav'])
    if d == 'Down':
        cv.set(15, y + 2, C['gold']); cv.set(16, y + 2, C['gold']); cv.set(15, y + 1, C['gold_s']); cv.set(16, y + 3, C['gold_s'])
        cv.rect(19, y + 6, 22, y + 9, C['bag']); cv.rect(19, y + 6, 22, y + 6, C['bag_s']); cv.set(20, y + 8, C['gold'])
        for k in range(6): cv.set(12 + k, y + k, C['bag_s'])
    elif d == 'Up':
        for k in range(6): cv.set(19 - k, y + k, C['bag_s'])
    else:
        cv.rect(16, y + 6, 19, y + 9, C['bag']); cv.set(17, y + 8, C['gold'])
    sw = [0, 1, 0, -1][frame] if frame >= 0 else 0
    if side:
        cv.rect(14 + sw, y + 1, 16 + sw, y + 7, C['a_dress_s']); cv.rect(14 + sw, y + 8, 16 + sw, y + 9, C['skin'])
    else:
        cv.rect(8, y + 1 + sw, 10, y + 7 + sw, C['a_dress_s']); cv.rect(8, y + 8 + sw, 10, y + 9 + sw, C['skin'])
        cv.rect(21, y + 1 - sw, 23, y + 7 - sw, C['a_dress_s']); cv.rect(21, y + 8 - sw, 23, y + 9 - sw, C['skin'])


def back_hair(cv, who, d, bob):
    """Astra's long hair, drawn before the body so it falls behind her shoulders (over the dress only from behind)."""
    if who != 'astra': return
    cy = 12 + bob
    if d == 'Up': cv.rect(9, cy, 22, cy + 11, C['a_hair_s']); cv.rect(10, cy + 12, 21, cy + 12, C['a_hair'])
    elif d == 'Down': cv.rect(7, cy, 24, cy + 11, C['a_hair_s'])
    else: cv.rect(16, cy, 21, cy + 11, C['a_hair_s'])


def head(cv, who, d, bob, talk, blink=False):
    cy = 12 + bob
    hair, hair_s, hair_h = (C['w_hair'], C['w_hair'], C['w_hair_h']) if who == 'warden' else (C['a_hair'], C['a_hair_s'], C['a_hair_h'])
    cv.ellipse(15.5, cy, 8.5, 8, C['skin'], C['skin_s'])
    if d == 'Up':
        cv.ellipse(15.5, cy - .5, 8.8, 8.3, hair, hair_s, hair_h)
    elif d == 'Down':
        cv.ellipse(15.5, cy - 4, 8.8, 5, hair, None, hair_h)
        if who == 'warden':
            for x in (8, 10, 13, 18, 21, 23): cv.set(x, cy - 1 + (x % 3 == 0), hair)
            cv.rect(7, cy - 3, 8, cy + 2, hair); cv.rect(23, cy - 3, 24, cy + 2, hair)
        else:
            cv.rect(7, cy - 3, 9, cy + 7, hair); cv.rect(22, cy - 3, 24, cy + 7, hair)
            for x in range(10, 22, 3): cv.set(x, cy - 1, hair)
        ey = cy + 2
        if blink:
            cv.rect(11, ey, 13, ey, C['line']); cv.rect(18, ey, 20, ey, C['line'])
        else:
            for ex in (11, 18):
                cv.rect(ex, ey - 1, ex + 2, ey + 1, C['eye'] if who == 'warden' else C['eye_a']); cv.set(ex, ey - 1, C['white'])
        cv.set(10, ey + 2, C['blush']); cv.set(21, ey + 2, C['blush'])
        if talk: cv.rect(15, cy + 5, 16, cy + 6, C['mouth'])
        else: cv.rect(15, cy + 5, 16, cy + 5, C['mouth'])
    else:
        face_left = d == 'Left'
        cv.ellipse(15.5 + (1.5 if face_left else -1.5), cy - 2.5, 8.5, 6.5, hair, None, hair_h)
        bx = 18 if face_left else 13
        cv.rect(bx, cy - 3, bx + 5, cy + (7 if who == 'astra' else 2), hair)
        ex = 10 if face_left else 20
        if blink: cv.rect(ex, cy + 2, ex + 1, cy + 2, C['line'])
        else: cv.rect(ex, cy + 1, ex + 1, cy + 3, C['eye'] if who == 'warden' else C['eye_a'])
        cv.set(ex + (1 if face_left else 0), cy + 4, C['blush'])
        mx = 9 if face_left else 22
        cv.rect(mx, cy + 5, mx + 1, cy + 5 + (1 if talk else 0), C['mouth'])
    # ornaments: Warden a gold star pin, Astra a star-flower clip
    if who == 'warden':
        sx = 21 if d != 'Left' else 10
        if d != 'Up': cv.set(sx, cy - 5, C['gold']); cv.set(sx - 1, cy - 5, C['gold_s']); cv.set(sx + 1, cy - 5, C['gold_s']); cv.set(sx, cy - 6, C['gold_s']); cv.set(sx, cy - 4, C['gold_s'])
    else:
        fx = 22 if d in ('Down', 'Right') else 9
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)): cv.set(fx + dx, cy - 5 + dy, C['flower'] if (dx, dy) != (0, 0) else C['lav'])


DIRS = ['Down', 'Left', 'Right', 'Up']


def character_frame(who, d, col):
    mirror = d == 'Right'
    dd = 'Left' if mirror else d
    frame = -1; bob = 0; talk = False; blink = False
    if col in (0, 1): bob = col; blink = False
    elif col in (2, 3, 4, 5): frame = col - 2; bob = 1 if frame in (1, 3) else 0
    else: talk = col == 7; blink = False
    cv = Canvas(32, 40)
    if dd != 'Up': back_hair(cv, who, dd, bob)
    (warden_body if who == 'warden' else astra_body)(cv, dd, frame, bob)
    if dd == 'Up': back_hair(cv, who, dd, bob)
    head(cv, who, dd, bob, talk, blink)
    cv.outline()
    return cv.mirrored() if mirror else cv


def build_sheets():
    (OUT / 'characters').mkdir(parents=True, exist_ok=True)
    for who in ('warden', 'astra'):
        sheet = Image.new('RGBA', (64 * 8, 80 * 4), (0, 0, 0, 0))
        for r, d in enumerate(DIRS):
            for col in range(8):
                sheet.alpha_composite(character_frame(who, d, col).image(2), (col * 64, r * 80))
        sheet.save(OUT / 'characters' / f'{who}_sheet.png')


# ---------------------------------------------------------------- portraits (64 x 64 native)
def portrait(who, expr, older=False):
    cv = Canvas(64, 64)
    hair, hair_s, hair_h = (C['w_hair'], C['w_hair'], C['w_hair_h']) if who == 'warden' else (C['a_hair'], C['a_hair_s'], C['a_hair_h'])
    # shoulders / outfit
    if who == 'warden':
        cv.ellipse(32, 66, 25, 16, C['w_coat'], C['w_coat_s'])
        cv.rect(29, 50, 34, 64, C['w_blue']); cv.rect(22, 50, 41, 52, C['w_blue'])
        for k in range(3): cv.set(27, 55 + 3 * k, C['gold'])
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)): cv.set(40 + dx, 57 + dy, C['gold'] if abs(dx) + abs(dy) < 2 else C['gold_s'])
    else:
        cv.rect(10, 34, 54, 58, hair_s)   # long hair behind
        cv.ellipse(32, 67, 24, 15, C['a_dress'], C['a_dress_s'])
        cv.rect(22, 53, 42, 54, C['gold']); cv.rect(14, 58, 50, 60, C['lav'])
        for k in range(12): cv.set(24 + k, 52 + k // 2, C['bag_s'])
    cv.rect(28, 44, 36, 52, C['skin_s'])   # neck
    cv.ellipse(32, 30, 17, 17, C['skin'], C['skin_s'])
    # hair
    if who == 'warden':
        cv.ellipse(32, 20, 18.5, 11, hair, None, hair_h)
        for x, h in ((15, 8), (19, 12), (24, 9), (29, 13), (35, 10), (40, 13), (45, 9), (48, 6)):
            cv.rect(x, 20, x + 3, 20 + h, hair)
        cv.rect(13, 20, 16, 38, hair); cv.rect(48, 20, 51, 38, hair)
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)): cv.set(45 + dx, 14 + dy, C['gold'] if (dx, dy) == (0, 0) else C['gold_s'])
    else:
        cv.ellipse(32, 20, 19, 12, hair, None, hair_h)
        for x, h in ((16, 10), (21, 13), (27, 9), (33, 12), (39, 10), (44, 13)):
            cv.rect(x, 20, x + 4, 20 + h, hair)
        cv.rect(12, 20, 16, 50, hair); cv.rect(48, 20, 52, 50, hair)
        for k in range(5): cv.set(14, 26 + k * 5, hair_h)
        for dx, dy in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            cv.set(47 + dx, 15 + dy, C['lav'] if (dx, dy) == (0, 0) else C['flower'])
    eye = C['eye'] if who == 'warden' else C['eye_a']
    ey, lx, rx = 32, 22, 37
    brow = C['w_hair'] if who == 'warden' else C['a_hair_s']

    def eye_open(x, big=False):
        h = 5 if big else 4
        cv.rect(x, ey - h // 2, x + 4, ey + h - h // 2, eye); cv.rect(x, ey - h // 2, x + 4, ey - h // 2, C['line'])
        cv.rect(x + 1, ey - h // 2 + 1, x + 2, ey - h // 2 + 2, C['white']); cv.set(x + 3, ey + 1, (200, 190, 255))

    def eye_arc(x):   # happy closed eye
        cv.set(x, ey + 1, C['line']); cv.rect(x + 1, ey, x + 3, ey, C['line']); cv.set(x + 4, ey + 1, C['line'])

    if expr == 'happy':
        eye_arc(lx); eye_arc(rx)
        cv.rect(29, 41, 35, 42, C['mouth']); cv.rect(30, 43, 34, 43, C['mouth']); cv.rect(30, 41, 34, 41, C['white'])
        cv.rect(lx - 2, 37, lx + 1, 38, C['blush']); cv.rect(rx + 4, 37, rx + 7, 38, C['blush'])
    elif expr == 'neutral':
        eye_open(lx); eye_open(rx); cv.rect(30, 42, 34, 42, C['mouth'])
        cv.rect(lx, ey - 5, lx + 4, ey - 5, brow); cv.rect(rx, ey - 5, rx + 4, ey - 5, brow)
    elif expr == 'worried':
        eye_open(lx); eye_open(rx)
        for k in range(5): cv.set(lx + k, ey - 4 - k // 2, brow); cv.set(rx + 4 - k, ey - 4 - k // 2, brow)
        cv.rect(30, 43, 34, 43, C['mouth']); cv.set(29, 44, C['mouth']); cv.set(35, 44, C['mouth'])
        cv.rect(50, 24, 51, 27, (170, 220, 255)); cv.set(50, 23, (170, 220, 255))
    elif expr == 'surprised':
        eye_open(lx, True); eye_open(rx, True)
        cv.rect(lx, ey - 7, lx + 4, ey - 7, brow); cv.rect(rx, ey - 7, rx + 4, ey - 7, brow)
        cv.ellipse(32, 43, 2, 2.5, C['mouth'])
    elif expr == 'teasing':
        eye_open(lx); eye_arc(rx)
        cv.rect(29, 42, 35, 42, C['mouth']); cv.set(35, 41, C['mouth']); cv.rect(33, 43, 34, 44, (240, 120, 140))
        cv.rect(lx - 2, 37, lx + 1, 38, C['blush']); cv.rect(rx + 4, 37, rx + 7, 38, C['blush'])
        cv.rect(lx, ey - 5, lx + 4, ey - 5, brow)
    # Chapter 2 to the epilogue (tools/build-saga-art.py); the prologue and Chapter 1 use only the five above.
    elif expr in ('sad', 'tears', 'tearsmile', 'tender', 'angry'):
        tear, wet = (170, 220, 255), (226, 244, 255)
        if expr == 'tearsmile': eye_arc(lx); eye_arc(rx)
        else: eye_open(lx); eye_open(rx)
        if expr in ('sad', 'tears'):      # lowered lids
            for x in (lx, rx): cv.rect(x, ey - 2, x + 4, ey - 1, C['skin_s']); cv.rect(x, ey, x + 4, ey, C['line'])
        if expr in ('sad', 'tears', 'tearsmile'):
            for k in range(5): cv.set(lx + k, ey - 5 - k // 2, brow); cv.set(rx + 4 - k, ey - 5 - k // 2, brow)
        if expr == 'angry':
            for k in range(6): cv.rect(lx - 1 + k, ey - 6 + k // 2, lx - 1 + k, ey - 5 + k // 2, brow); cv.rect(rx + 5 - k, ey - 6 + k // 2, rx + 5 - k, ey - 5 + k // 2, brow)
            cv.rect(29, 42, 35, 43, C['mouth']); cv.rect(30, 42, 34, 42, C['white'])
        if expr == 'tender':
            cv.rect(lx, ey - 5, lx + 4, ey - 5, brow); cv.rect(rx, ey - 5, rx + 4, ey - 5, brow); cv.rect(lx - 2, 37, lx + 1, 38, C['blush']); cv.rect(rx + 4, 37, rx + 7, 38, C['blush'])
        if expr == 'tearsmile': cv.rect(lx - 2, 37, lx - 1, 38, C['blush']); cv.rect(rx + 6, 37, rx + 7, 38, C['blush'])
        if expr != 'angry': cv.rect(30, 43, 34, 43, C['mouth']); my = 44 if expr in ('sad', 'tears') else 42; cv.set(29, my, C['mouth']); cv.set(35, my, C['mouth'])
        if expr in ('tears', 'tearsmile'):
            for x, n in ((lx + 1, 9), (rx + 3, 7)): cv.rect(x, ey + 2, x, ey + 2 + n, tear); cv.rect(x, ey + n, x + 1, ey + n + 2, wet)
    if older:      # the epilogue: a few years on, stubble along the jaw and the first grey
        for x in range(19, 46):
            for y in range(40, 48):
                if cv.px[y][x] in (C['skin'], C['skin_s']) and (x + y) % 2: cv.px[y][x] = tuple(int(a * .74 + b * .26) for a, b in zip(cv.px[y][x], hair))
        for x, y in ((20, 15), (21, 14), (22, 13), (42, 13), (43, 14), (44, 16), (14, 26), (14, 28), (50, 27), (50, 29)): cv.set(x, y, (150, 150, 172))
    cv.outline()
    return cv.image(4)


EXPRESSIONS = {'warden': ['happy', 'neutral', 'worried', 'surprised'], 'astra': ['happy', 'teasing', 'neutral', 'worried', 'surprised']}


def build_portraits():
    (OUT / 'portraits').mkdir(parents=True, exist_ok=True)
    for who, exprs in EXPRESSIONS.items():
        for e in exprs: portrait(who, e).save(OUT / 'portraits' / f'{who}_{e}.png')


# ---------------------------------------------------------------- Cinder Construct (32 x 32 native)
def cinder(d, mode, i):
    cv = Canvas(32, 32)
    dd = 'Left' if d == 'Right' else d
    side = dd == 'Left'
    pulse = [0, 1, 2, 1][i % 4] if mode in ('Idle', 'Move') else 2
    bob = (i % 2) if mode == 'Move' else (1 if mode == 'Idle' and i in (1, 2) else 0)
    step = [0, 1, 0, -1][i % 4] if mode == 'Move' else 0
    squash = 1 if mode == 'Hit' and i == 0 else 0
    crack = 0 if mode != 'Death' else min(3, i)
    off = 0 if mode != 'Death' else max(0, i - 2)
    y0 = 9 + bob + squash
    core = [C['core_d'], C['core'], C['core_h']][pulse] if crack < 3 else C['dead']
    # legs
    for lx, ls in ((11, step), (18, -step)):
        if side: lx = 13 + (ls > 0) * 2 - (ls < 0) * 2
        cv.rect(lx - off, 25 + max(0, ls), lx + 2 - off, 28, C['obs_s']); cv.rect(lx - 1 - off, 28, lx + 3 - off, 29, C['obs'])
    # body (chunky rounded block), arms
    if mode == 'Death' and i >= 4:
        # broken apart: debris chunks drifting outward, core cold
        for k, (dx, dy, s) in enumerate(((-6, 2, 3), (6, 1, 3), (-3, -4, 2), (4, -5, 2), (0, 5, 3), (-8, 6, 2), (8, 6, 2))):
            sp = (i - 3) * 1.6
            x, y = 16 + dx * (1 + sp * .25), 19 + dy * (1 + sp * .2) + (i - 3) * 1.2
            cv.rect(x - s / 2, y - s / 2, x + s / 2, y + s / 2, C['obs'] if k % 2 else C['obs_h'])
        cv.ellipse(16, 22 + (i - 4), 2, 2, C['dead'])
        cv.outline()
        return cv
    cv.ellipse(16, y0 + 8, 9 - squash * -1, 8 - squash, C['obs'], C['obs_s'], C['obs_h'])
    cv.ellipse(16, y0 + 1, 6, 4.5, C['obs'], C['obs_s'], C['obs_h'])   # head
    if not side:
        cv.ellipse(6, y0 + 9 + step, 3, 4, C['obs'], C['obs_s'], C['obs_h']); cv.ellipse(26, y0 + 9 - step, 3, 4, C['obs'], C['obs_s'], C['obs_h'])
        cv.set(6, y0 + 8 + step, C['rune']); cv.set(26, y0 + 8 - step, C['rune'])
    else:
        cv.ellipse(17 + step, y0 + 9, 3, 4, C['obs_h'], C['obs'])
        cv.set(17 + step, y0 + 8, C['rune'])
    if dd == 'Down':
        cv.ellipse(16, y0 + 9, 3.2, 3.2, core); cv.set(15, y0 + 8, C['core_h'] if crack < 3 else C['dead'])
        if pulse == 2 and crack < 3: cv.set(16, y0 + 9, C['white'])
        for x, y in ((11, y0 + 6), (21, y0 + 6), (11, y0 + 12), (21, y0 + 12)): cv.set(x, y, C['rune'])
        cv.set(13, y0 + 1, core); cv.set(18, y0 + 1, core)   # eyes
    elif dd == 'Up':
        for x, y in ((16, y0 + 5), (16, y0 + 7), (15, y0 + 9), (17, y0 + 11), (16, y0 + 13)): cv.set(x, y, core)
        cv.set(12, y0 + 9, C['rune']); cv.set(20, y0 + 9, C['rune'])
    else:
        cv.ellipse(11, y0 + 9, 1.6, 2.6, core); cv.set(12, y0 + 1, core)
        cv.set(20, y0 + 6, C['rune']); cv.set(20, y0 + 12, C['rune'])
    if crack:   # amber fracture lines spreading across the shell
        for k in range(crack * 4):
            cv.set(16 + (k % 4) - 2 + (k // 4) * 3 - 3, y0 + 3 + k, C['core'] if crack < 3 else C['core_d'])
    cv.outline()
    if mode == 'Hit' and i == 0:   # white hit flash
        for y in range(32):
            for x in range(32):
                if cv.px[y][x] is not None and cv.px[y][x] != C['line']: cv.px[y][x] = tuple(min(255, int(c * .35 + 255 * .65)) for c in cv.px[y][x])
    return cv.mirrored() if d == 'Right' else cv


CINDER_FRAMES = {'Idle': 4, 'Move': 4, 'Hit': 2, 'Death': 6}


def build_cinder():
    (OUT / 'cinder').mkdir(parents=True, exist_ok=True)
    for mode, n in CINDER_FRAMES.items():
        for d in DIRS:
            for i in range(n):
                fade = 255 if mode != 'Death' or i < 4 else int(255 * (1 - (i - 3) / 3.5))
                cinder(d, mode, i).image(4, alpha=fade).save(OUT / 'cinder' / f'{mode}_{d}_{i}.png')


def build_sketch():
    """Astra's dream-house sketch for the closing story: ink on parchment, a big star window and a Nebula Bloom garden."""
    cv = Canvas(96, 64)
    paper, ink, fold = (246, 232, 204), (92, 70, 112), (226, 208, 176)
    cv.rect(0, 0, 95, 63, paper); cv.rect(47, 0, 47, 63, fold)
    for x in range(96): cv.set(x, 0, fold); cv.set(x, 63, fold)
    # house outline with a big round window facing the stars
    for x in range(28, 68): cv.set(x, 50, ink)
    for y in range(30, 51): cv.set(28, y, ink); cv.set(67, y, ink)
    for k in range(21): cv.set(26 + k, 30 - k * 14 // 21, ink); cv.set(69 - k, 30 - k * 14 // 21, ink)
    for a in range(48):
        t = a / 48 * math.tau; cv.set(48 + 8 * math.cos(t), 38 + 7 * math.sin(t), ink)
    cv.rect(46, 31, 50, 45, None); cv.set(48, 38, C['gold'])
    cv.rect(33, 41, 38, 50, None)
    for y in range(41, 51): cv.set(33, y, ink); cv.set(38, y, ink)
    for x in range(33, 39): cv.set(x, 41, ink)
    # stars and a crescent
    for x, y in ((10, 8), (20, 14), (80, 9), (88, 18), (72, 4), (14, 22)):
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)): cv.set(x + dx, y + dy, C['gold'] if (dx, dy) == (0, 0) else (214, 176, 96))
    cv.ellipse(84, 30, 4, 4, (214, 176, 96)); cv.ellipse(86, 29, 3.5, 3.5, paper)
    # Nebula Bloom garden
    for x in range(8, 92, 7):
        if 26 <= x <= 68: continue
        cv.set(x, 56, (80, 130, 100)); cv.set(x, 55, (80, 130, 100))
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, -1)): cv.set(x + dx, 53 + dy, C['lav'] if (dx, dy) != (0, 0) else C['flower'])
    for x in range(4, 92): cv.set(x, 58, ink if x % 3 else None)
    cv.outline((120, 96, 70))
    (OUT / 'story').mkdir(parents=True, exist_ok=True)
    cv.image(4).save(OUT / 'story' / 'dream_sketch.png')


if __name__ == '__main__':
    build_sheets(); build_portraits(); build_cinder(); build_sketch()
    print('prologue art written to', OUT.relative_to(ROOT))
