"""Vertical dimensional portal, Jack's fireball and the hound rift: original pixel art on the same pixel grid as Jack (x2).

The portal stands upright like a torn door. It comes as two sheets with the same cells so a character can pass between them
(tools/rift-portal-runtime.js): Back = black dimensional depth, spiral and the whole rim; Front = the near (left) half of the
rim and the rune ring. Anchor: bottom centre of the rim, on the ground line.

Rows (frames): Open 12, Idle 12 (loop), Charge 8 (loop), Suction 8 (loop), Close 10.
    python tools/rift_pixel_art.py OUT_DIR     contact sheets for review only
"""
import math, sys
from pathlib import Path
from PIL import Image
from jack_pixel_art import AMBER, CRIM, HOT, ORANGE, RED, Rig, crack

SCALE, PW, PH, CX, CY, RX, RY = 2, 88, 112, 44, 56, 23, 41
ROWS = {'Open': 12, 'Idle': 12, 'Charge': 8, 'Suction': 8, 'Close': 10}
BLACK, DEEP, DARK, VIOLET, LILAC, PALE, WHITE = (6, 3, 12), (22, 9, 42), (48, 20, 88), (98, 46, 178), (150, 88, 236), (206, 160, 255), (244, 232, 255)
GLYPHS = [['101', '111', '010', '110', '011'], ['010', '111', '101', '101', '010']]


def portal(row, i):
    """(back, front) images of one frame."""
    n = ROWS[row]; t = i / n; w = math.tau * t; back, front = Rig(PW, PH), Rig(PW, PH)
    k = 1.; seam = 0.
    if row == 'Open': q = (i + 1) / n; seam = max(0, 1 - q * 1.9); k = max(0, min(1, (q - .18) / .72)); k = 1 - (1 - k) ** 2 * (1 - 1.1 * k); ky = min(1, .25 + q * 1.5)
    elif row == 'Close': q = i / (n - 1); k = max(0, 1 - q * 1.15) ** 1.2; ky = 1 - q * .35 if q < .8 else .74 * (1 - q) * 4; seam = max(0, q - .55) * 1.6
    else: ky = 1.
    hot = {'Charge': .35, 'Suction': .25}.get(row, 0); spin = {'Suction': -1}.get(row, 1)
    rx, ry = max(.6, RX * k), max(1., RY * ky)
    for y in range(PH):
        for x in range(PW):
            u, v = (x + .5 - CX) / rx, (y + .5 - CY) / ry; r, a = math.hypot(u, v), math.atan2(v, u)
            edge = 1 + .035 * math.sin(a * 5 + w) + .03 * math.sin(a * 8 - w * 2) + .02 * math.sin(a * 13 + w * 3)
            c = None
            if r < edge - .02:                                  # depth: a spiral that sinks into black
                s = math.sin(a * 3 * spin + 8.5 * r ** .6 - w) + .35 * math.sin(a * 5 - 6 * r + w * 2); d = r * 1.15 + s * .2 + hot * .35
                c = BLACK if d < .5 else DEEP if d < .72 else DARK if d < .9 else VIOLET if d < 1.12 else LILAC
                if row == 'Suction' and math.sin(a * 9 + 14 * r + w * 3) > .93 and r > .3: c = PALE
            band = (r - edge) * min(rx, ry) if k > .12 else 9
            if -2.4 <= band <= 2.8 and k > .12:
                f = math.sin(a * 6 + w * 2) * .5 + math.sin(a * 11 - w) * .3 + hot
                rim = WHITE if abs(band) < .7 and f > .15 else PALE if abs(band) < 1.2 else LILAC if abs(band) < 2 else VIOLET
                back.burn(x, y, rim)
                if u < -.12: front.burn(x, y, rim)              # near edge, drawn over whoever is still inside
            elif c: back.set(x, y, c); (c in (LILAC, PALE, VIOLET)) and back.burn(x, y, c)
            elif k > .3 and 2.8 < band < 7 + 2 * math.sin(a * 7 + w * 2) and (x * 7 + y * 13 + i * 5) % 11 < 2: back.burn(x, y, DARK if band > 5 else VIOLET)
    if seam > 0:                                                # the first tear: a vertical line of light
        for y in range(int(CY - RY * ky * .95), int(CY + RY * ky * .95)):
            j = round(1.3 * math.sin(y * .9 + i)); back.burn(CX + j, y, WHITE); back.burn(CX + j - 1, y, PALE); back.burn(CX + j + 1, y, LILAC)
    if k > .55:                                                 # rune ring
        for g in range(10):
            a = math.tau * (g + 2 * t * spin) / 10; gx, gy = CX + math.cos(a) * (rx + 9), CY + math.sin(a) * (ry + 8); lit = .5 + .5 * math.sin(w * (2 if hot else 1) + g * 2.2) + hot
            for yy, line in enumerate(GLYPHS[g % 2]):
                for xx, b in enumerate(line):
                    if b == '1': front.burn(gx - 1 + xx, gy - 2 + yy, PALE if lit > .95 else LILAC if lit > .4 else VIOLET)
    m = 26 if row in ('Charge', 'Suction', 'Open') else 18      # drifting motes; suction and charge pull them in
    for g in range(m):
        p = (t + g * .618) % 1; p = 1 - p if row in ('Charge', 'Suction', 'Open') else p; a = g * 2.399 + p * 1.6 * spin; rr = 1.08 + p * .72
        if k > .2: front.burn(CX + math.cos(a) * rr * rx, CY + math.sin(a) * rr * ry, [VIOLET, LILAC, PALE, DARK][g % 4])
    return back, front


