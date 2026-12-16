"""Story pixel art for THE LAST STARLIGHT, Chapter 2 to the epilogue. Drawn here with PIL on the existing characters' own grid
(tools/build-prologue-art.py: Warden and Astra; tools/boss_pixel_art.py: the bosses), so nobody changes design.

    python tools/build-saga-art.py            art and the Story.Art table
    python tools/build-saga-art.py --only=duo,warden,astra,older,portraits,props,trees,Queen,King,Ace,Joker

assets/story/warden_story.png, astra_story.png, warden_older_story.png    rows = POSES, 4 frames, cell 96 x 80, facing Right (mirrored in game)
assets/story/duo_story.png            rows = DUO, 4 frames, cell 128 x 80, Warden on the left
assets/story/warden_older_sheet.png   the walking sheet of the epilogue (same layout as warden_sheet.png)
assets/story/saga_props.png           8 columns of 128 x 128, names in PROPS
assets/story/bloom_trees.png          3 Nebula Bloom trees, cell 224 x 256
assets/story/<boss>_story_<view>.png  cutscene poses of Queen, King, Ace, Joker (rows = BOSS_MODES, 8 frames)
assets/prologue/portraits             new expressions (sad, tears, tearsmile, tender, angry) and the older Warden
"""
import importlib.util, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
s_ = importlib.util.spec_from_file_location('prologue_art', ROOT / 'tools/build-prologue-art.py'); G = importlib.util.module_from_spec(s_); s_.loader.exec_module(G)
import boss_pixel_art as B
C, Canvas = G.C, G.Canvas
OUT = ROOT / 'assets/story'
TEAR = (170, 220, 255)


class View(Canvas):
    """The 32 x 40 body canvas placed inside a larger cell."""
    def __init__(self, base, dx=0, dy=0): self.base, self.dx, self.dy, self.w, self.h, self.px = base, dx, dy, 32, 40, base.px
    def set(self, x, y, c):
        x, y = int(round(x)) + self.dx, int(round(y)) + self.dy
        if 0 <= x < self.base.w and 0 <= y < self.base.h and c is not None: self.base.px[y][x] = c


def line(cv, a, b, r, c):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2) + 1
    for k in range(n + 1):
        x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n; cv.rect(round(x - r), round(y - r), round(x + r), round(y + r), c)


def arm(cv, who, a, b, bend=0):
    """Sleeve from shoulder to hand with a soft elbow, then the glove (Warden) or the bare hand (Astra)."""
    m = ((a[0] + b[0]) / 2 + bend * .5, (a[1] + b[1]) / 2 + bend); sleeve = C['w_coat_s'] if who == 'warden' else C['a_dress_s']
    line(cv, a, m, 1, sleeve); line(cv, m, b, 1, sleeve); hand = C['glove'] if who == 'warden' else C['skin']; cv.rect(round(b[0]) - 1, round(b[1]) - 1, round(b[0]) + 1, round(b[1]) + 1, hand)
    if who == 'warden': cv.set(round(b[0]), round(b[1]) - 1, C['gold'])


