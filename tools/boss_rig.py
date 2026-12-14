"""Fine drawing canvas for the five bosses (user, 2026-12-14: bosses cooler and less pixelated than the characters, but still
clearly pixel art). Poses and armour are laid out in character pixels (one unit = one Warden pixel), and every primitive is
rasterised at K = 2, so a boss pixel is half a Warden pixel. Edges stay hard: no anti-aliasing, no blur, a fixed light from the
upper left, stepped shading. Used by tools/jack_pixel_art.py and tools/boss_pixel_art.py.
"""
import math
import numpy as np
from PIL import Image, ImageDraw

K = 2
_N = [.1, -.6, .7, -.2, .5, -.8, .3, .8, -.5, 0, .6, -.3, -.7, .4]          # fixed jitter, so cracks never crawl


def tone(c, f): return tuple(max(0, min(255, int(round(v * f + (f - 1) * 26)))) for v in c)
def blend(a, b, t): return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


class FineRig:
    """API of build-prologue-art.Canvas + jack Rig. px = colour, glow = pixels that burn (painting over one puts it out)."""
    def __init__(self, w, h):
        self.w, self.h = w, h; self.px = np.zeros((h * K, w * K, 4), np.uint8); self.gl = np.zeros_like(self.px); self._im = None
        self.yy, self.xx = np.mgrid[0:h * K, 0:w * K].astype(np.float32)

    def _paint(self, m, c, burn=False):
        self.px[m] = (*c, 255); self.gl[m] = (*c, 255) if burn else (0, 0, 0, 0)

    def dot(self, X, Y, c, burn=False):                                   # one fine pixel
        X, Y = int(X), int(Y)
        if 0 <= X < self.w * K and 0 <= Y < self.h * K: self.px[Y, X] = (*c, 255); self.gl[Y, X] = (*c, 255) if burn else (0, 0, 0, 0)

    def _block(self, x, y, c, burn):
        if c is None: return
        X, Y = math.floor((x + .25) * K), math.floor((y + .25) * K)
        for j in range(K):
            for i in range(K): self.dot(X + i, Y + j, c, burn)

    def set(self, x, y, c): self._block(x, y, c, False)
    def burn(self, x, y, c): self._block(x, y, c, True)
    def empty(self, x, y): return not self.px[int(y * K), int(x * K), 3]

    def mask(self, pts):
        im = Image.new('1', (self.w * K, self.h * K)); ImageDraw.Draw(im).polygon([(round(x * K + .5), round(y * K + .5)) for x, y in pts], fill=1, outline=1); return np.array(im)

    def shade(self, m, c, burn=False, flat=False):
        """Fill a mask with stepped light: bright upper-left rim, dark lower-right rim, gentle bands between."""
        n = int(m.sum())
        if not n: return
        if burn or flat or n < 26 or max(c) < 30: self._paint(m, c, burn); return
        ys, xs = np.nonzero(m); cx, cy = xs.mean(), ys.mean(); r = max(3., math.hypot(xs.std(), ys.std()) * 1.9)
        v = -((self.xx - cx) * .55 + (self.yy - cy) * .83) / r; lv = np.clip(np.round(v * 2.2), -2, 2)
        for k in range(-2, 3): self._paint(m & (lv == k), tone(c, 1 + .115 * k))
        pad = np.pad(m, 1); inner = pad[1:-1, 1:-1]
        lit = inner & ~(pad[:-2, 1:-1] & pad[1:-1, :-2]); dark = inner & ~(pad[2:, 1:-1] & pad[1:-1, 2:])
        self._paint(dark & ~lit, tone(c, .62)); self._paint(lit, tone(c, 1.42))

    def poly(self, pts, c, flat=False): self.shade(self.mask(pts), c, flat=flat)
    def rect(self, x0, y0, x1, y1, c): self.poly([(x0, y0), (x1 + .5, y0), (x1 + .5, y1 + .5), (x0, y1 + .5)], c, flat=(y1 - y0) < 2)

    def ellipse(self, cx, cy, rx, ry, c, shade=None, light=None, flat=False):
        dx, dy = (self.xx - cx * K - .5) / (rx * K + .3), (self.yy - cy * K - .5) / (ry * K + .3); d = dx * dx + dy * dy; m = d <= 1
        if flat: self._paint(m, c); return
        shade, light = shade or tone(c, .7), light or tone(c, 1.3); z = np.sqrt(np.clip(1 - d, 0, 1)); l = -dx * .5 - dy * .64 + z * .58
        ramp = [(-9, tone(shade, .8)), (-.12, shade), (.16, blend(shade, c, .55)), (.4, c), (.68, blend(c, light, .5)), (.86, light)]
        if rx * ry > 8: ramp.append((.975, tone(light, 1.25)))
        for t, col in ramp: self._paint(m & (l > t), col)

    def line(self, a, b, c, w=1, burn=False):
        """w = 1 is a fine line with a half-tone edge; wider lines are shaded bars."""
        if w > 1:
            d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; nx, ny = -(b[1] - a[1]) / d * w / 2, (b[0] - a[0]) / d * w / 2
            q = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]; self.shade(self.mask(q), c, burn); return
        n = max(1, int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * K)); bright = sum(c) > 250
        P = [(math.floor((a[0] + (b[0] - a[0]) * i / n + .25) * K), math.floor((a[1] + (b[1] - a[1]) * i / n + .25) * K)) for i in range(n + 1)]
        steep = abs(b[1] - a[1]) > abs(b[0] - a[0])
        if burn or not bright:
            for X, Y in P: self.dot(X + (1 if steep else 0), Y + (0 if steep else 1), c if burn else tone(c, 1.12), burn)
        for X, Y in P: self.dot(X, Y, c, burn)

    def taper(self, a, b, r0, r1, c, lit, dark):
        """Plated limb: a tapered capsule with round shading."""
        ax, ay, bx, by = a[0] * K + .5, a[1] * K + .5, b[0] * K + .5, b[1] * K + .5; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy or 1
        t = np.clip(((self.xx - ax) * dx + (self.yy - ay) * dy) / L, 0, 1); ox, oy = self.xx - ax - dx * t, self.yy - ay - dy * t; r = (r0 + (r1 - r0) * t) * K + .6
        d = np.hypot(ox, oy) / r; m = d <= 1; l = -(ox * .62 + oy * .5) / r + np.sqrt(np.clip(1 - d * d, 0, 1)) * .55
        for th, col in ((-9, tone(dark, .85)), (-.05, dark), (.2, blend(dark, c, .6)), (.42, c), (.68, blend(c, lit, .6)), (.86, lit)): self._paint(m & (l > th), col)

    def vein(self, pts, phase, heat, ramp):
        """Glowing fracture: a jagged one-pixel core with a dimmer edge; a hot bead travels along it each loop."""
        path = []
        for s, (a, b) in enumerate(zip(pts, pts[1:])):
            n = max(1, int(round(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * K))); d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
            for i in range(n):
                o = _N[(i // 2 + s * 5) % 14] * (.9 if 0 < i < n - 1 else 0); path.append((a[0] * K + (b[0] - a[0]) * K * i / n + nx * o + .5, a[1] * K + (b[1] - a[1]) * K * i / n + ny * o + .5))
        path.append((pts[-1][0] * K + .5, pts[-1][1] * K + .5)); L = max(12, len(path)); lv = []
        for i in range(len(path)):
            d = abs(((i / L - phase + .5) % 1) - .5) * 2; lv.append(1.5 + (1 - d) * 1.7 + heat * 1.5 - (.7 if i < 2 or i > len(path) - 3 else 0))
        pick = lambda v: ramp[max(0, min(len(ramp) - 1, int(v)))]
        for i, ((X, Y), v) in enumerate(zip(path, lv)):
            if 2 < i < len(path) - 2: self.dot(X + 1, Y, pick(v - 1.8), True); (i % 3 == 0) and self.dot(X, Y + 1, pick(v - 2), True)
        for (X, Y), v in zip(path, lv): self.dot(X, Y, pick(v), True)

    def outline(self, color):
        a = np.pad(self.px[..., 3] > 0, 1); near = a[:-2, 1:-1] | a[2:, 1:-1] | a[1:-1, :-2] | a[1:-1, 2:]; self._paint(~a[1:-1, 1:-1] & near, color)

    def cut_below(self, y): self.px[int(y * K):] = 0; self.gl[int(y * K):] = 0

    def _img(self, arr, scale): im = Image.fromarray(arr, 'RGBA'); return im if scale == K else im.resize((self.w * scale, self.h * scale), Image.NEAREST)
    def image(self, scale): return self._img(self.px, scale)
    def glow_image(self, scale): return self._img(self.gl, scale)

    def flipped(self):
        m = FineRig(self.w, self.h); m.px = self.px[:, ::-1].copy(); m.gl = self.gl[:, ::-1].copy(); return m