def fireball(kind, i):
    """Grow 6, Fly 6 (loop, flying right), Burst 8. Cell 48x48."""
    cv = Rig(48, 48); c = 24
    if kind == 'Burst':
        q = i / 7
        for y in range(48):
            for x in range(48):
                d = math.hypot(x - c, y - c); a = math.atan2(y - c, x - c); R = 5 + 16 * q ** .6 + 1.4 * math.sin(a * 9 + i) + 1.2 * math.sin(a * 13 - i * 2) + math.sin(a * 4 + i * 3); hole = max(0, (q - .3) * 24) + (1.2 * math.sin(a * 6 + i) + .9 * math.sin(a * 11) if q > .3 else -2)
                if hole <= d <= R:
                    e = (R - d) / max(1, R - hole) - q * .75 + .25
                    if e > -.3: cv.burn(x, y, HOT if e > .6 else AMBER if e > .35 else ORANGE if e > .12 else CRIM if e > -.12 else RED)
        for k in range(14):
            a = k * 2.399; r = 8 + q * 16 + k % 4
            if q < .95: cv.burn(c + math.cos(a) * r, c + math.sin(a) * r, [AMBER, ORANGE, CRIM][k % 3])
        return cv
    R = 3 + 1.5 * i if kind == 'Grow' else 10.5; ph = i / 6 * math.tau
    for y in range(48):
        for x in range(48):
            dx, dy = x - c - (4 if kind == 'Fly' else 0), y - c; d = math.hypot(dx, dy); a = math.atan2(dy, dx); v = d + .55 * math.sin(a * 7 + ph) + .5 * math.sin(a * 4 - ph * 2) + .35 * math.sin(a * 11 + ph)
            if kind == 'Fly' and dx < 0:                        # ragged tail
                L = 22 + 4 * math.sin(dy * 1.3 + ph); half = R * (1 + dx / L); 
                if -dx < L and abs(dy + math.sin(dx * .5 + ph) * 1.2) < half: v = min(v, R * (.35 + .75 * (-dx / L) + .35 * abs(dy) / max(1, half)))
            if v <= R: cv.burn(x, y, HOT if v < R * .38 else AMBER if v < R * .6 else ORANGE if v < R * .82 else CRIM if v < R * .94 else RED)
    if kind == 'Grow':
        for k in range(10): a = k * 2.399 + i; r = R + 3 + (5 - i) * 1.6 + k % 3; cv.burn(c + math.cos(a) * r, c + math.sin(a) * r, [AMBER, ORANGE, CRIM][k % 3])
    return cv


