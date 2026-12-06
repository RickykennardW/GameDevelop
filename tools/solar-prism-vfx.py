"""Solar Prism beam VFX textures, painted procedurally with numpy (no third-party art).

    python tools/solar-prism-vfx.py

Writes nine transparent PNGs to ArtSource/Blender/Renders/SolarPrism/vfx/ (the builder publishes them). Beam strips tile horizontally
(every noise term has an integer period across the strip width) so the runtime can scroll them as
PIXI TilingSprites. Palette follows the tower: white-hot core, cyan-blue glow, violet prismatic fringe; split beams lavender-violet. Colours are straight (not premultiplied); the runtime draws them with additive blending.
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'ArtSource/Blender/Renders/SolarPrism/vfx'   # build-solar-prism.py copies these into assets with a revision tag
RNG = np.random.default_rng(31)

WHITE = np.array([1.0, .98, .9]); GOLD = np.array([1.0, .72, .28]); AMBER = np.array([1.0, .5, .12])
VIOLET = np.array([.55, .32, 1.0]); CYAN = np.array([.45, .85, 1.0]); BLUE = np.array([.22, .45, 1.0])
LAVENDER = np.array([.78, .66, 1.0]); DEEP = np.array([.32, .14, .82]); ICE = np.array([.8, .93, 1.0])


def save(name, rgb, alpha, blur=0):
    rgba = np.dstack([np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)])
    im = Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA')
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    OUT.mkdir(parents=True, exist_ok=True); im.save(OUT / f'{name}.png', optimize=True)


def periodic_noise(w, h, terms, rng, vscale=1.0):
    """Sum of travelling sines with integer horizontal frequency: tiles seamlessly along x."""
    x = np.linspace(0, 2 * math.pi, w, endpoint=False)[None, :]; y = np.linspace(-1, 1, h)[:, None]
    n = np.zeros((h, w))
    for _ in range(terms):
        k = rng.integers(1, 9); phase = rng.uniform(0, 2 * math.pi); vy = rng.uniform(-2.5, 2.5) * vscale
        n += np.sin(k * x + vy * y * math.pi + phase) / k ** .6
    return (n - n.min()) / (np.ptp(n) + 1e-9)


def mix(stops, t):
    """Piecewise-linear colour ramp; stops = [(pos, rgb), ...]."""
    t = np.clip(t, 0, 1)[..., None]; out = np.zeros(t.shape[:-1] + (3,))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = ((t >= p0) & (t <= p1)).astype(float); f = (t - p0) / max(1e-6, p1 - p0)
        out = out * (1 - m) + m * (c0 + (c1 - c0) * f)
    return out


def beam(name, w, h, core, glow, stops, streaks, fringe, seed):
    rng = np.random.default_rng(seed); y = np.abs(np.linspace(-1, 1, h))[:, None]
    n = periodic_noise(w, h, 10, rng); s = periodic_noise(w, h, 6, rng, vscale=.3)
    wob = .06 * (periodic_noise(w, 1, 4, rng) - .5)                       # gentle width breathing
    d = np.clip(y + wob, 0, 1)
    body = np.exp(-(d / core) ** 2)                                         # hot centre
    halo = np.exp(-(d / glow) ** 1.6) * (.55 + .45 * n)                     # soft energy envelope
    filaments = np.clip((s - (1 - streaks)) / streaks, 0, 1) ** 2 * np.exp(-(d / (glow * .8)) ** 2)
    edge = np.exp(-((d - fringe) / .08) ** 2) * (.4 + .6 * n)               # prismatic fringe
    a = np.clip(body + .75 * halo + .5 * filaments + .35 * edge, 0, 1)
    a = a * np.clip((1 - y) / .22, 0, 1) ** 2                              # fade to zero at the strip edges
    heat = np.clip(body + .35 * filaments, 0, 1)
    rgb = mix(stops, 1 - heat)
    rgb = rgb * (1 - .55 * edge[..., None]) + .55 * edge[..., None] * mix([(0, CYAN), (1, VIOLET)], n)
    save(name, rgb, a)


def radial(w):
    y, x = np.mgrid[-1:1:w * 1j, -1:1:w * 1j]; return np.hypot(x, y), np.arctan2(y, x)


def main():
    S = 256
    beam('SP_BeamCore', S, 64, .16, .55, [(0, WHITE), (.3, CYAN), (.7, BLUE), (1, VIOLET)], .25, .78, 3)
    beam('SP_BeamGlow', S, 128, .05, .7, [(0, CYAN), (.5, BLUE), (1, VIOLET)], .35, .9, 5)
    beam('SP_BeamOvercharge', S, 80, .26, .62, [(0, WHITE), (.3, WHITE), (.55, CYAN), (.85, BLUE), (1, VIOLET)], .45, .72, 7)
    beam('SP_BeamRefract', S, 40, .14, .5, [(0, WHITE), (.35, LAVENDER), (.75, VIOLET), (1, DEEP)], .2, .7, 11)

    r, th = radial(128)
    # Charge: a contracting ring of motes around a warming core.
    ring = np.exp(-((r - .62) / .07) ** 2) * (.55 + .45 * np.cos(th * 9) ** 2)
    core = np.exp(-(r / .2) ** 2)
    a = np.clip(ring * .9 + core + .25 * np.exp(-(r / .55) ** 2), 0, 1)
    save('SP_ChargeOrb', mix([(0, WHITE), (.4, CYAN), (1, VIOLET)], r / .8), a, .4)
    # Muzzle flare: six long rays + four short ones (echoes the six-fold pedestal), white-gold centre.
    rays = np.maximum(np.abs(np.cos(th * 3)) ** 60, .5 * np.abs(np.cos(th * 2 + math.pi / 4)) ** 40)
    a = np.clip(np.exp(-(r / .16) ** 2) + rays * np.exp(-(r / .85) ** 1.4) + .35 * np.exp(-(r / .4) ** 2), 0, 1)
    save('SP_MuzzleFlare', mix([(0, WHITE), (.25, ICE), (.55, CYAN), (1, BLUE)], r), a, .3)
    # Impact: burning solar contact, ragged corona.
    rng = np.random.default_rng(13); jag = sum(np.cos(th * k + rng.uniform(0, 6.28)) / k for k in range(3, 14, 2))
    corona = np.exp(-(np.maximum(0, r - .28 - .07 * jag) / .2) ** 2)
    a = np.clip(np.exp(-(r / .22) ** 2) + .8 * corona * (r < .95), 0, 1)
    save('SP_ImpactFlare', mix([(0, WHITE), (.3, ICE), (.65, BLUE), (1, VIOLET)], r / .9), a, .5)
    # Sear embers: scattered orange sparks on a faint ring (armor sear contact).
    a = np.zeros_like(r); rgb = np.zeros(r.shape + (3,))
    yy, xx = np.mgrid[0:128, 0:128]
    for _ in range(26):
        ang = rng.uniform(0, 6.28); rad = rng.uniform(.25, .8); size = rng.uniform(1.6, 3.4)
        cx, cy = 64 + math.cos(ang) * rad * 60, 64 + math.sin(ang) * rad * 60
        spark = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * size ** 2)); a = np.maximum(a, spark)
    a = np.clip(a + .25 * np.exp(-((r - .5) / .18) ** 2), 0, 1)
    save('SP_SearEmbers', mix([(0, WHITE), (.4, GOLD), (1, AMBER)], 1 - a), a, .2)
    # Dissipate: expanding thin ring breaking into prismatic motes (beam termination, upgrade, sell).
    a = np.exp(-((r - .7) / .05) ** 2) * (.35 + .65 * np.abs(np.cos(th * 12)) ** 3) + .3 * np.exp(-((r - .7) / .2) ** 2)
    save('SP_Dissipate', mix([(0, WHITE), (.5, CYAN), (1, VIOLET)], (np.cos(th * 3) + 1) / 2), np.clip(a, 0, 1), .3)
    print('Solar Prism VFX written to', OUT.relative_to(ROOT).as_posix())


if __name__ == '__main__':
    main()
