"""Gravity Spire textures, painted procedurally with numpy (no third-party art).

    python tools/gravity-spire-vfx.py

Writes transparent PNGs to the working render folder (build-gravity-spire.py publishes them). GS_Void is drawn with normal
blending so the centre stays truly black; everything else is light and is drawn additively by the runtime.
Palette: deep violet, royal purple, lavender and a little blue-white at the event horizon.
"""
import math, os
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

OUT = Path(os.environ.get('GD_VALIDATION_HOME', 'D:/GameDev/.gd-validation')) / 'gravity-spire/vfx'
WHITE = np.array([.97, .95, 1.0]); ICE = np.array([.78, .86, 1.0]); LAV = np.array([.8, .62, 1.0]); PURPLE = np.array([.58, .24, 1.0]); DEEP = np.array([.26, .07, .72]); ROSE = np.array([1.0, .36, .78])


def mix(stops, t):
    t = np.clip(t, 0, 1)[..., None]; out = np.zeros(t.shape[:-1] + (3,))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = ((t >= p0) & (t <= p1)).astype(float); f = (t - p0) / max(1e-6, p1 - p0); out = out * (1 - m) + m * (c0 + (c1 - c0) * f)
    return out


def save(name, rgb, a, size=None, blur=0):
    im = Image.fromarray((np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)]) * 255).astype(np.uint8), 'RGBA')
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    if size: im = im.resize((size, size), Image.Resampling.LANCZOS)
    OUT.mkdir(parents=True, exist_ok=True); im.save(OUT / f'{name}.png', optimize=True)


def polar(w):
    y, x = np.mgrid[-1:1:w * 1j, -1:1:w * 1j]; return x, y, np.hypot(x, y), np.arctan2(y, x)


def gauss(d, s): return np.exp(-(d / s) ** 2)


def swirl(r, th, arms, twist, rng, terms=7):
    """Spiral streaks that close on themselves around the circle."""
    n = np.zeros_like(r)
    for _ in range(terms):
        k = int(rng.integers(1, 5)) * arms; n += np.sin(k * th + twist * k / arms * np.log(np.maximum(r, .02)) + rng.uniform(0, 6.28)) / k ** .5
    return (n - n.min()) / np.ptp(n)