def hound_rift(i):
    """Ground tear a Void Hound climbs out of: 0-3 cracks spread, 4-8 open and glowing with dust, 9-11 seal. Cell 56x40, centre (28, 26)."""
    cv = Rig(56, 40); cx, cy = 28, 26; o = min(1, i / 5) if i < 9 else 1 - (i - 8) / 4; spread = min(1, (i + 1) / 4); fade = 1 if i < 9 else 1 - (i - 8) / 4
    for k in range(7):
        a = k * math.tau / 7 + .3; pts = [(cx, cy)]; L = (15 + k * 5 % 8) * spread
        for s in (.35, .7, 1): pts.append((cx + math.cos(a + (.35 if s == .7 else 0)) * L * s, cy + math.sin(a + (.35 if s == .7 else 0)) * L * s * .48))
        for a0, b0 in zip(pts, pts[1:]): cv.line((a0[0], a0[1] + 1), (b0[0], b0[1] + 1), (20, 12, 22))
        crack(cv, pts, i / 12 + k * .2, .9 * fade - .6)
    if o > .15:
        for y in range(40):
            for x in range(56):
                d = math.hypot((x - cx) / (14 * o), (y - cy) / (6.5 * o)) + .07 * math.sin(math.atan2(y - cy, x - cx) * 7 + i)
                if d < 1: cv.set(x, y, BLACK if d < .5 else DEEP if d < .7 else DARK) if d < .82 else cv.burn(x, y, VIOLET if (x + i) % 3 else ORANGE)
                elif d < 1.16: cv.burn(x, y, ORANGE if (x * 3 + y + i) % 4 else AMBER)
    if 2 <= i <= 9:
        for k in range(16):
            a = k * 2.399; q = ((i - 2) / 8 + k * .13) % 1; cv.set(cx + math.cos(a) * (8 + 14 * q), cy - 2 - q * (9 + k % 7) + math.sin(a) * 4, [(96, 84, 88), (68, 58, 66), (126, 112, 112)][k % 3])
        for k in range(9): q = (i * .17 + k * .29) % 1; cv.burn(cx + math.sin(k * 2.1) * 10, cy - q * 22, [LILAC, ORANGE, VIOLET][k % 3])
    return cv


def sheets():
    """name -> (image, cell w, cell h, {row: frames})"""
    s = lambda cv: cv.image(SCALE); out = {}
    for layer in (0, 1):
        im = Image.new('RGBA', (PW * 2 * 12, PH * 2 * len(ROWS)), (0, 0, 0, 0))
        for r, (row, n) in enumerate(ROWS.items()):
            for i in range(n): im.alpha_composite(s(portal(row, i)[layer]), (i * PW * 2, r * PH * 2))
        out['Rift_Back' if layer == 0 else 'Rift_Front'] = im
    im = Image.new('RGBA', (96 * 8, 96 * 3), (0, 0, 0, 0))
    for r, (kind, n) in enumerate((('Grow', 6), ('Fly', 6), ('Burst', 8))):
        for i in range(n): im.alpha_composite(s(fireball(kind, i)), (i * 96, r * 96))
    out['Jack_Fireball'] = im
    im = Image.new('RGBA', (112 * 12, 80), (0, 0, 0, 0))
    for i in range(12): im.alpha_composite(s(hound_rift(i)), (i * 112, 0))
    out['Hound_Rift'] = im
    return out


if __name__ == '__main__':
    for name, im in sheets().items():
        b = Image.new('RGBA', im.size, (58, 50, 62, 255)); b.alpha_composite(im); b.save(Path(sys.argv[1]) / f'{name}.png')
