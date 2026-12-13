"""Author Command's pixel sheet and short wordless cues for Emberfall."""
from pathlib import Path
import math
import random
import runpy
import struct
import wave
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
art = runpy.run_path(str(ROOT / 'tools/build-prologue-art.py'))
Canvas, palette = art['Canvas'], art['C']
navy, shadow, ivory, gold, silver = (45, 67, 106), (27, 39, 66), (230, 225, 204), (218, 174, 82), (157, 169, 185)


def officer(direction, pose, index):
    cv = Canvas(32, 40)
    side = direction in ('Left', 'Right')
    pace = (0, 2, 0, -2)[index] if pose in ('walk', 'run') else 0
    bob = int((pose in ('run', 'board') and index % 2 == 1) or (pose == 'idle' and index == 1))
    y = 20 + bob
    for x, n in ((12, pace), (17, -pace)):
        cv.rect(x+n, 30, x+3+n, 36, shadow)
        cv.rect(x+n-int(side), 36, x+4+n, 38, navy)
    cv.rect(10, y, 21, y+12, navy)
    cv.rect(10, y+8, 21, y+9, gold)
    cv.rect(14, y+9, 17, y+12, shadow)
    cv.rect(13, y, 18, y+6, ivory)
    cv.rect(7, y+1, 11, y+4, ivory)
    cv.rect(20, y+1, 24, y+4, ivory)
    cv.rect(8, y+5, 10, y+9, navy)
    cv.rect(21, y+5, 23, y+8, navy)
    x, hand = (7, y+8) if side else (22, y+8)
    if pose == 'radio':
        hand = y-1-index%2
    elif pose in ('inspect', 'orders', 'board'):
        hand = y+int((3-index)*1.2)
        x += -2 if side else 2
    cv.rect(x, min(y+4, hand), x+2, max(y+5, hand), navy)
    cv.rect(x, hand, x+2, hand+1, palette['skin'])
    if pose in ('radio', 'inspect'):
        cv.rect(x-1, hand-2, x+2, hand-1, shadow)
        cv.set(x, hand-2, (123, 209, 243))
    cv.ellipse(15, 14+bob, 7, 6.7, palette['skin'], palette['skin_s'])
    cv.rect(9, 11+bob, 11, 16+bob, silver)
    cv.rect(19, 11+bob, 21, 16+bob, silver)
    cv.ellipse(15, 9+bob, 8.5, 4, navy, shadow)
    cv.rect(7, 11+bob, 23, 12+bob, gold)
    cv.set(15, 9+bob, gold)
    if direction == 'Up':
        cv.rect(10, 13+bob, 20, 18+bob, silver)
    else:
        for eye in ((11,) if side else (12, 18)):
            cv.rect(eye, 14+bob, eye+1, 14+bob+(pose!='idle' or index!=2), shadow)
        cv.rect(13 if side else 14, 18+bob, 16, 18+bob+(pose=='talk' and index%2), shadow)
    cv.outline()
    return cv.mirrored() if direction == 'Right' else cv


dest = ROOT / 'assets/prologue/characters'
sheet = Image.new('RGBA', (32*64, 4*80))
for row, direction in enumerate(('Down', 'Left', 'Right', 'Up')):
    for group, pose in enumerate(('idle', 'walk', 'run', 'talk', 'radio', 'inspect', 'orders', 'board')):
        for i in range(4):
            sheet.alpha_composite(officer(direction, pose, i).image(2), ((group*4+i)*64, row*80))
sheet.save(dest / 'command_sheet.png')
officer('Down', 'radio', 1).image(4).crop((20,16,109,120)).save(ROOT / 'assets/prologue/portraits/command_radio.png')

# Glottal harmonics with a single wordless pitch contour, plus filtered breath.
def cue(name, pitch, duration, drop, harmonics, noise):
    rng = random.Random(name)
    rate = 22050
    n = round(rate*duration)
    phase, breath = 0, 0
    samples = []
    for i in range(n):
        u = i/n
        phase += 2*math.pi*pitch*(1-drop*u+.022*math.sin(i/rate*48))/rate
        breath = breath*.87 + rng.uniform(-1, 1)*.13
        envelope = math.sin(math.pi*u)**1.7
        voiced = sum(weight*math.sin((k+1)*phase) for k,weight in enumerate(harmonics))
        samples.append(round(27000*envelope*math.tanh(voiced+noise*breath)))
    path = ROOT / 'assets/audio/story' / (name+'.wav')
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        out.writeframes(struct.pack('<'+'h'*n, *samples))


cue('ember_command', 148, .33, .15, (.04, .21, .32, .10, .16), .36)
cue('ember_warden', 114, .26, .13, (.21, .29, .09, .1), .28)
cue('ember_astra', 224, .23, -.18, (.23, .25, .13, .08), .18)
cue('ember_jack', 63, .72, .28, (.30, .25, .22, .13, .09), 1)

