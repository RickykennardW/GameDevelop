"""Draw the Ember Hollow survivors (Stage 1-3 / 1-4 civilians) as pixel-art sheets in the style of Warden and Astra.
Idempotent, in place, no backups.

    python tools/build-civilians.py [--no-register]

Same method as the Prologue actors (tools/build-prologue-art.py, whose Canvas, outline and palette are reused): drawn
procedurally on a 32 x 40 native grid, outlined, doubled with nearest-neighbour -> 64 x 80 cells, anchor (0.5, 0.94),
drawn at the actors' scale (1.35), so a survivor has exactly the art-pixel size and proportions of Astra.
Five survivors, each with their own silhouette and the marks of the attack (ash smudges, torn hems, scorched sleeves):
    Miner    yellow hard hat with a lamp, rust work jacket, red toolbox
    Elder    grey bun, maroon shawl, stooped, walking cane
    Courier  dark hair, long slate coat, satchel on a strap
    Medic    short brown hair, red headband, pale coat with a red armband, white case with a red cross
    Hauler   scarf, ochre tunic, a bundle of belongings on the back
assets/civilians/<Id>_sheet.png: rows Down, Left, Right, Up (Right is the mirrored Left, as for the actors);
columns Idle 0-3 (breathing, looking left and right), Move 0-5 (running), Hit 0-1 (flinching, arms up).
Writes tools/civilian-sheets.json (read by tools/build-outpost.py) and registers the sheets (smoothed off, like the actors).
"""
import importlib.util, json, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
_s = importlib.util.spec_from_file_location('prologue_art', ROOT / 'tools/build-prologue-art.py'); PA = importlib.util.module_from_spec(_s); _s.loader.exec_module(PA)
Canvas, C = PA.Canvas, PA.C

IDS = ['Miner', 'Elder', 'Courier', 'Medic', 'Hauler']
ROWS = ['Down', 'Left', 'Right', 'Up']
COLS = [('Idle', 4), ('Move', 6), ('Hit', 2)]
OUT = ROOT / 'assets' / 'civilians'
ASH, ASH_D, SCORCH = (120, 112, 116), (84, 76, 84), (60, 44, 46)
WOOD, STRAP, SACK, SACK_S, SACK_H = (112, 80, 52), (92, 64, 44), (150, 116, 84), (112, 84, 60), (184, 150, 110)

P = {
    'Miner': dict(hair=(92, 62, 44), hair_h=(130, 92, 64), coat=(176, 92, 52), coat_s=(130, 64, 40), trim=(70, 52, 40), pants=(60, 62, 78), boot=(44, 34, 32),
                  hat='helmet', prop='toolbox', eye=(60, 50, 40)),
    'Elder': dict(hair=(196, 192, 196), hair_h=(232, 230, 232), coat=(128, 56, 64), coat_s=(92, 38, 48), trim=(180, 150, 110), pants=(92, 80, 76), boot=(52, 40, 38),
                  hat='bun', prop='cane', eye=(70, 66, 80), stoop=1),
    'Courier': dict(hair=(40, 36, 44), hair_h=(78, 70, 88), coat=(88, 104, 124), coat_s=(62, 74, 94), trim=(40, 48, 62), pants=(52, 54, 66), boot=(36, 30, 36),
                    hat='short', prop='satchel', eye=(48, 58, 96), long=1),
    'Medic': dict(hair=(122, 78, 52), hair_h=(164, 114, 80), coat=(226, 224, 218), coat_s=(180, 178, 182), trim=(200, 52, 52), pants=(84, 96, 120), boot=(40, 36, 46),
                  hat='band', prop='case', eye=(70, 90, 60)),
    'Hauler': dict(hair=(64, 46, 36), hair_h=(104, 76, 58), coat=(186, 150, 82), coat_s=(140, 108, 58), trim=(150, 60, 52), pants=(76, 66, 58), boot=(44, 34, 30),
                   hat='scarf', prop='bundle', eye=(64, 52, 44)),
}