def torso(cv, who, d, y):
    side = d in ('Left', 'Right')
    if who == 'warden':
        cv.rect(10, y, 21, y + 11, C['w_coat']); cv.rect(10, y + 8, 21, y + 11, C['w_coat_s']); cv.rect(9, y + 9, 22, y + 12, C['w_coat'])
        if not side:
            cv.rect(15, y, 16, y + 12, C['w_blue'] if d == 'Down' else C['w_coat_s'])
            if d == 'Down':
                for k in range(3): cv.set(14, y + 3 + 3 * k, C['gold'])
                for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)): cv.set(19 + dx, y + 3 + dy, C['gold'] if not dx and not dy else C['gold_s'])
        cv.rect(10, y + 11, 21, y + 11, C['w_blue']); cv.rect(10, y - 1, 21, y, C['w_blue'])
    else:
        cv.rect(11, y, 20, y + 6, C['a_dress'])
        for k in range(6): cv.rect(10 - k // 2, y + 6 + k, 21 + k // 2, y + 6 + k, C['a_dress'] if k < 4 else C['a_dress_s'])
        cv.rect(8, y + 11, 23, y + 11, C['gold']); cv.rect(11, y + 5, 20, y + 6, C['lav'])
        if d == 'Down': cv.set(15, y + 2, C['gold']); cv.set(16, y + 2, C['gold']); cv.rect(19, y + 6, 22, y + 9, C['bag']); cv.rect(19, y + 6, 22, y + 6, C['bag_s']); cv.set(20, y + 8, C['gold'])


def age(cv, d, cy):
    """The epilogue's Warden: stubble and the first grey."""
    grey, stub = (150, 150, 172), (176, 140, 128)
    if d == 'Down':
        for x in range(11, 21): cv.set(x, cy + 7, stub)
        for x in (10, 12, 19, 21): cv.set(x, cy + 6, stub)
        for x, y in ((9, -6), (10, -7), (22, -5), (21, -6)): cv.set(x, cy + y, grey)
    elif d in ('Left', 'Right'):
        m, o = (1, 0) if d == 'Left' else (-1, 31)
        for x, y in ((9, 7), (11, 7), (13, 7), (12, 6), (10, 6)): cv.set(o + m * x, cy + y, stub)
        for x, y in ((14, -7), (15, -8), (20, -3)): cv.set(o + m * x, cy + y, grey)
    else:
        for x, y in ((9, -4), (10, -6), (21, -5), (22, -3)): cv.set(x, cy + y, grey)


def legs(cv, who, d, kneel=False):
    if not kneel: return G.legs(cv, who, -1, d in ('Left', 'Right'))
    pants, boot = (C['w_blue'] if who == 'warden' else C['a_dress_s']), C['boot']       # one knee on the ground, the other foot planted (facing Left)
    cv.rect(10, 32, 12, 36, pants); cv.rect(8, 37, 12, 38, boot); cv.rect(10, 31, 15, 33, pants); cv.rect(15, 35, 21, 37, pants); cv.rect(21, 36, 24, 38, boot)


# ---------------------------------------------------------------- single poses (drawn facing Left, stored facing Right)
POSES = ['Reach', 'ReachUp', 'Kneel', 'KneelReach', 'Lie', 'Fall', 'Guard', 'Hold', 'HoldUp', 'Shiver', 'Cast', 'CastUp', 'Cry', 'HandHold', 'Laugh', 'Stow', 'Sad', 'Hurt']
lerp = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def single(who, pose, i, older=False):
    cell = Canvas(48, 40); cv = View(cell, 8); q = [0, .55, 1, 1][i]; w = [0, 1, 0, 1][i]
    if pose == 'Lie' and i < 2:      # on the ground: the standing figure turned on its side
        st = Canvas(32, 40); G.back_hair(st, who, 'Down', 0); legs(st, who, 'Down'); torso(st, who, 'Down', 21)
        for a, b in (((9, 23), (7, 30)), ((22, 23), (25, 29))): arm(st, who, a, b)
        G.head(st, who, 'Down', 0, False, True)
        if older: age(st, 'Down', 12)
        for y in range(40):
            for x in range(32):
                if st.px[y][x] is not None: cell.set(4 + y, 39 - (31 - x) + 6 - i * (y < 20), st.px[y][x])
        cell.outline(); return cell.mirrored()
    if pose == 'Lie':                # pushing up on both arms
        y, hb = 28, 8 - (i - 2) * 2; G.back_hair(cv, who, 'Left', hb); legs(cv, who, 'Left', True); torso(cv, who, 'Left', y); arm(cv, who, (12, y + 2), (6, 37)); arm(cv, who, (17, y + 2), (12, 37)); G.head(cv, who, 'Left', hb, False, i == 2)
        if older: age(cv, 'Left', 12 + hb)
        cell.outline(); return cell.mirrored()
    view = {'ReachUp': 'Up', 'CastUp': 'Up', 'Fall': 'Down', 'HoldUp': 'Down', 'Shiver': 'Down', 'Cast': 'Down', 'Cry': 'Down', 'Laugh': 'Down'}.get(pose, 'Left')
    drop = {'Kneel': [2, 6, 8, 8][i], 'KneelReach': 8}.get(pose, 0); kneel = drop > 4; bob = drop + (w if pose in ('Shiver', 'Laugh', 'Cry') else 0)
    if pose == 'Shiver': cv.dx += [0, 1, 0, -1][i]
    if pose == 'Hurt': cv.dx += [2, 2, 1, 0][i]
    y = 21 + bob - (1 if pose in ('Shiver', 'Laugh') and w else 0); hb = bob + {'Cry': 2, 'Sad': 2, 'Hurt': 2, 'KneelReach': 1, 'HoldUp': -1}.get(pose, 0)
    if view != 'Up': G.back_hair(cv, who, view, hb)
    legs(cv, who, view, kneel)
    if pose == 'Guard': arm(cv, who, (19, y + 2), (27, y + 3 - w), -1)
    if pose == 'HandHold': arm(cv, who, (17, y + 2), (18, y + 9))
    torso(cv, who, view, y)
    if view == 'Up': G.back_hair(cv, who, view, hb)
    front = {   # arms drawn over the body: shoulder, hand
        'Reach': [((14, y + 2), lerp((13, y + 9), (3, y + 2), q)), ((17, y + 2), (18, y + 8))], 'Kneel': [((14, y + 2), lerp((14, y + 8), (9, y + 8), q))], 'KneelReach': [((14, y + 2), (4, 35 + w))],
        'Guard': [((13, y + 2), (3, y + 4 - w))], 'Hold': [((17, y + 2), (9, y + 6 - w)), ((13, y + 2), (7, y + 6 - w))], 'HandHold': [((14, y + 2), lerp((13, y + 9), (4, y + 7), q))],
        'Stow': [((14, y + 2), lerp((5, y + 5), (12, y + 4), q))], 'Sad': [((14, y + 2), (13, y + 9)), ((17, y + 2), (18, y + 9))], 'Hurt': [((14, y + 2), (11, y + 5)), ((17, y + 2), (13, y + 6))],
        'HoldUp': [((10, y + 2), (13, y + 2 - 3 * q)), ((21, y + 2), (18, y + 2 - 3 * q))], 'Shiver': [((10, y + 2), (18, y + 5)), ((21, y + 2), (13, y + 6))],
        'Cast': [((10, y + 2), lerp((7, y + 8), (4, y - 8 - w), q)), ((21, y + 2), lerp((24, y + 8), (27, y - 8 - w), q))], 'CastUp': [((10, y + 2), lerp((7, y + 8), (2, y - 3 - w), q)), ((21, y + 2), lerp((24, y + 8), (29, y - 3 - w), q))],
        'ReachUp': [((21, y + 2), lerp((23, y + 8), (22, y - 9), q)), ((10, y + 2), (8, y + 9))], 'Fall': [((10, y + 2), (4 - w, y - 5 + 7 * w)), ((21, y + 2), (27 + w, y + 2 - 7 * w))],
        'Cry': [((10, y + 2), (13, y - 1)), ((21, y + 2), (23, y + 9))], 'Laugh': [((10, y + 2), (8, y + 9)), ((21, y + 2), (17, y + 6))]}[pose]
    late = pose in ('Cry', 'ReachUp', 'Cast', 'CastUp')
    if not late:
        for a, b in front: arm(cv, who, a, b)
    G.head(cv, who, view, hb, pose == 'Fall', pose in ('Shiver', 'Sad', 'Hurt', 'Cry') or pose == 'KneelReach' and i == 3); cy = 12 + hb
    if pose == 'Laugh':
        for ex in (11, 18): cv.rect(ex, cy + 1, ex + 2, cy + 3, C['skin']); cv.set(ex, cy + 2, C['line']); cv.set(ex + 1, cy + 1, C['line']); cv.set(ex + 2, cy + 2, C['line'])
        cv.rect(14, cy + 5, 17, cy + 6, C['mouth'])
    if pose == 'Cry': cv.rect(19, cy + 3, 19, cy + 4 + i, TEAR)
    if late:
        for a, b in front: arm(cv, who, a, b)
    if older: age(cv, view, cy)
    cell.outline(); return cell.mirrored()


# ---------------------------------------------------------------- the two together (64 x 40 native, Warden left, Astra right)
DUO = ['BothHands', 'Hug', 'HugTight', 'Beside', 'BesideBack']


def duo(pose, i):
    cell = Canvas(64, 40); w = [0, 0, 1, 1][i]
    gap = {'BothHands': 13, 'Hug': 8, 'HugTight': 6, 'Beside': 9, 'BesideBack': 9}[pose]; W, S = View(cell, 16 - gap), View(cell, 16 + gap)
    if pose in ('Beside', 'BesideBack'):
        d = 'Down' if pose == 'Beside' else 'Up'
        for cv, who in ((W, 'warden'), (S, 'astra')):
            b = w if who == 'astra' else 0
            if d == 'Down': G.back_hair(cv, who, d, b)
            legs(cv, who, d); torso(cv, who, d, 21 + b)
            if d == 'Up': G.back_hair(cv, who, d, b)
            outer, inner = ((10, 8), (22, 25)) if who == 'warden' else ((22, 24), (9, 6))
            arm(cv, who, (outer[0], 23 + b), (outer[1], 31 + b)); arm(cv, who, (inner[0], 23 + b), (inner[1], 31)); G.head(cv, who, d, b, False, d == 'Down' and i == 3)
        cell.outline(); return cell
    close = pose != 'BothHands'; lower = 1 if pose == 'HugTight' else 0
    G.back_hair(S, 'astra', 'Left', w + lower); legs(S, 'astra', 'Left'); legs(W, 'warden', 'Right'); torso(S, 'astra', 'Left', 21 + w)
    if close: arm(S, 'astra', (13, 24 + w), (3, 25 + w))             # her arms go round him first, behind his back
    torso(W, 'warden', 'Right', 21)
    if not close:
        for dy in (0, 3): arm(W, 'warden', (17, 23), (25, 27 + dy)); arm(S, 'astra', (14, 23 + w), (6, 27 + dy))
    G.head(S, 'astra', 'Left', w + lower, False, close or i == 3)
    if pose == 'HugTight': S.rect(10, 16 + w + lower, 10, 18 + w + lower, TEAR)
    G.head(W, 'warden', 'Right', 1 if close else 0, False, pose == 'HugTight')
    if close: arm(W, 'warden', (15, 24), (27 + lower, 25)); arm(W, 'warden', (14, 28), (26 + lower, 31))
    cell.outline(); return cell


OLD = dict(w_coat=(112, 116, 146), w_coat_s=(80, 82, 112), w_blue=(40, 36, 66), w_blue_h=(70, 64, 104), glove=(52, 46, 70), w_hair=(50, 46, 74), w_hair_h=(98, 94, 136))
def aged(work):
    keep = dict(C); C.update(OLD)
    try: return work()
    finally: C.clear(); C.update(keep)


def older_walk():
    im = Image.new('RGBA', (512, 320), (0, 0, 0, 0))
    for r, d in enumerate(G.DIRS):
        for col in range(8):
            f = G.character_frame('warden', d, col); age(f, d, 12 + (col if col < 2 else int(col in (3, 5)))); im.alpha_composite(f.image(2), (col * 64, r * 80))
    return im


# ---------------------------------------------------------------- props (64 x 64 native, standing on y = 58)
PROPS = ['TerminalOff', 'TerminalOn', 'SeedBoxClosed', 'SeedBoxOpen', 'Seed', 'Book', 'Tablet', 'Bouquet', 'BouquetLaid', 'Grave', 'EmblemCrown', 'EmblemFamily', 'EmblemGuardian', 'StarMap', 'SkiffTide', 'SkiffGrove', 'SkiffFrost', 'Remains',
         'Door0', 'Door1', 'Door2', 'Door3', 'Door4', 'Withered', 'Sapling', 'Desk']


def prop(name):
    cv = Canvas(64, 64); st, st_d, st_l, gold, gold_d, glow, deep, lav = (96, 92, 122), (60, 56, 84), (138, 134, 168), C['gold'], C['gold_s'], (150, 232, 255), (90, 170, 230), C['lav']
    ring = lambda cx, cy, rx, ry, c, n=64: [cv.set(cx + rx * math.cos(a / n * math.tau), cy + ry * math.sin(a / n * math.tau), c) for a in range(n)]
    def seed(x, y): cv.ellipse(x, y, 3, 3.6, lav, C['lav_s'], (236, 214, 255)); cv.set(x, y - 4, (150, 220, 150)); cv.set(x + 1, y - 5, (150, 220, 150)); cv.set(x - 1, y - 1, (255, 250, 255)); cv.set(x, y + 1, gold)
    def seedbox(x, y, open_):
        cv.rect(x - 7, y - 6, x + 7, y, (92, 70, 120)); cv.rect(x - 7, y - 6, x + 7, y - 5, gold); cv.rect(x - 7, y, x + 7, y, gold_d); cv.rect(x - 1, y - 5, x + 1, y - 3, gold)
        if open_: cv.rect(x - 7, y - 13, x + 7, y - 8, (70, 52, 96)); cv.rect(x - 7, y - 13, x + 7, y - 13, gold); cv.rect(x - 6, y - 7, x + 6, y - 6, (40, 28, 60)); seed(x, y - 8)
        else: cv.rect(x - 7, y - 9, x + 7, y - 7, (112, 88, 146)); cv.rect(x - 7, y - 9, x + 7, y - 9, gold)
    def flower(x, y, c=lav): [cv.set(x + dx, y + dy, c) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1))]; cv.set(x, y, C['flower'])
    def star(x, y, r, c=gold, d=gold_d):
        for k in range(-r, r + 1):
            for j in range(-r, r + 1):
                if abs(k) * abs(j) <= max(1, r // 3) and abs(k) + abs(j) <= r: cv.set(x + k, y + j, c if abs(k) + abs(j) < r else d)
    if name.startswith('Terminal'):
        on = name.endswith('On'); cv.rect(20, 54, 44, 58, st_d); cv.rect(24, 36, 40, 54, st); cv.rect(24, 36, 26, 54, st_l); cv.rect(38, 36, 40, 54, st_d); cv.rect(18, 24, 46, 37, st); cv.rect(18, 24, 46, 25, gold); cv.rect(20, 27, 44, 35, (30, 60, 86) if on else (24, 22, 38)); cv.rect(30, 42, 34, 50, gold_d)
        if on:
            for k in range(4): cv.rect(22, 28 + 2 * k, 24 + (k * 37 + 9) % 18, 28 + 2 * k, glow)
            star(32, 18, 4, glow, deep); cv.rect(31, 43, 33, 49, glow)
    elif name == 'SeedBoxClosed': seedbox(32, 46, False)
    elif name == 'SeedBoxOpen': seedbox(32, 46, True)
    elif name == 'Seed': seed(32, 34)
    elif name == 'Book':
        cv.rect(22, 30, 42, 44, (110, 62, 52)); cv.rect(24, 31, 31, 42, (246, 232, 204)); cv.rect(33, 31, 40, 42, (246, 232, 204)); star(36, 36, 3)
        for k in range(4): cv.rect(25, 33 + 2 * k, 29 + k % 2, 33 + 2 * k, (120, 100, 130))
    elif name == 'Tablet':
        cv.rect(25, 28, 39, 46, st_d); cv.rect(27, 30, 37, 43, (34, 70, 96)); cv.set(32, 45, gold)
        for k in range(4): cv.rect(28, 32 + 3 * k, 31 + (k * 5) % 6, 32 + 3 * k, glow)
    elif name in ('Bouquet', 'BouquetLaid'):
        laid = name.endswith('Laid'); paper = (246, 232, 204)
        for k in range(7):
            a = (k - 3) * .22; x, y = (32 + math.sin(a) * 14, 46 - math.cos(a) * 15) if not laid else (20 + k * 2.6, 50 + (k % 3) * 2 - 2)
            line(cv, (32, 48) if not laid else (40, 55), (x, y + 2), 0, (86, 150, 108)); flower(round(x), round(y), [lav, (250, 236, 255), (232, 150, 214)][k % 3])
        if laid: cv.rect(38, 53, 46, 57, paper); cv.rect(41, 53, 42, 57, gold)
        else: cv.rect(29, 46, 35, 52, paper); cv.rect(29, 48, 35, 48, gold)
    elif name == 'Grave':
        a, b, c = (190, 186, 210), (150, 146, 176), (222, 220, 236); cv.rect(16, 54, 48, 58, st_d); cv.rect(18, 52, 46, 54, st); cv.ellipse(32, 28, 12, 12, a, b, c); cv.rect(20, 28, 44, 52, a); cv.rect(42, 30, 44, 52, b); cv.rect(20, 28, 21, 52, c); star(32, 28, 6)
        for k, n in enumerate((14, 10, 12)): cv.rect(32 - n // 2, 38 + 4 * k, 32 + n // 2, 38 + 4 * k, (120, 116, 148))
        for x, y in ((18, 51), (46, 50), (22, 53), (43, 53)): cv.set(x, y, (96, 150, 104)); cv.set(x, y - 1, (126, 186, 130))
    elif name == 'EmblemCrown':
        cv.rect(18, 40, 46, 44, glow); cv.rect(18, 44, 46, 45, (60, 150, 210))
        for x, h in ((20, 12), (26, 8), (32, 18), (38, 8), (44, 12)): line(cv, (x, 40), (x, 40 - h), 1, glow)
        for x, y in ((20, 27), (32, 20), (44, 27)): cv.ellipse(x, y, 1.8, 1.8, (255, 255, 255))
        for x in (24, 32, 40): cv.set(x, 42, gold)
        for k in range(26): cv.set(19 + k, 49 + math.sin(k * .7) * 1.6, (60, 150, 210))
    elif name == 'EmblemFamily':
        ring(32, 34, 15, 15, gold, 110); ring(32, 34, 13, 13, gold_d, 90); star(32, 32, 8, C['flower'], gold); line(cv, (32, 40), (32, 43), 0, (126, 200, 140))
        for x, y in ((24, 42), (32, 45), (40, 42)): flower(x, y)
    elif name == 'EmblemGuardian':
        for k in range(30): h = 13 - .1 * k if k < 14 else 11.6 * math.sqrt(max(0, 1 - ((k - 14) / 16) ** 2)); cv.rect(32 - h, 20 + k, 32 + h, 20 + k, (54, 66, 110)); cv.set(32 - h, 20 + k, gold); cv.set(32 + h, 20 + k, gold)
        star(32, 32, 7, glow, deep); cv.rect(19, 20, 45, 20, gold)
    elif name == 'StarMap':
        pts = [(16, 40), (22, 28), (31, 33), (38, 20), (46, 25), (50, 38)]
        for a in range(60): t = a / 60 * math.tau; cv.set(32 + 24 * math.cos(t), 32 + 17 * math.sin(t), (90, 130, 190) if a % 3 else gold)
        for a, b in zip(pts, pts[1:]): line(cv, a, b, 0, (90, 130, 190))
        for x, y in pts: cv.ellipse(x, y, 1.6, 1.6, glow)
        star(50, 38, 4)
    elif name.startswith('Skiff'):
        h, hl, sail = {'SkiffTide': ((52, 98, 128), (96, 160, 184), (150, 232, 255)), 'SkiffGrove': ((74, 104, 72), (124, 160, 104), (190, 246, 170)), 'SkiffFrost': ((86, 100, 148), (150, 172, 216), (214, 190, 255))}[name]
        for k in range(26): cv.rect(36, 12 + k, 36 + int(17 * math.sin(math.pi * min(1, (k + 3) / 30))), 12 + k, sail if k % 5 else C['white'])
        for k in range(10): cv.rect(8 + k * 1.2 + (k > 6) * 2, 44 + k, 56 - k * 1.2 - (k > 6) * 2, 44 + k, h if k > 2 else hl)
        cv.rect(6, 43, 58, 44, gold); line(cv, (6, 43), (2, 36), 0, gold); line(cv, (58, 43), (62, 34), 0, gold); line(cv, (34, 43), (34, 10), 0, gold_d); star(34, 9, 3); cv.rect(14, 56, 50, 57, (120, 90, 200))
        for k in range(6): cv.set(14 + k * 7, 49, C['flower'])
    elif name == 'Remains':
        cv.rect(12, 56, 52, 58, (44, 40, 60)); line(cv, (44, 57), (40, 24), 0, (90, 74, 66))
        for k in range(16): cv.rect(28 + (k % 3), 25 + k, 40 + k // 5, 25 + k, (118, 40, 56) if k < 13 else (84, 28, 44))
        star(35, 32, 3); cv.ellipse(20, 52, 6, 5, (92, 98, 124), (56, 60, 84), (150, 156, 184)); cv.rect(16, 52, 24, 53, (20, 18, 30)); line(cv, (26, 56), (38, 50), 0, (170, 178, 204)); cv.rect(38, 49, 41, 51, gold_d); cv.rect(48, 52, 53, 57, st_d)
    elif name.startswith('Door'):
        k = int(name[-1]); cv.rect(10, 10, 54, 58, st_d); cv.rect(12, 12, 52, 58, st); cv.rect(16, 16, 48, 58, (16, 12, 30)); cv.rect(18, 18, 46, 58, (30, 24, 58) if k < 3 else (60, 44, 110))
        for j in range(6): cv.rect(12, 12 + 8 * j, 14, 14 + 8 * j, st_l); cv.rect(50, 12 + 8 * j, 52, 14 + 8 * j, st_l)
        for a, b, o in ((17, 31, -k * 3.6), (33, 47, k * 3.6)):
            x0, x1 = round(max(16, a + o)), round(min(48, b + o))
            if x1 > x0:
                cv.rect(x0, 17, x1, 58, st); cv.rect(x0, 17, x0, 58, st_l); cv.rect(x1, 17, x1, 58, st_d)
                for y in (24, 38, 52): cv.rect(x0 + 2, y, x1 - 2, y, st_d)
        star(32, 13, 3, glow if k else gold, gold_d)
    elif name == 'Withered':
        cv.rect(20, 57, 45, 58, (70, 56, 62))
        for x, y in ((24, 42), (32, 38), (41, 44)): line(cv, (32, 58), (x, y), 0, (104, 88, 84)); cv.ellipse(x, y, 2.6, 2, (126, 104, 120), (92, 76, 92))
        for x in (16, 48): line(cv, (32, 57), (x, 58), 0, (84, 66, 60))
    elif name == 'Sapling':
        line(cv, (32, 58), (32, 42), 0, (96, 150, 110))
        for x, y in ((28, 42), (36, 44), (32, 37)): flower(x, y)
    elif name == 'Desk':
        cv.rect(12, 42, 52, 47, (118, 92, 78)); cv.rect(12, 42, 52, 42, (156, 126, 104)); cv.rect(18, 36, 28, 41, (246, 232, 204)); cv.rect(32, 33, 36, 41, (96, 60, 110)); cv.rect(38, 35, 41, 41, (60, 92, 120)); star(46, 37, 3, glow, deep)
        for x in (14, 47): cv.rect(x, 48, x + 3, 58, (84, 62, 54))
    cv.outline(); return cv


def tree(k):
    """A grown Nebula Bloom: pale trunk, heavy luminous crown."""
    rng = np.random.default_rng(40 + k); cv = Canvas(112, 128); bark, bark_d, bark_l = (116, 92, 122), (78, 60, 92), (162, 138, 168)
    for a in (-1, 1): line(cv, (56, 122), (56 + a * 13, 126), 1, bark_d); line(cv, (58, 78), (56 + a * 24, 56), 2, bark); line(cv, (57, 72), (56 + a * 12, 40), 1, bark)
    for s in range(60): t = s / 59; x = 56 + math.sin(t * 2.6 + k) * 4 * t; r = 5.5 * (1 - t * .55); y = 124 - t * 56; cv.rect(x - r, y, x + r, y + 1, bark); cv.rect(x - r, y, x - r + 1, y + 1, bark_l); cv.rect(x + r - 1, y, x + r, y + 1, bark_d)
    cols = [((96, 62, 160), (70, 44, 124)), ((128, 84, 196), None), ((168, 120, 226), None)]; blobs = []
    for r, n in ((32, 11), (20, 8), (6, 4)):
        o = rng.random()
        for j in range(n): a = o + j * math.tau / n; blobs.append((56 + math.cos(a) * r * 1.25, 46 + math.sin(a) * r * .78, 13 + rng.random() * 6))
    for lv, (c, d) in enumerate(cols):
        for x, y, r in blobs: rr = r * (1 - .24 * lv); cv.ellipse(x - lv * 1.6, y - lv * 2.4, rr, rr * .82, c, d, (206, 170, 246) if lv == 2 else None)
    for _ in range(150):
        a, r = rng.random() * math.tau, rng.random() ** .5; x, y = int(56 + math.cos(a) * r * 46), int(44 + math.sin(a) * r * 32); c = [(255, 214, 250), (236, 186, 255), (255, 240, 200)][int(rng.random() * 3)]
        if cv.px[y][x] is None: continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): cv.set(x + dx, y + dy, c)
        cv.set(x, y, C['flower'])
    cv.outline((44, 28, 74)); return cv


# ---------------------------------------------------------------- bosses: cutscene poses
ROYAL = ['Throne', 'Rise', 'Speak', 'Command', 'Wounded', 'Collapse']
BOSS_MODES = {'Queen': ROYAL, 'King': ROYAL, 'Ace': ROYAL, 'Joker': ['Speak', 'Bow', 'Clap', 'Laugh', 'LongLaugh', 'Mock', 'Smirk', 'Angry', 'Rage', 'Vanish', 'Wounded', 'Collapse']}


class JokerStory(B.Joker):
    def baton(self, cv, hand, ang, p, ph):
        if not p.get('bare'): super().baton(cv, hand, ang, p, ph)

    def pose(self, m, i, sd):
        w = math.tau * i / 8; n, c = math.sin(w), math.cos(w); B0 = dict(hand=(-12, 8), ang=-62, free=(4, 13)) if sd else self.BASE; P = lambda **k: B.pose(B0, **k)
        if m == 'Speak': return P(bob=.6 * (1 - c), sway=n * 2, head=(n * 1.2, 0), free=(-11, 2 + 2 * n) if sd else (18, 1 + 3 * n), ang=B0['ang'] + n * 10, jaw=1 + (i % 2), eyes=1.3, power=.3)
        if m == 'Bow':
            low = P(drop=7, lean=-4 if sd else 0, head=(-5, 9) if sd else (0, 9), hand=(-15, 12) if sd else (-19, 10), ang=-100, free=(-2, 8) if sd else (2, 7), eyes=.7, power=.2, sway=3); return B.key([(0, P()), (3, low), (5, low), (7, P())], i)
        if m == 'Clap': gap = [7, 3, 0, 0, 3, 6, 7, 7][i]; return dict(P(hand=(-9 - gap * .5, 1) if sd else (-2 - gap, 2), free=(-7 + gap * .4, 2) if sd else (2 + gap, 2), head=(0, -.6), jaw=2, eyes=1.2, sway=n, power=.2), bare=1)
        if m == 'Laugh': k = [0, 2, 0, 2, 0, 2, 1, 0][i]; return P(bob=-k, head=(1 if sd else n, -1.5 - k * .5), jaw=3.4, eyes=1.6, free=(-4, 7) if sd else (5, 7), hand=(B0['hand'][0], B0['hand'][1] - k), sway=2 * n, power=.5)
        if m == 'LongLaugh': k = 2 * (i % 2); return P(bob=-k, lean=2.4 if sd else 0, head=(3 if sd else n * 1.4, -4 - k * .6), jaw=4.4, eyes=2, hand=(-16, -7 - k) if sd else (-20, -6 - k), ang=-50 + n * 12, free=(12, -5 - k) if sd else (20, -7 - k), sway=5 * n, power=1.1)
        if m == 'Mock': return P(head=(-2 + 3 * (i in (2, 3, 4)), 2), lean=-2.5, free=(-9, -5) if sd else (9, -6), hand=(B0['hand'][0] + 1, 12), ang=-110, jaw=2, eyes=1.3, sway=n * 2, bob=.8 * abs(n), power=.2)
        if m == 'Smirk': return P(head=(n * .6, 1.6), eyes=1.9, jaw=.4, free=(-9, 3) if sd else (6, -2 + n), hand=(B0['hand'][0], B0['hand'][1] + 1), sway=1.4 * n, power=.5, bob=.4 * c)
        j = 1 - 2 * (i % 2)
        if m == 'Angry': return P(head=(j * .8, 3), lean=-2 if sd else j * .5, jaw=1.4, eyes=2, drop=2, hand=(-14, 12) if sd else (-17, 12), ang=-130 + j * 4, free=(8, 12) if sd else (17, 12), sway=4 * j, power=1.2)
        if m == 'Rage': up = P(head=(j, -4), jaw=5, eyes=2.4, lean=2 if sd else j * .6, bob=-2, hand=(-17, -4) if sd else (-21, -2), ang=-70, free=(12, -3) if sd else (21, -2), sway=8 * j, power=1.8); return B.key([(0, P(drop=5, head=(0, 4), jaw=1, eyes=2, power=1.2)), (2, up), (7, up)], i)
        if m == 'Vanish': return dict(P(hand=(-8, -10) if sd else (-8, -14), ang=0, head=(0, -1), jaw=2, eyes=2, power=1.6, sway=6 * n), fade=i / 7 * .98)
        hurt = P(drop=8, lean=-2 if sd else 0, head=(-2 + n * .5, 6), hand=(-13, 13) if sd else (-16, 14), ang=-150, free=(-2, 8) if sd else (3, 8), kneel=.8, jaw=1.4, eyes=.8, bob=n * .8, power=.1)
        if m == 'Wounded': return hurt
        M = lambda **k: B.mix(hurt, k, 1); return dict(B.key([(0, hurt), (2, M(head=(1, -2), jaw=4, eyes=1.8)), (5, M(drop=11, head=(-3, 9), eyes=.2)), (7, M(drop=12, head=(-3, 10), eyes=0.))], i), fade=max(0, (i - 2.5) / 5))


def story_boss(name):
    if name == 'Joker': return JokerStory()
    base = B.BOSSES[name]
    class Story(base):
        def pose(self, m, i, side):
            w = math.tau * i / 8; n = math.sin(w); I = base.pose(self, 'Idle', i, side); up = base.pose(self, 'Prep' if name != 'Ace' else 'HailPrep', 4, side); M = lambda a, **k: B.mix(a, k, 1)
            sit = M(I, drop=9 if name != 'King' else 7, kneel=.8, head=(0, 1 + .5 * n), bob=.4 * n, sway=n, power=.2)
            if m == 'Throne': return sit
            if m == 'Rise': return B.key([(0, sit), (2, M(sit, head=(0, 4))), (6, M(I, power=.8, eyes=1.6)), (7, M(I, power=.6, eyes=1.4))], i)
            if m == 'Speak': return M(I, free=(I['free'][0] + (-8 if side else 3), I['free'][1] - 9 + 2 * n), head=(n * .9, -.5 * abs(n)), jaw=1 + (i % 2), eyes=1.4, power=.4)
            if m == 'Command': top = M(up, jaw=2, eyes=1.8); return B.key([(0, I), (3, top), (7, top)], i)
            low = M(sit, drop=sit['drop'] + 2, head=(-1.5, 6 + .8 * n), lean=-2 if side else 0, eyes=.6, bob=1.1 * abs(n), power=-.3, jaw=.8, free=(I['free'][0] - (4 if side else 8), I['free'][1] - 4))
            if m == 'Wounded': return low
            return dict(B.key([(0, low), (2, M(low, head=(0, 2), jaw=2, eyes=1)), (5, M(low, head=(-2, 9), drop=low['drop'] + 2, eyes=0.)), (7, M(low, head=(-2, 10), drop=low['drop'] + 3, eyes=0.))], i), fade=max(0, (i - 3) / 4.4))
    return Story()


def boss_sheet(name):
    cw = B.W * B.SCALE; modes = BOSS_MODES[name]; views = {}
    for view in ('Down', 'Left'):
        b = story_boss(name); cells = np.zeros((len(modes), 8, cw, cw, 4), np.uint8)
        for r, m in enumerate(modes):
            for i in range(8):
                p = b.pose(m, i, view == 'Left'); cv = B.FineRig(B.W, B.H); b.draw(cv, view, p, i / 8); cv.outline(B.LINE); cx, cy, rx, ry, n, cols = b.aura
                if not p['fade']: B.motes(cv, cx, cy, rx, ry, n, i / 8, cols, 0)
                B.dissolve(cv, p['fade'], cols); cells[r, i] = np.array(cv.image(B.SCALE))
        ys, xs = np.nonzero((cells[..., 3] > 0).any((0, 1))); even = lambda v: int(v) // 2 * 2
        x0, y0, x1, y1 = max(0, even(xs.min() - 2)), max(0, even(ys.min() - 2)), min(cw, even(xs.max() + 4)), min(cw, even(ys.max() + 4)); w, h = x1 - x0, y1 - y0
        im = Image.fromarray(cells[:, :, y0:y1, x0:x1].transpose(0, 2, 1, 3, 4).reshape(len(modes) * h, 8 * w, 4).copy(), 'RGBA'); f = f'assets/story/{name.lower()}_story_{view.lower()}.png'; im.save(ROOT / f, optimize=True)
        views[view] = {'Image': f, 'CellWidth': w, 'CellHeight': h, 'Anchor': [round((B.GX * B.SCALE + 1 - x0) / w, 5), round(((B.GY + 1) * B.SCALE - y0) / h, 5)]}
    return {'Modes': modes, 'Views': views}


def sheet(rows, cols, w, h, draw):
    im = Image.new('RGBA', (w * 2 * cols, h * 2 * len(rows)), (0, 0, 0, 0))
    for r, name in enumerate(rows):
        for i in range(cols): im.alpha_composite(draw(name, i).image(2), (i * w * 2, r * h * 2))
    return im


def main(only):
    OUT.mkdir(parents=True, exist_ok=True); want = lambda k: not only or k in only; cfg_path = ROOT / 'tools/story-config.json'; cfg = json.loads(cfg_path.read_text(encoding='utf-8-sig')); art = cfg.setdefault('Art', {})
    save = lambda im, f: im.save(OUT / f, optimize=True)
    for who in ('warden', 'astra'):
        if want(who): save(sheet(POSES, 4, 48, 40, lambda p, i: single(who, p, i)), f'{who}_story.png')
    if want('older'): save(aged(lambda: sheet(POSES, 4, 48, 40, lambda p, i: single('warden', p, i, True))), 'warden_older_story.png'); save(aged(older_walk), 'warden_older_sheet.png')
    if want('duo'): save(sheet(DUO, 4, 64, 40, duo), 'duo_story.png')
    P = ROOT / 'assets/prologue/portraits'; new = {'warden': ['angry', 'sad', 'tears', 'tender'], 'astra': ['sad', 'tears', 'tearsmile', 'tender', 'angry']}; old = ('neutral', 'sad', 'tears', 'tender')
    if want('portraits'):
        for who, names in new.items():
            for x in names: G.portrait(who, x).save(P / f'{who}_{x}.png', optimize=True)
        for x in old: aged(lambda: G.portrait('warden', x, True)).save(P / f'warden_older_{x}.png', optimize=True)
    if want('props'):
        im = Image.new('RGBA', (1024, 128 * math.ceil(len(PROPS) / 8)), (0, 0, 0, 0))
        for k, name in enumerate(PROPS): im.alpha_composite(prop(name).image(2), (k % 8 * 128, k // 8 * 128))
        save(im, 'saga_props.png')
    if want('trees'):
        im = Image.new('RGBA', (672, 256), (0, 0, 0, 0))
        for k in range(3): im.alpha_composite(tree(k).image(2), (k * 224, 0))
        save(im, 'bloom_trees.png')
    bosses = art.setdefault('BossStory', {})
    for name in BOSS_MODES:
        if want(name): bosses[name] = boss_sheet(name); print(name, flush=True)
    art.update(Poses=POSES, Duo=DUO, Props=PROPS, StoryFiles=[f'assets/story/{f}.png' for f in ('warden_story', 'astra_story', 'warden_older_story', 'warden_older_sheet', 'duo_story', 'saga_props', 'bloom_trees')])
    S = cfg['Speakers']
    for who, names in new.items(): S[who.title()]['Portraits'].update({x: f'assets/prologue/portraits/{who}_{x}.png' for x in names})
    S['WardenOlder'] = {'Name': 'WARDEN', 'Title': 'Keeper of the garden', 'Color': '#a9c2ff', 'Sheet': 'assets/story/warden_older_sheet.png', 'Portraits': {x: f'assets/prologue/portraits/warden_older_{x}.png' for x in old}}
    for name, title, color in (('Queen', 'The Drowned Sovereign', '#7fe6ff'), ('King', 'The Conqueror', '#a6e88a'), ('Ace', 'The Frost Executioner', '#b9d6ff'), ('Joker', 'The Final Conductor', '#e79cff')):
        S[name] = {'Name': name.upper(), 'Title': title, 'Color': color, 'Portraits': {'neutral': f'assets/enemies/{name.lower()}/{name}_Portrait.png'}}; assert (ROOT / S[name]['Portraits']['neutral']).is_file(), name
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'); print('story art written')


if __name__ == '__main__': main(next((a.split('=', 1)[1].split(',') for a in sys.argv[1:] if a.startswith('--only=')), None))