def main():
    rng = np.random.default_rng(404); x, y, r, th = polar(512)
    # Accretion disc: the hole's edge is at r = .36; streaks spiral inward and burn blue-white at the horizon.
    s = swirl(r, th, 2, 5.5, rng); s2 = swirl(r, th, 3, 9, rng)
    body = np.clip((r - .34) / .05, 0, 1) * np.clip((.98 - r) / .55, 0, 1) ** 1.5
    a = body * (.22 + .95 * s ** 2.2 + .35 * s2 ** 4)
    horizon = gauss(r - .385, .03)
    save('GS_Disc', mix([(0, WHITE), (.14, LAV), (.4, PURPLE), (1, DEEP)], (r - .36) / .6 + .25 * (1 - s)), np.clip(a + .85 * horizon, 0, 1), 256)
    # Streak: a few thin, bright orbits with comet tails; spun faster than the disc for depth.
    a = np.zeros_like(r)
    for rad, ph, ln in ((.52, .4, 2.4), (.66, 2.6, 1.9), (.8, 4.4, 1.5), (.9, 1.3, 1.1)):
        d = (th - ph) % math.tau; tail = np.clip(1 - d / ln, 0, 1) ** 1.6 * np.clip(d / .05, 0, 1); a = np.maximum(a, tail * gauss(r - rad - .02 * np.sin(th * 2), .013))
    save('GS_Streak', mix([(0, WHITE), (.5, LAV), (1, PURPLE)], r), a, 256)
    # Void: black body, soft edge, a thin photon ring that is brighter on one side.
    dark = np.clip((.80 - r) / .02, 0, 1); ringa = gauss(r - .83, .028) * (.6 + .4 * np.cos(th + 2.2)); halo = .5 * gauss(np.maximum(0, r - .82), .07)
    lit = np.clip(ringa + halo, 0, 1); al = np.clip(dark + lit * (1 - dark), 0, 1)
    save('GS_Void', mix([(0, WHITE), (.45, LAV), (1, PURPLE)], 1 - ringa) * (1 - dark)[..., None] + np.array([.008, .003, .02]) * dark[..., None], al, 128)
    # Pulse: crisp leading wave, trailing ripples, spoke distortion.
    w = np.abs(np.sin(th * 18 + 3 * np.sin(th * 5)))
    a = gauss(r - .93, .016) + .42 * gauss(r - .86, .035) * (.4 + .6 * w) + .22 * gauss(r - .74, .02) + .14 * np.clip((r - .3) / .6, 0, 1) ** 2 * (r < .93)
    save('GS_Pulse', mix([(0, WHITE), (.35, LAV), (1, PURPLE)], np.abs(r - .93) / .25), a * (r < 1))
    # Field: thin rim plus inward spiral lines. Deliberately faint: the road and enemies stay readable.
    s = swirl(r, th, 5, 7, rng); a = .55 * gauss(r - .965, .008) + .3 * s ** 6 * np.clip(r, 0, 1) * (r < .96) + .07 * (r < .965)
    save('GS_Field', mix([(0, DEEP), (.7, PURPLE), (1, LAV)], r), a)
    # Charge: motes falling into the centre.
    a = .5 * gauss(r, .16); yy, xx = np.mgrid[0:512, 0:512]
    for _ in range(34):
        an, rd = rng.uniform(0, 6.28), rng.uniform(.3, .93); cx, cy = 256 + math.cos(an) * rd * 250, 256 + math.sin(an) * rd * 250
        u = ((xx - cx) * math.cos(an) + (yy - cy) * math.sin(an)); v = (-(xx - cx) * math.sin(an) + (yy - cy) * math.cos(an)); a = np.maximum(a, np.exp(-(u / 20) ** 2 - (v / 2.6) ** 2) * (.5 + .5 * rd))
    save('GS_Charge', mix([(0, WHITE), (.4, LAV), (1, PURPLE)], r), a, 256)
    # Collapse: rays dragged inward, with a dark-ringed flash.
    rays = np.abs(np.cos(th * 7 + 1.8 * np.log(np.maximum(r, .03)))) ** 14; rays2 = np.abs(np.cos(th * 11 - 2 * np.log(np.maximum(r, .03)))) ** 30
    a = gauss(r - .22, .05) + (.8 * rays + .5 * rays2) * np.clip((r - .2) / .1, 0, 1) * np.clip((.98 - r) / .7, 0, 1) ** 1.3
    save('GS_Collapse', mix([(0, WHITE), (.3, ICE), (.55, LAV), (1, PURPLE)], r), a, 256)
    # Disruption: broken shards of a ring, purple-white (Orbital Disruption).
    ang = np.floor((th + math.pi) / math.tau * 17); off = rng.uniform(-.12, .08, 18)[ang.astype(int)]; edge = np.abs(((th + math.pi) / math.tau * 17) % 1 - .5)
    a = gauss(r - .8 - off, .022) * (edge < .42) + .3 * gauss(r - .8 - off, .08) * (edge < .42)
    save('GS_Disrupt', mix([(0, WHITE), (.5, ROSE), (1, PURPLE)], np.abs(r - .8 - off) / .12), a * (r < 1))
    # Enemy marks, drawn small: slow ring (chevrons under the feet), root cage, vulnerability cracks.
    chev = np.abs(((th / math.tau * 6) % 1) - .5) * 2; a = gauss(r - .84, .05) + .8 * gauss(r - .58 - .13 * chev, .055) * (chev < .8)
    save('GS_SlowRing', mix([(0, LAV), (1, PURPLE)], r), a * .9, 128)
    bars = np.abs(np.cos(th * 4)) ** 26; a = gauss(r - .86, .06) + gauss(r - .5, .035) * .8 + bars * (r > .48) * (r < .88) * .9
    save('GS_RootCage', mix([(0, WHITE), (.6, LAV), (1, PURPLE)], r), a, 128)
    a = np.zeros_like(r)
    for k in range(7):
        base = k * math.tau / 7 + rng.uniform(-.2, .2); wob = .22 * np.sin(r * 11 + k * 2.1) * r; d = np.abs((th - base - wob + math.pi) % math.tau - math.pi) * np.maximum(r, .05)
        a = np.maximum(a, gauss(d, .026 * (1.15 - r)) * np.clip((r - .12) / .1, 0, 1) * np.clip((.9 - r) / .2, 0, 1))
    save('GS_Cracks', mix([(0, WHITE), (.45, ROSE), (1, PURPLE)], r), a, 128, 1)
    # Small round dust mote for the orbiting debris.
    save('GS_Mote', mix([(0, WHITE), (.4, LAV), (1, PURPLE)], r), gauss(r, .2) + .4 * gauss(r, .5) * (r < 1), 32)
    print('Gravity Spire VFX written to', OUT)


if __name__ == '__main__':
    main()