def legs(cv, p, run, side, hit):
    pants, boot = p['pants'], p['boot']
    if side:
        off = [0, 1, 2, 0, -1, -2][run] if run >= 0 else 0
        cv.rect(14 - off, 32, 16 - off, 36, pants); cv.rect(13 - off, 37, 17 - off, 38, boot)
        cv.rect(16 + off, 32, 18 + off, 36, pants); cv.rect(15 + off, 37, 19 + off, 38, boot)
        cv.set(16 + off, 34, SCORCH)   # torn knee
    else:
        l1 = [0, 1, 2, 0, 0, 0][run] if run >= 0 else 0; l2 = [0, 0, 0, 0, 1, 2][run] if run >= 0 else 0; sp = 1 if hit else 0
        cv.rect(12 - sp, 32, 14 - sp, 36 - l1, pants); cv.rect(11 - sp, 37 - l1, 14 - sp, 38 - l1, boot)
        cv.rect(17 + sp, 32, 19 + sp, 36 - l2, pants); cv.rect(17 + sp, 37 - l2, 20 + sp, 38 - l2, boot)
        cv.set(13 - sp, 34, SCORCH)


def bundle_behind(cv, d, y):
    if d == 'Up': cv.ellipse(15.5, y + 4, 7, 5.5, SACK, SACK_S, SACK_H); cv.rect(9, y + 3, 22, y + 3, STRAP)
    elif d == 'Left': cv.ellipse(21, y + 3, 4.5, 5.5, SACK, SACK_S, SACK_H)
    else: cv.ellipse(15.5, y - 1, 7, 2.5, SACK, None, SACK_H)   # peeks over the shoulders


def body(cv, p, d, run, bob, hit):
    side = d in ('Left', 'Right')
    legs(cv, p, run, side, hit)
    y = 21 + bob + p.get('stoop', 0); pr = p['prop']
    if pr == 'bundle' and d != 'Up': bundle_behind(cv, d, y)
    coat, cs = p['coat'], p['coat_s']; low = y + (13 if p.get('long') else 11)
    cv.rect(10, y, 21, y + 10, coat); cv.rect(10, y + 7, 21, y + 10, cs)
    if p.get('long'): cv.rect(10, y + 11, 21, low, cs)
    cv.rect(10, low, 21, low, cs)
    for x in range(10, 22, 3): cv.set(x, low + 1, cs)   # torn, ragged hem
    if p['hat'] == 'scarf' and d != 'Up':
        cv.rect(11, y - 1, 20, y + 1, p['trim'])
        if d == 'Down': cv.rect(17, y + 2, 18, y + 5, p['trim'])
        else: cv.rect(18, y + 2, 19, y + 5, p['trim'])
    elif p['hat'] == 'bun': cv.rect(9, y - 1, 22, y + 3, coat); cv.rect(9, y + 3, 22, y + 3, p['trim'])   # shawl
    else: cv.rect(10, y - 1, 21, y, p['trim'])   # collar
    if d == 'Down':
        cv.rect(15, y + 1, 16, y + 9, cs)
        if pr == 'satchel':
            for k in range(9): cv.set(11 + k, y + k, (110, 72, 44))
        if pr == 'bundle': cv.rect(11, y, 12, y + 6, STRAP); cv.rect(19, y, 20, y + 6, STRAP)
    elif d == 'Up':
        if pr == 'bundle': bundle_behind(cv, d, y)
        if pr == 'satchel':
            for k in range(9): cv.set(20 - k, y + k, (110, 72, 44))
    for x, yy in ((12, 2), (19, 5), (13, 8), (18, 1), (11, 6)): cv.set(x, y + yy, ASH if (x + yy) % 2 else ASH_D)   # ash
    sw = [0, 1, 2, 1, 0, -1][run] if run >= 0 else 0
    if hit: return   # the raised forearms are drawn over the head (frame())
    if side:
        cv.rect(15 + sw, y + 1, 17 + sw, y + 7, cs); cv.rect(15 + sw, y + 8, 17 + sw, y + 9, C['skin'])
    else:
        cv.rect(7, y + 1 + sw, 9, y + 7 + sw, cs); cv.rect(7, y + 8 + sw, 9, y + 9 + sw, C['skin']); cv.set(8, y + 3 + sw, SCORCH)
        cv.rect(22, y + 1 - sw, 24, y + 7 - sw, cs); cv.rect(22, y + 8 - sw, 24, y + 9 - sw, C['skin'])
    # carried belongings
    if side: hx, hy, bw = 15 + sw, y + 9, 2
    elif d == 'Up': hx, hy, bw = 7, y + 9 + sw, 4
    else: hx, hy, bw = 22, y + 9 - sw, 4
    if pr == 'toolbox':
        cv.rect(hx, hy + 1, hx + bw, hy + 4, (196, 52, 44)); cv.rect(hx, hy + 1, hx + bw, hy + 1, (232, 96, 70)); cv.set(hx + bw // 2, hy, (60, 60, 66))
    if pr == 'case':
        cv.rect(hx, hy + 1, hx + bw, hy + 4, (238, 236, 232)); m = hx + bw // 2
        cv.set(m, hy + 2, (210, 50, 50)); cv.set(m, hy + 3, (210, 50, 50))
        if bw > 2: cv.set(m - 1, hy + 2, (210, 50, 50)); cv.set(m + 1, hy + 2, (210, 50, 50))
        if d != 'Up':   # red armband
            if side: cv.rect(15 + sw, y + 3, 17 + sw, y + 3, p['trim'])
            else: cv.rect(22, y + 3 - sw, 24, y + 3 - sw, p['trim'])
    if pr == 'cane':
        if d == 'Up': cv.rect(8, y + 9 + sw, 8, 38, WOOD)
        elif side: cv.rect(14 + sw, y + 9, 14 + sw, 38, WOOD)
        else: cv.rect(25, y + 9 - sw, 25, 38, WOOD)
    if pr == 'satchel' and d != 'Up':
        bx = 9 if d == 'Down' else 17
        cv.rect(bx, y + 7, bx + 3, y + 10, (126, 84, 52)); cv.rect(bx, y + 7, bx + 3, y + 7, (90, 58, 36))
    if pr == 'bundle' and side: cv.rect(19, y, 20, y + 6, STRAP)


def head(cv, p, d, bob, look, blink, scared):
    st = p.get('stoop', 0); cy = 12 + bob + st; hair, hh = p['hair'], p['hair_h']; sh = -st if d == 'Left' else 0; cx = 15.5 + sh
    cv.ellipse(cx, cy, 8.5, 8, C['skin'], C['skin_s'])
    hat = p['hat']
    if d == 'Up':
        cv.ellipse(cx, cy - .5, 8.8, 8.3, hair, None, hh)
    elif d == 'Down':
        cv.ellipse(cx, cy - 4, 8.8, 5, hair, None, hh)
        tall = 3 if hat in ('bun', 'band', 'scarf') else 1
        cv.rect(7, cy - 3, 8, cy + tall, hair); cv.rect(23, cy - 3, 24, cy + tall, hair)
        for x in (10, 13, 17, 20): cv.set(x, cy - 1, hair)
        ey = cy + 2
        for ex in (11, 18):
            if blink: cv.rect(ex, ey, ex + 2, ey, C['line'])
            else: cv.rect(ex, ey - 1, ex + 2, ey + 1, p['eye']); cv.set(ex + 1 + look, ey - 1, C['white'])
        cv.set(10, ey + 3, ASH); cv.set(20, ey + 2, ASH_D)   # soot on the cheeks
        cv.rect(15, cy + 5, 16, cy + 5 + (1 if scared else 0), C['mouth'])
    else:
        cv.ellipse(cx + 1.5, cy - 2.5, 8.5, 6.5, hair, None, hh)
        cv.rect(18 + sh, cy - 3, 23 + sh, cy + (4 if hat in ('bun', 'band') else 1), hair)
        ex = 10 + sh + (look if look < 0 else 0)
        if blink: cv.rect(ex, cy + 2, ex + 1, cy + 2, C['line'])
        else: cv.rect(ex, cy + 1, ex + 1, cy + 3, p['eye'])
        cv.set(ex + 2, cy + 4, ASH)
        cv.rect(9 + sh, cy + 5, 10 + sh, cy + 5 + (1 if scared else 0), C['mouth'])
    if hat == 'helmet':
        Y, Yd, L = (226, 184, 52), (176, 132, 36), (255, 244, 180)
        if d == 'Up': cv.ellipse(cx, cy - 3, 9.4, 6, Y, Yd); cv.rect(6, cy, 25, cy, Yd)
        elif d == 'Down': cv.ellipse(cx, cy - 4.5, 9.4, 5, Y, Yd); cv.rect(6, cy - 1, 25, cy - 1, Yd); cv.rect(14, cy - 7, 17, cy - 5, L)
        else: cv.ellipse(cx + 1, cy - 4, 9.2, 5, Y, Yd); cv.rect(5, cy - 1, 23, cy - 1, Yd); cv.rect(7, cy - 6, 9, cy - 4, L)
        cv.set(cx + 4, cy - 6, (120, 110, 100)); cv.set(cx + 5, cy - 6, ASH_D)   # dent and soot
    elif hat == 'bun':
        cv.ellipse(cx if d in ('Down', 'Up') else cx + 4, cy - 8.5, 3, 2.5, hair, None, hh)
    elif hat == 'band':
        if d == 'Up': cv.rect(7, cy - 4, 24, cy - 4, p['trim'])
        elif d == 'Down': cv.rect(8, cy - 4, 23, cy - 4, p['trim'])
        else: cv.rect(8 + sh, cy - 4, 23 + sh, cy - 4, p['trim']); cv.rect(23 + sh, cy - 4, 24 + sh, cy, p['trim'])
    elif hat == 'scarf' and d == 'Up': cv.rect(11, cy + 7, 20, cy + 9, p['trim'])


def frame(cid, d, mode, i):
    p = P[cid]; mirror = d == 'Right'; dd = 'Left' if mirror else d
    run, bob, look, blink, hit, scared = -1, 0, 0, False, False, False
    if mode == 'Idle': bob = [0, 1, 0, 1][i]; look = [0, 0, -1, 1][i]; blink = i == 1
    elif mode == 'Move': run = i; bob = [0, 1, 1, 0, 1, 1][i]; scared = True
    else: hit = True; bob = 1 + i; blink = True; scared = True
    cv = Canvas(32, 40)
    body(cv, p, dd, run, bob, hit)
    head(cv, p, dd, bob, look, blink, scared)
    if hit:   # forearms raised in front of the face, shaking between the two frames
        y = 21 + bob + p.get('stoop', 0); j = i
        if dd == 'Left': cv.rect(9 + j, y - 7, 11 + j, y + 1, p['coat_s']); cv.rect(9 + j, y - 9, 11 + j, y - 8, C['skin'])
        else:
            for x0 in (9 - j, 20 + j): cv.rect(x0, y - 6, x0 + 2, y + 1, p['coat_s']); cv.rect(x0, y - 8, x0 + 2, y - 7, C['skin'])
    cv.outline()
    return (cv.mirrored() if mirror else cv).image(2)


def main():
    OUT.mkdir(parents=True, exist_ok=True); types = {}; cw, ch = 64, 80
    for cid in IDS:
        sheet = Image.new('RGBA', (cw * sum(n for _, n in COLS), ch * len(ROWS)), (0, 0, 0, 0))
        for r, d in enumerate(ROWS):
            col = 0
            for m, n in COLS:
                for f in range(n): sheet.alpha_composite(frame(cid, d, m, f), (col * cw, r * ch)); col += 1
        name = f'assets/civilians/{cid}_sheet.png'; sheet.save(ROOT / name, optimize=True); types[cid] = {'Sheet': name}
    spec = {'Note': 'Generated by tools/build-civilians.py (pixel art in the style of tools/build-prologue-art.py). Rows Down, Left, Right, Up; columns Idle 4, Move 6, Hit 2.',
            'Cell': [cw, ch], 'Anchor': [0.5, 0.94], 'Rows': ROWS, 'Cols': [{'Mode': m, 'Start': sum(x for _, x in COLS[:i]), 'Count': n} for i, (m, n) in enumerate(COLS)], 'Order': IDS, 'Types': types}
    (ROOT / 'tools/civilian-sheets.json').write_text(json.dumps(spec, indent=1) + '\n', encoding='utf-8')
    if '--no-register' in sys.argv: print(f'Civilians drawn: {len(types)} sheets, cell {cw}x{ch} (not registered)'); return
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']; have = {r['name'] for r in res}; added = 0
    for t in types.values():
        if t['Sheet'] not in have: res.append({'file': t['Sheet'], 'kind': 'image', 'metadata': '', 'name': t['Sheet'], 'smoothed': False, 'userAdded': True}); added += 1
    if added: pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'Civilians drawn: {len(types)} sheets, cell {cw}x{ch}, {added} resources registered')


if __name__ == '__main__': main()
