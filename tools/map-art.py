"""Painted chapter map art, generated as layered SVG and rasterised to PNG.

Every level gets: a terrain+road painting (opaque, surface sized) and an emissive
glow layer (pulsed at runtime). Chapters own their ground tile and prop sprites.
Pure standard library; rasterisation is done by tools/render-svg.py.
"""
import math, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIGHT = (-0.62, -0.78)  # light comes from the upper left, matching tower art

# ----------------------------------------------------------------------------- kits
# ground: (base, light, dark)  road.stone: paver colours  curb: (dark, mid, light)
KITS = {
    'emberfall': dict(
        name='Emberfall Expanse', ground=('#43262a', '#6a3a32', '#1a0c10'), reliefFreq=.018, relief=3.2, mul=.3, over=.9,
        plates=True, plateColor='#0d0607', plateGlow='#ff5a14', pools='#ff6a1f',
        road=dict(style='basalt', cell=30, across=2, stone=('#6e5a54', '#7c665e', '#5f4c47', '#87716a'), bed='#2a0e06',
                  seam='#ff8a3a', seamChance=.85, curb=('#140c0e', '#3a2a2c', '#6b5150'), rim='#ff7a2e'),
        edge=('#2a1c1e', '#4a3434', '#6e5552'), glow='#ff6a1f', accent='#ffb35c'),
    'tidelands': dict(
        name='Abyssal Tidelands', ground=('#114258', '#1e6a7e', '#06202e'), reliefFreq=.012, relief=2.2,
        plates=False, sand='#2d7a86', pools='#38f0ff',
        road=dict(style='sandstone', cell=30, across=2, stone=('#e3d6b6', '#d6c7a3', '#eee4cb', '#cbbb96'), bed='#4c8d8c',
                  seam='#5ff7f0', seamChance=.25, curb=('#0b2c3a', '#1f5d6e', '#58a9b4'), rim='#9ffaff'),
        edge=('#0a3040', '#1b5868', '#4a98a4'), glow='#38f0ff', accent='#ff7eb6'),
    'verdant': dict(
        name='Verdant Aethergrove', ground=('#2f5a24', '#4c8a34', '#163010'), reliefFreq=.02, relief=2.0,
        plates=False, pools='#9dff6a',
        road=dict(style='flagstone', cell=34, across=2, stone=('#aaa391', '#b8b19e', '#9a937f', '#c4bca7'), bed='#3a2e1c',
                  seam='#c8ff7a', seamChance=0, curb=('#2a2014', '#4e3c24', '#7a6440'), rim='#b7ff7a'),
        edge=('#3c3a30', '#5d5a4c', '#8a8672'), glow='#c8ff7a', accent='#ff8fd0'),
    'frostvoid': dict(
        name='Frostvoid Wastes', ground=('#d2e2f0', '#f4f9fd', '#9fb6cc'), reliefFreq=.016, relief=2.2, mul=.08, over=.55,
        plates=True, plateColor='#7f9cba', plateGlow='#bff4ff', pools='#9ff3ff',
        road=dict(style='iceblock', cell=30, across=2, stone=('#4f7ea8', '#5d8db6', '#46729a', '#6a9cc2'), bed='#1e3550',
                  seam='#c8fbff', seamChance=.35, curb=('#2c4664', '#5c7ea0', '#f4faff'), rim='#d8fbff'),
        edge=('#5d7a98', '#9cb6cc', '#f4f9fd'), glow='#aff6ff', accent='#c7a6ff'),
    'nexus': dict(
        name='Celestial Nexus', ground=('#231c4a', '#3a2d72', '#0d0a24'), reliefFreq=.014, relief=2.4,
        plates=True, plateColor='#0b0820', plateGlow='#9a6bff', pools='#b98cff',
        road=dict(style='marble', cell=36, across=1, stone=('#efe9f6', '#f6f2fb', '#e2daef', '#fbf9ff'), bed='#b8913c',
                  seam='#ffd36b', seamChance=0, curb=('#1a1438', '#3c3270', '#f2c45a'), rim='#ffe08a'),
        edge=('#1c1640', '#342a66', '#5c4e9a'), glow='#b98cff', accent='#f2c45a'),
}

# ----------------------------------------------------------------------------- helpers

def f(v):
    return f'{v:.1f}'


def pathd(points, close=False):
    return 'M' + ' L'.join(f'{f(x)} {f(y)}' for x, y in points) + ('Z' if close else '')


def resample(points, step):
    """Even arc-length resampling with tangents and normals."""
    cum = [0.0]
    for a, b in zip(points, points[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    total = cum[-1]
    n = max(2, int(total // step))
    out, j = [], 0
    for k in range(n + 1):
        s = total * k / n
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        a, b = points[j], points[j + 1]
        seg = max(1e-9, cum[j + 1] - cum[j]); t = (s - cum[j]) / seg
        out.append(((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), s))
    res = []
    for i, (p, s) in enumerate(out):
        q0 = out[max(0, i - 1)][0]; q1 = out[min(len(out) - 1, i + 1)][0]
        dx, dy = q1[0] - q0[0], q1[1] - q0[1]; d = math.hypot(dx, dy) or 1
        res.append(dict(p=p, s=s, t=(dx / d, dy / d), n=(-dy / d, dx / d)))
    return res, total


def at(row, off):
    return (row['p'][0] + row['n'][0] * off, row['p'][1] + row['n'][1] * off)


def shrink(pts, amount):
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    out = []
    for x, y in pts:
        dx, dy = cx - x, cy - y; d = math.hypot(dx, dy) or 1
        k = min(amount, d * .45) / d
        out.append((x + dx * k, y + dy * k))
    return out


def rounded(pts, r):
    n = len(pts); d = ''
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        ab = math.dist(a, b) or 1; bc = math.dist(b, c) or 1
        k1 = min(r, ab / 2) / ab; k2 = min(r, bc / 2) / bc
        p1 = (b[0] + (a[0] - b[0]) * k1, b[1] + (a[1] - b[1]) * k1)
        p2 = (b[0] + (c[0] - b[0]) * k2, b[1] + (c[1] - b[1]) * k2)
        d += ('M' if i == 0 else 'L') + f'{f(p1[0])} {f(p1[1])} Q{f(b[0])} {f(b[1])} {f(p2[0])} {f(p2[1])}'
    return d + 'Z'


def shade(c, k):
    """k<0 darkens toward black, k>0 lightens toward white."""
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    v = [x + (255 - x) * k if k > 0 else x * (1 + k) for x in v]
    return '#' + ''.join(f'{max(0, min(255, round(x))):02x}' for x in v)


def jitter(c, rng, a=.07):
    return shade(c, rng.uniform(-a, a))


def lit_edges(q, width=1.3, hi=.42, lo=.5):
    """Chisel highlight on edges facing the light, shadow on edges facing away."""
    cx = sum(p[0] for p in q) / len(q); cy = sum(p[1] for p in q) / len(q)
    hs, ls = [], []
    for a, b in zip(q, q[1:] + q[:1]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        nx, ny = mx - cx, my - cy; d = math.hypot(nx, ny) or 1
        dot = (nx * LIGHT[0] + ny * LIGHT[1]) / d
        seg = f'M{f(a[0])} {f(a[1])} L{f(b[0])} {f(b[1])}'
        if dot > .25: hs.append(seg)
        elif dot < -.25: ls.append(seg)
    out = ''
    if hs: out += f'<path d="{" ".join(hs)}" stroke="#fff" stroke-opacity="{hi}" stroke-width="{width}" fill="none" stroke-linecap="round"/>'
    if ls: out += f'<path d="{" ".join(ls)}" stroke="#000" stroke-opacity="{lo}" stroke-width="{width}" fill="none" stroke-linecap="round"/>'
    return out


def near_route(p, route, dist):
    return any(math.dist(p, q) < dist for q in route)


def free_spot(rng, route, avoid, area, clearance, tries=80):
    l, t, r, b = area
    for _ in range(tries):
        x, y = rng.uniform(l, r), rng.uniform(t, b)
        if near_route((x, y), route, clearance): continue
        if any(math.dist((x, y), (ax, ay)) < ar for ax, ay, ar in avoid): continue
        return x, y
    return None


def rock(x, y, r, rng, base, sides=None, squash=.72):
    """A shaded boulder: body, lit facets, rim shadow."""
    n = sides or rng.randint(6, 9)
    pts = [(x + math.cos(a) * r * rng.uniform(.78, 1.08), y + math.sin(a) * r * squash * rng.uniform(.8, 1.1)) for a in [k * 2 * math.pi / n + rng.uniform(-.2, .2) for k in range(n)]]
    top = [(px + (x - px) * .35 + LIGHT[0] * r * .12, py + (y - py) * .35 + LIGHT[1] * r * .12) for px, py in pts]
    return (f'<ellipse cx="{f(x+r*.18)}" cy="{f(y+r*.42)}" rx="{f(r*1.05)}" ry="{f(r*.42)}" fill="#000" opacity=".38"/>'
            f'<path d="{rounded(pts, r*.22)}" fill="{shade(base,-.18)}"/>'
            f'<path d="{rounded(top, r*.2)}" fill="{base}"/>'
            f'<path d="{rounded([(a+LIGHT[0]*r*.18,b+LIGHT[1]*r*.18) for a,b in shrink(top, r*.25)], r*.15)}" fill="{shade(base,.18)}" opacity=".8"/>'
            + lit_edges(pts, 1.2, .25, .45))


# ----------------------------------------------------------------------------- defs

def defs(kit, seed):
    K = KITS[kit]
    return f'''<defs>
<filter id="relief" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
 <feTurbulence type="fractalNoise" baseFrequency="{K['reliefFreq']}" numOctaves="6" seed="{seed}" result="n"/>
 <feDiffuseLighting in="n" surfaceScale="{K['relief']}" lighting-color="#ffffff" result="l"><feDistantLight azimuth="228" elevation="35"/></feDiffuseLighting>
</filter>
<filter id="fine" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
 <feTurbulence type="fractalNoise" baseFrequency=".11" numOctaves="3" seed="{seed+5}" result="n"/>
 <feDiffuseLighting in="n" surfaceScale="1.6" lighting-color="#ffffff"><feDistantLight azimuth="228" elevation="48"/></feDiffuseLighting>
</filter>
<filter id="blots" x="0" y="0" width="100%" height="100%">
 <feTurbulence type="fractalNoise" baseFrequency=".004" numOctaves="3" seed="{seed+7}"/>
 <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  2.2 0 0 0 -.85"/>
</filter>
<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="8"/></filter>
<filter id="soft2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.5"/></filter>
<filter id="soft1" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1.1"/></filter>
<filter id="glowf" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<radialGradient id="vignette" cx=".5" cy=".5" r=".72"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".5"/></radialGradient>
<linearGradient id="sun" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".12"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".22"/></linearGradient>
<radialGradient id="pool"><stop offset="0" stop-color="{K['pools']}" stop-opacity=".55"/><stop offset="1" stop-color="{K['pools']}" stop-opacity="0"/></radialGradient>
</defs>'''


# ----------------------------------------------------------------------------- terrain

def terrain(kit, rng, surface, route, avoid):
    K = KITS[kit]; g0, g1, g2 = K['ground']; l, t, r, b = surface; W, H = r - l, b - t
    out = [f'<rect x="{l}" y="{t}" width="{W}" height="{H}" fill="{g0}"/>']
    out.append(f'<rect x="{l}" y="{t}" width="{W}" height="{H}" fill="{g1}" filter="url(#blots)" opacity=".7"/>')
    out.append(f'<g transform="translate(613 389)"><rect x="{l-613}" y="{t-389}" width="{W}" height="{H}" fill="{g2}" filter="url(#blots)" opacity=".55"/></g>')
    # Embossed relief: overlay keeps colour, multiply deepens crevices.
    out.append(f'<rect x="{l}" y="{t}" width="{W}" height="{H}" filter="url(#relief)" style="mix-blend-mode:overlay" opacity="{K.get("over",.95)}"/>')
    out.append(f'<rect x="{l}" y="{t}" width="{W}" height="{H}" filter="url(#relief)" style="mix-blend-mode:multiply" opacity="{K.get("mul",.35)}"/>')
    out.append(f'<rect x="{l}" y="{t}" width="{W}" height="{H}" filter="url(#fine)" style="mix-blend-mode:soft-light" opacity=".7"/>')
    if K.get('plates'):
        out.append(plates(kit, rng, surface, route))
    out.append(dressing(kit, rng, surface, route, avoid))
    out.append(border_band(kit, rng, surface))
    return ''.join(out)


def plates(kit, rng, surface, route):
    """Cracked plate network (basalt / ice floes / void stone) with emissive fissures."""
    K = KITS[kit]; l, t, r, b = surface; s = 96
    cols = int((r - l) / s) + 2; rows = int((b - t) / s) + 2
    P = [[(l + i * s + rng.uniform(-30, 30), t + j * s + rng.uniform(-30, 30)) for i in range(cols)] for j in range(rows)]
    dark, lines = [], []
    for j in range(rows - 1):
        for i in range(cols - 1):
            for a, c in ((P[j][i], P[j][i + 1]), (P[j][i], P[j + 1][i])):
                mid = ((a[0] + c[0]) / 2 + rng.uniform(-9, 9), (a[1] + c[1]) / 2 + rng.uniform(-9, 9))
                seg = [a, mid, c]
                if any(near_route(p, route, 40) for p in seg): continue
                dpath = pathd(seg)
                dark.append(dpath)
                if rng.random() < .22: lines.append(dpath)
    out = f'<path d="{" ".join(dark)}" stroke="{K["plateColor"]}" stroke-width="3.4" fill="none" stroke-linejoin="round" opacity=".7"/>'
    out += f'<path d="{" ".join(dark)}" stroke="#fff" stroke-width="1" fill="none" opacity=".08" transform="translate(1.6 1.6)"/>'
    if lines:
        out += f'<path d="{" ".join(lines)}" stroke="{K["plateGlow"]}" stroke-width="1.3" fill="none" opacity=".75"/>'
    return out


def dressing(kit, rng, surface, route, avoid):
    """Small non-blocking ground dressing in the buildable field."""
    K = KITS[kit]; l, t, r, b = surface; parts = []
    area = (l + 30, t + 30, r - 30, b - 30)
    def spots(n, clear):
        for _ in range(n):
            s = free_spot(rng, route, avoid, area, clear)
            if s: yield s
    # Light pools: soft coloured light that lifts the field (no hazard shapes).
    for x, y in spots(7, 90):
        parts.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rng.uniform(80,150))}" fill="url(#pool)" style="mix-blend-mode:screen" opacity=".55"/>')
    if kit == 'emberfall':
        for x, y in spots(60, 42):
            parts.append(rock(x, y, rng.uniform(3, 7), rng, jitter('#5a4442', rng, .15)))
        for x, y in spots(18, 50):  # ember vents (tiny, decorative)
            parts.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="4" fill="#1a0c08"/><circle cx="{f(x)}" cy="{f(y)}" r="2" fill="#ff8a3a"/>')
    elif kit == 'tidelands':
        for x, y in spots(46, 46):  # sand ripples
            w = rng.uniform(30, 70)
            parts.append(f'<path d="M{f(x-w/2)} {f(y)} q{f(w/4)} -6 {f(w/2)} 0 t{f(w/2)} 0" fill="none" stroke="#7fd0d6" stroke-width="1.8" opacity=".35"/>')
        for x, y in spots(40, 44):
            if rng.random() < .5:
                c = rng.choice(['#ff8fb8', '#ffb07a', '#f6e2c0'])
                parts.append(f'<path d="M{f(x)} {f(y)} l-6 -9 q6 -6 12 0 Z" fill="{c}" stroke="#5a3040" stroke-width=".8"/><path d="M{f(x)} {f(y)} l-2 -9 M{f(x)} {f(y)} l2 -9" stroke="#5a3040" stroke-width=".6"/>')
            else:
                c = rng.choice(['#ff6fa8', '#c17bff', '#ff9d6e', '#5ff7f0'])
                parts.append(''.join(f'<path d="M{f(x)} {f(y)} q{f(rng.uniform(-8,8))} -6 {f(rng.uniform(-11,11))} {f(-rng.uniform(10,18))}" stroke="{c}" stroke-width="2.6" fill="none" stroke-linecap="round"/>' for _ in range(5)))
        for x, y in spots(30, 44):
            parts.append(rock(x, y, rng.uniform(3, 6), rng, jitter('#2e6070', rng, .15)))
    elif kit == 'verdant':
        for x, y in spots(220, 38):
            c = rng.choice(['#5e9c3c', '#6aae44', '#7cc04f', '#4f8a35'])
            parts.append(''.join(f'<path d="M{f(x+i*2-4)} {f(y)} q{f(rng.uniform(-3,3))} -6 {f(rng.uniform(-6,6))} {f(-rng.uniform(8,15))}" stroke="{c}" stroke-width="1.7" fill="none" stroke-linecap="round"/>' for i in range(5)))
        for x, y in spots(70, 42):
            c = rng.choice(['#ff8fd0', '#ffd36e', '#b98cff', '#ffffff', '#7ff6ff'])
            parts.append(''.join(f'<circle cx="{f(x+math.cos(a)*3)}" cy="{f(y+math.sin(a)*3)}" r="2.4" fill="{c}"/>' for a in (0, 1.26, 2.51, 3.77, 5.03)) + f'<circle cx="{f(x)}" cy="{f(y)}" r="1.6" fill="#ffe08a"/>')
        for x, y in spots(22, 46):
            parts.append(rock(x, y, rng.uniform(4, 8), rng, jitter('#7d7a68', rng, .12)))
    elif kit == 'frostvoid':
        for x, y in spots(46, 44):
            w = rng.uniform(40, 90)
            parts.append(f'<path d="M{f(x-w/2)} {f(y)} q{f(w/2)} -{f(w*.18)} {f(w)} 0 q-{f(w/2)} {f(w*.08)} -{f(w)} 0Z" fill="#ffffff" opacity=".7"/><path d="M{f(x-w/2)} {f(y+1.5)} q{f(w/2)} {f(w*.08)} {f(w)} 0" stroke="#7d97b4" stroke-width="1.5" fill="none" opacity=".55"/>')
        for x, y in spots(34, 44):
            h = rng.uniform(8, 16)
            parts.append(f'<path d="M{f(x)} {f(y-h)} l5 {f(h*.7)} -5 {f(h*.3)} -5 {f(-h*.3)}Z" fill="#c9f2ff" stroke="#5e8fb5" stroke-width=".8"/><path d="M{f(x)} {f(y-h)} v{f(h)}" stroke="#ffffff" stroke-width=".7" opacity=".8"/>')
    elif kit == 'nexus':
        for x, y in spots(110, 38):
            rr = rng.uniform(.8, 2.3)
            parts.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rr)}" fill="#efe4ff" opacity="{rng.uniform(.4,.95):.2f}"/>')
        for x, y in spots(14, 70):
            pts = [(x + rng.uniform(-34, 34), y + rng.uniform(-22, 22)) for _ in range(4)]
            parts.append(f'<path d="{pathd(pts)}" stroke="#b98cff" stroke-width=".9" fill="none" opacity=".55"/>' + ''.join(f'<circle cx="{f(a)}" cy="{f(c)}" r="1.9" fill="#f2c45a"/>' for a, c in pts))
        for x, y in spots(20, 46):
            parts.append(rock(x, y, rng.uniform(4, 7), rng, jitter('#3c3270', rng, .15)))
    return ''.join(parts)


def border_band(kit, rng, surface):
    """Dense rock dressing hugging the surface border, where no footprint fits anyway."""
    K = KITS[kit]; l, t, r, b = surface; parts = []
    per = 2 * ((r - l) + (b - t)); n = int(per / 26)
    for k in range(n):
        s = per * k / n + rng.uniform(-8, 8)
        if s < r - l: x, y = l + s, t
        elif s < (r - l) + (b - t): x, y = r, t + s - (r - l)
        elif s < 2 * (r - l) + (b - t): x, y = r - (s - (r - l) - (b - t)), b
        else: x, y = l, b - (s - 2 * (r - l) - (b - t))
        inset = rng.uniform(4, 22)
        x = min(max(x, l + inset), r - inset); y = min(max(y, t + inset), b - inset)
        parts.append(rock(x, y, rng.uniform(8, 17), rng, jitter(rng.choice(K['edge']), rng, .1)))
    return ''.join(parts)


# ----------------------------------------------------------------------------- road

def road(kit, rng, d, points, width, glow, edge_glow):
    K = KITS[kit]; R = K['road']; hw = width / 2; floor = width - 14
    out = []
    out.append(f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".6" stroke-width="{width+26}" stroke-linejoin="round" stroke-linecap="round" filter="url(#soft)"/>')
    out.append(f'<path d="{d}" fill="none" stroke="{R["curb"][0]}" stroke-width="{width+4}" stroke-linejoin="round" stroke-linecap="round"/>')
    out.append(f'<path d="{d}" fill="none" stroke="{R["bed"]}" stroke-width="{floor+1}" stroke-linejoin="round" stroke-linecap="round"/>')
    stones, seams = lay_stones(kit, rng, points, floor / 2)
    out.append(stones)
    if seams: out.append(f'<g opacity=".85">{seams}</g>')
    out.append(f'<g style="mix-blend-mode:soft-light" opacity=".8"><mask id="floorMask"><path d="{d}" fill="none" stroke="#fff" stroke-width="{floor}" stroke-linejoin="round" stroke-linecap="round"/></mask><rect x="0" y="0" width="2000" height="1200" filter="url(#fine)" mask="url(#floorMask)"/></g>')
    out.append(curbs(kit, rng, points, floor / 2, hw + 2))
    out.append(edge_dress(kit, rng, points, hw + 2))
    glow.append(seams)
    # Emissive rim just outside the curb, pulsed with the glow layer.
    edge_glow.append(f'<path d="{d}" fill="none" stroke="{R["rim"]}" stroke-width="{width+5}" stroke-linejoin="round" stroke-linecap="round" opacity=".55"/><path d="{d}" fill="none" stroke="#000" stroke-width="{width+1}" stroke-linejoin="round" stroke-linecap="round"/>')
    return ''.join(out)


def lay_stones(kit, rng, points, hf):
    K = KITS[kit]; R = K['road']; style = R['style']
    rows, total = resample(points, R['cell'] / 3)
    step = 3
    parts, seams = [], []
    i = 0; bond = 0
    while i < len(rows) - 1:
        if style == 'marble': span = 3
        elif style == 'flagstone': span = rng.choice([2, 3, 3, 4])
        else: span = rng.choice([2, 3, 3, 4])
        j = min(len(rows) - 1, i + span)
        if len(rows) - 1 - j < 2: j = len(rows) - 1
        across = R['across']
        cuts = [-hf]
        for k in range(1, across):
            cuts.append(-hf + 2 * hf * k / across + (hf / across) * (.45 if bond % 2 else -.45) + rng.uniform(-2.5, 2.5))
        cuts.append(hf)
        for c0, c1 in zip(cuts, cuts[1:]):
            # Edge of the stone follows the curve through intermediate rows.
            side_a = [at(rows[m], c0) for m in range(i, j + 1)]
            side_b = [at(rows[m], c1) for m in range(j, i - 1, -1)]
            quad = side_a + side_b
            gap = {'flagstone': 2.6, 'marble': 1.0, 'sandstone': 1.8}.get(style, 1.7)
            q = shrink(quad, gap)
            col = jitter(rng.choice(R['stone']), rng, .06)
            rr = {'flagstone': 6, 'sandstone': 3.5, 'basalt': 3, 'iceblock': 2, 'marble': 1.2}[style]
            if style in ('flagstone', 'sandstone'):
                q = [(x + rng.uniform(-1, 1), y + rng.uniform(-1, 1)) for x, y in q]
            parts.append(f'<path d="{rounded(q, rr)}" fill="{col}"/>')
            # Soft top-left sheen inside each stone.
            sheen = [(x + LIGHT[0] * 2.2, y + LIGHT[1] * 2.2) for x, y in shrink(q, 4)]
            parts.append(f'<path d="{rounded(sheen, rr)}" fill="{shade(col,.12)}" opacity=".55"/>')
            corners = [quad[0], quad[len(side_a) - 1], quad[len(side_a)], quad[-1]]
            parts.append(lit_edges(shrink(corners, gap + .6), 1.4, .45, .55))
            cx = sum(p[0] for p in corners) / 4; cy = sum(p[1] for p in corners) / 4
            if style == 'flagstone' and rng.random() < .35:
                parts.append(f'<ellipse cx="{f(cx+rng.uniform(-5,5))}" cy="{f(cy+rng.uniform(-4,4))}" rx="{f(rng.uniform(4,9))}" ry="{f(rng.uniform(3,6))}" fill="#6f9e3e" opacity=".75"/><ellipse cx="{f(cx+rng.uniform(-5,5))}" cy="{f(cy+rng.uniform(-4,4))}" rx="{f(rng.uniform(2,4))}" ry="{f(rng.uniform(2,3))}" fill="#9ccc5a" opacity=".7"/>')
            if style == 'sandstone' and rng.random() < .12:
                parts.append(f'<path d="M{f(cx-4)} {f(cy+2)} q4 -9 8 0Z" fill="#f6dcc6" stroke="#b78f7a" stroke-width=".6"/>')
            if style == 'iceblock':
                if rng.random() < .45:
                    parts.append(f'<path d="M{f(cx-6)} {f(cy-3)} l4 3 3 -4 5 5" stroke="#e8fbff" stroke-width=".9" fill="none" opacity=".75"/>')
                parts.append(f'<path d="{rounded(shrink(corners,6),2)}" fill="#cfefff" opacity=".18"/>')
            if style == 'basalt' and rng.random() < .25:
                parts.append(f'<path d="M{f(cx-5)} {f(cy-2)} l3 2 4 -1 3 3" stroke="#3c2a26" stroke-width="1" fill="none" opacity=".7"/>')
        # Seams between stone rows.
        b = rows[j]
        if R['seamChance'] and rng.random() < R['seamChance']:
            p0, p1 = at(b, -hf + 3), at(b, hf - 3)
            seams.append(f'<path d="M{f(p0[0])} {f(p0[1])} L{f(p1[0])} {f(p1[1])}" stroke="{R["seam"]}" stroke-width="{2.4 if style=="basalt" else 1.6}" stroke-linecap="round"/>')
        if style == 'marble':
            p0, p1 = at(b, -hf + .5), at(b, hf - .5)
            parts.append(f'<path d="M{f(p0[0])} {f(p0[1])} L{f(p1[0])} {f(p1[1])}" stroke="{R["seam"]}" stroke-width="1.8"/>')
            if bond % 4 == 1:
                mid = rows[(i + j) // 2]['p']
                parts.append(star(mid[0], mid[1], 7.5, '#f2c45a', '#fff6d0', rows[(i + j) // 2]['t']))
                seams.append(star(mid[0], mid[1], 8, '#ffe08a', '#ffffff', rows[(i + j) // 2]['t']))
        i = j; bond += 1
    return ''.join(parts), ''.join(seams)


def star(cx, cy, r, fill, core, t=(1, 0)):
    base = math.atan2(t[1], t[0])
    pts = []
    for k in range(8):
        rr = r if k % 2 == 0 else r * .36
        a = base + k * math.pi / 4
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return f'<path d="{pathd(pts, True)}" fill="{fill}" stroke="#7a5a1c" stroke-width=".5"/><circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r*.22)}" fill="{core}"/>'


def curbs(kit, rng, points, inner, outer):
    """Segmented curbstones along both edges, each lit as a raised block."""
    K = KITS[kit]; R = K['road']; c0, c1, c2 = R['curb']
    rows, _ = resample(points, 6)
    parts = []
    for side in (-1, 1):
        i = 0
        while i < len(rows) - 1:
            span = rng.choice([3, 4, 4, 5]) if kit != 'nexus' else 6
            j = min(len(rows) - 1, i + span)
            a = [at(rows[m], side * inner) for m in range(i, j + 1)]
            bb = [at(rows[m], side * outer) for m in range(j, i - 1, -1)]
            q = shrink(a + bb, .9)
            parts.append(f'<path d="{pathd(q, True)}" fill="{jitter(c1, rng, .08)}"/>')
            corners = [a[0], a[-1], bb[0], bb[-1]]
            parts.append(lit_edges(shrink(corners, 1.2), 1.1, .5, .6))
            i = j
    if kit == 'nexus':  # gold inlay trim line on each side
        for side in (-1, 1):
            line = [at(r_, side * (inner + (outer - inner) * .5)) for r_ in rows]
            parts.append(f'<path d="{pathd(line)}" stroke="{c2}" stroke-width="1.6" fill="none"/>')
    return ''.join(parts)


def edge_dress(kit, rng, points, hw):
    """Dressing that hugs the outside of the curb."""
    rows, _ = resample(points, 15); parts = []
    for row in rows[3:-3]:
        for side in (-1, 1):
            if rng.random() > .45: continue
            x, y = at(row, side * (hw + rng.uniform(3, 8)))
            if kit == 'emberfall':
                parts.append(rock(x, y, rng.uniform(2.5, 5), rng, jitter('#4a3634', rng, .15)))
            elif kit == 'tidelands':
                parts.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rng.uniform(1.5,3.5))}" fill="#c8fbff" opacity=".6"/>')
            elif kit == 'verdant':
                c = rng.choice(['#5e9c3c', '#6aae44', '#7cc04f'])
                parts.append(''.join(f'<path d="M{f(x+k*2-3)} {f(y+3)} q{f(rng.uniform(-3,3))} -5 {f(rng.uniform(-5,5))} {f(-rng.uniform(8,13))}" stroke="{c}" stroke-width="1.8" fill="none" stroke-linecap="round"/>' for k in range(4)))
            elif kit == 'frostvoid':
                rr = rng.uniform(4, 9)
                parts.append(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(rr)}" ry="{f(rr*.6)}" fill="#ffffff"/><ellipse cx="{f(x+1)}" cy="{f(y+rr*.35)}" rx="{f(rr*.9)}" ry="{f(rr*.22)}" fill="#8fb0cc" opacity=".45"/>')
            elif kit == 'nexus' and rng.random() < .3:
                parts.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="1.6" fill="#f2c45a"/>')
    return ''.join(parts)


# ----------------------------------------------------------------------------- crossings

def find_crossings(points, width):
    found = []
    for i in range(len(points) - 1):
        a, b = points[i], points[i + 1]
        for j in range(i + 8, len(points) - 1):
            c, d = points[j], points[j + 1]
            den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
            if abs(den) < 1e-9: continue
            t = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
            u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
            if 0 <= t <= 1 and 0 <= u <= 1:
                p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                if all(math.dist(p, q) > width for q in found): found.append(p)
    return found


def bridges(kit, points, width, crossings, glow):
    """Later pass of each crossing re-laid as a raised bridge deck with railings."""
    K = KITS[kit]; R = K['road']; out = []
    rows, _ = resample(points, 4)
    for cx, cy in crossings:
        hits = [k for k, row in enumerate(rows) if math.dist(row['p'], (cx, cy)) < 3]
        if not hits: continue
        k = max(hits); span = rows[max(0, k - 30):k + 31]
        pts = [r_['p'] for r_ in span]; d = pathd(pts)
        rng = random.Random(int(cx * 13 + cy))
        out.append(f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".7" stroke-width="{width+30}" filter="url(#soft)"/>')
        out.append(f'<path d="{d}" fill="none" stroke="{R["curb"][0]}" stroke-width="{width+10}"/>')
        out.append(f'<path d="{d}" fill="none" stroke="{R["bed"]}" stroke-width="{width-13}"/>')
        stones, _ = lay_stones(kit, rng, pts, (width - 14) / 2)
        out.append(stones)
        out.append(curbs(kit, rng, pts, (width - 14) / 2, width / 2 + 2))
        for side in (-1, 1):  # railing posts
            for m in range(0, len(span), 6):
                x, y = at(span[m], side * (width / 2 + 4))
                out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="3.2" fill="{R["curb"][2]}" stroke="{R["curb"][0]}" stroke-width="1.2"/>')
        for row in (span[0], span[-1]):
            a, b = at(row, -width / 2 - 6), at(row, width / 2 + 6)
            out.append(f'<path d="M{f(a[0])} {f(a[1])} L{f(b[0])} {f(b[1])}" stroke="{R["curb"][2]}" stroke-width="5" stroke-linecap="round"/>')
            glow.append(f'<path d="M{f(a[0])} {f(a[1])} L{f(b[0])} {f(b[1])}" stroke="{R["rim"]}" stroke-width="3" stroke-linecap="round"/>')
    return ''.join(out)


# ----------------------------------------------------------------------------- set pieces under props

def pad_art(kit, rng, kind, x, y, rad, glow):
    if kind != 'Landmark':
        return f'<ellipse cx="{f(x)}" cy="{f(y+rad*.3)}" rx="{f(rad*.85)}" ry="{f(rad*.38)}" fill="#000" opacity=".3" filter="url(#soft2)"/>'
    pts = [(x + math.cos(a) * rad * rng.uniform(.88, 1.06), y + math.sin(a) * rad * .8 * rng.uniform(.88, 1.06)) for a in [k * math.pi / 7 for k in range(14)]]
    blob = rounded(pts, rad * .22)
    inner_pts = [(x + (px - x) * .74, y + (py - y) * .74) for px, py in pts]; inner = rounded(inner_pts, rad * .18)
    rim = ''.join(rock(px, py, rad * rng.uniform(.09, .14), rng, jitter(KITS[kit]['edge'][1], rng, .1)) for px, py in pts[::1])
    if kit == 'emberfall':
        glow.append(f'<path d="{inner}" fill="#ff7a2e"/>')
        return f'<path d="{blob}" fill="#120808" filter="url(#soft2)"/><path d="{inner}" fill="#b8340f"/><path d="{rounded(shrink(inner_pts, rad*.18), rad*.14)}" fill="#ff8a2e"/><path d="{rounded(shrink(inner_pts, rad*.36), rad*.1)}" fill="#ffd27a"/>' + rim
    if kit == 'tidelands':
        glow.append(f'<path d="{inner}" fill="#38f0ff" opacity=".55"/>')
        return f'<path d="{blob}" fill="#06222e" filter="url(#soft2)"/><path d="{inner}" fill="#0f6a7e"/><path d="{rounded(shrink(inner_pts, rad*.2), rad*.14)}" fill="#22a6b4"/><path d="{rounded(shrink(inner_pts, rad*.4), rad*.1)}" fill="#7ff6ff" opacity=".55"/>' + rim
    if kit == 'verdant':
        glow.append(f'<path d="{rounded(shrink(inner_pts, rad*.3), rad*.1)}" fill="#9dff6a" opacity=".35"/>')
        return f'<path d="{blob}" fill="#1d3a14" filter="url(#soft2)"/><path d="{inner}" fill="#356c26"/><path d="{rounded(shrink(inner_pts, rad*.25), rad*.12)}" fill="#4f8f36"/>' + rim
    if kit == 'frostvoid':
        glow.append(f'<path d="{inner}" fill="#bff4ff" opacity=".45"/>')
        return f'<path d="{blob}" fill="#5f7d9c" filter="url(#soft2)"/><path d="{inner}" fill="#9fd0ea"/><path d="{rounded(shrink(inner_pts, rad*.22), rad*.12)}" fill="#d8f3ff"/>' + rim
    ring = ''.join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rad*k)}" fill="none" stroke="#f2c45a" stroke-width="{1.6 if k<.9 else 3}" opacity=".85"/>' for k in (.55, .75, .95))
    glow.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rad*.75)}" fill="none" stroke="#b98cff" stroke-width="4"/>')
    return f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rad)}" fill="#0d0a24" filter="url(#soft2)"/><circle cx="{f(x)}" cy="{f(y)}" r="{f(rad*.9)}" fill="#1e1748"/>' + ring


# ----------------------------------------------------------------------------- level composition

def level_svg(kit, level_seed, surface, d, points, width, avoid, pads):
    """Return (map_svg, glow_svg)."""
    rng = random.Random(level_seed)
    l, t, r, b = surface; W, H = r - l, b - t
    glow, edge_glow = [], []
    body = [defs(kit, level_seed % 997)]
    body.append(terrain(kit, rng, surface, points, avoid))
    body.append(''.join(pad_art(kit, rng, *p, glow) for p in pads))
    body.append(road(kit, rng, d, points, width, glow, edge_glow))
    body.append(bridges(kit, points, width, find_crossings(points, width), glow))
    body.append(f'<rect x="{l}" y="{t}" width="{W}" height="{H}" fill="url(#sun)"/>')
    body.append(f'<rect x="{l}" y="{t}" width="{W}" height="{H}" fill="url(#vignette)"/>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="{l} {t} {W} {H}">' + ''.join(body) + '</svg>'
    glow_svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="{l} {t} {W} {H}">'
                f'<defs><filter id="g" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
                f'<filter id="g2"><feGaussianBlur stdDeviation="2"/></filter></defs>'
                f'<g filter="url(#g2)" opacity=".7">' + ''.join(edge_glow) + '</g>'
                f'<g filter="url(#g)">' + ''.join(glow) + '</g></svg>')
    return svg, glow_svg


# ============================================================================ prop sprites
# All prop sprites are 256x256, light from the upper left, mild 3/4 view (top + front face).
PROP_STONE = {
    'emberfall': ('#4a3532', '#2a1a1a', '#7a5a52', '#ff7a2e'),   # top, side, highlight, vein
    'tidelands': ('#3f7f8c', '#1d4752', '#7fc4cc', '#5ff7f0'),
    'verdant':   ('#8c8a76', '#56544a', '#b8b6a0', '#9dff6a'),
    'frostvoid': ('#7a9cc0', '#455f80', '#e6f4ff', '#bff4ff'),
    'nexus':     ('#4a3c86', '#241c4c', '#8c7ad0', '#f2c45a'),
}
AETHER = {'emberfall': ('#ff9a3a', '#ffe0a0', '#b33a10'), 'tidelands': ('#4ff0ff', '#e0ffff', '#127a8c'),
          'verdant': ('#7cff9a', '#eaffd8', '#1f8a4a'), 'frostvoid': ('#a8e8ff', '#ffffff', '#4a7ab0'),
          'nexus': ('#c08cff', '#f4e8ff', '#5a2aa8')}


def _blob(cx, cy, rx, ry, rng, n=9, jit=.14):
    return [(cx + math.cos(a) * rx * rng.uniform(1 - jit, 1 + jit), cy + math.sin(a) * ry * rng.uniform(1 - jit, 1 + jit)) for a in [k * 2 * math.pi / n + rng.uniform(-.15, .15) for k in range(n)]]


def _gradients(kit):
    top, side, hi, vein = PROP_STONE[kit]
    return (f'<defs><linearGradient id="st" x1="0" y1="0" x2=".6" y2="1"><stop offset="0" stop-color="{hi}"/><stop offset=".45" stop-color="{top}"/><stop offset="1" stop-color="{side}"/></linearGradient>'
            f'<linearGradient id="sd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{side}"/><stop offset="1" stop-color="{shade(side,-.45)}"/></linearGradient>'
            '<radialGradient id="gold" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#fff6c8"/><stop offset=".35" stop-color="#ffd24a"/><stop offset=".75" stop-color="#d48a12"/><stop offset="1" stop-color="#7a4608"/></radialGradient>'
            '<radialGradient id="shadow"><stop offset="0" stop-color="#000" stop-opacity=".55"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
            '<filter id="pg" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<filter id="ptex" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".07" numOctaves="3" seed="4"/><feDiffuseLighting surfaceScale="1.8" lighting-color="#fff"><feDistantLight azimuth="228" elevation="45"/></feDiffuseLighting></filter>'
            '</defs>')


def _boulder(kit, cx, cy, rx, ry, rng, height=None):
    """3/4 boulder: front face (side gradient) + top face + facets + texture."""
    top, side, hi, vein = PROP_STONE[kit]
    h = height if height is not None else ry * .7
    base = _blob(cx, cy, rx, ry, rng)
    # Tapered extrusion: stacked slices shrink toward the top, giving a domed rock body.
    out = ''
    steps = 8
    for k in range(steps + 1):
        u = k / steps; sc = 1 - .22 * u * u
        sl = [(cx + (x - cx) * sc, cy + (y - cy) * sc - h * u) for x, y in base]
        out += f'<path d="{rounded(sl, rx*.25)}" fill="{shade(side, -.35 + .3*u)}"/>'
    topf = [(cx + (x - cx) * .78, cy + (y - cy) * .78 - h) for x, y in base]
    out += f'<path d="{rounded(topf, rx*.22)}" fill="url(#st)"/>'
    # facets on the top face
    for _ in range(3):
        a = rng.uniform(0, 6.28); r1 = rng.uniform(.2, .55)
        px, py = cx + math.cos(a) * rx * r1, cy - h + math.sin(a) * ry * r1
        fac = _blob(px, py, rx * rng.uniform(.25, .4), ry * rng.uniform(.2, .35), rng, 6, .2)
        out += f'<path d="{rounded(fac, 4)}" fill="{shade(top, rng.choice([-.12,.1,.18]))}" opacity=".7"/>'
    clip = f'cl{rng.randint(0,99999)}'
    out += f'<clipPath id="{clip}"><path d="{rounded(topf, rx*.25)}"/></clipPath><rect x="0" y="0" width="256" height="256" filter="url(#ptex)" clip-path="url(#{clip})" style="mix-blend-mode:multiply" opacity=".45"/>'
    out += lit_edges(topf, 2, .45, .3)
    return out, topf


def _nugget(x, y, r):
    return (f'<ellipse cx="{f(x+r*.2)}" cy="{f(y+r*.35)}" rx="{f(r)}" ry="{f(r*.5)}" fill="#000" opacity=".35"/>'
            f'<path d="{rounded([(x-r,y),(x-r*.4,y-r*.85),(x+r*.6,y-r*.7),(x+r,y+r*.1),(x+r*.2,y+r*.6),(x-r*.7,y+r*.45)], r*.3)}" fill="url(#gold)" stroke="#6a3a04" stroke-width="1.2"/>'
            f'<ellipse cx="{f(x-r*.3)}" cy="{f(y-r*.35)}" rx="{f(r*.3)}" ry="{f(r*.18)}" fill="#fff" opacity=".85"/>')


def _crystal(x, y, h, w, cols, lean=0):
    c, light, dark = cols
    tip = (x + lean, y - h)
    left = [(x - w, y), (x - w * .9, y - h * .62), tip, (x, y - h * .5), (x, y + w * .35)]
    right = [(x, y + w * .35), (x, y - h * .5), tip, (x + w * .9, y - h * .62), (x + w, y)]
    return (f'<path d="{pathd(left, True)}" fill="{c}"/><path d="{pathd(right, True)}" fill="{dark}"/>'
            f'<path d="M{f(x)} {f(y+w*.35)} L{f(x)} {f(y-h*.5)} L{f(tip[0])} {f(tip[1])}" stroke="{light}" stroke-width="1.6" fill="none"/>'
            f'<path d="{pathd([(x-w*.55,y-h*.2),(x-w*.45,y-h*.55),(x-w*.15,y-h*.62)])}" stroke="#fff" stroke-width="2" fill="none" opacity=".8"/>')


def prop_svg(kit, kind, seed=1):
    rng = random.Random(seed * 31 + hash(kit) % 97)
    top, side, hi, vein = PROP_STONE[kit]
    s = [_gradients(kit), '<ellipse cx="128" cy="196" rx="96" ry="30" fill="url(#shadow)"/>']
    if kind in ('GoldSmall', 'GoldLarge'):
        big = kind == 'GoldLarge'
        rocks = [(128, 176, 78, 44)] if big else [(128, 180, 62, 36)]
        rocks += [(70, 190, 40, 24), (190, 188, 42, 25)] if big else [(184, 192, 32, 19)]
        nuggets = []
        for cx, cy, rx, ry in sorted(rocks, key=lambda r: r[1]):
            body, topf = _boulder(kit, cx, cy, rx, ry, rng)
            s.append(body)
            for _ in range(5 if big else 3):
                a = rng.uniform(0, 6.28); k = rng.uniform(.1, .6)
                nuggets.append((cx + math.cos(a) * rx * k, cy - ry * .7 + math.sin(a) * ry * k * .8, rng.uniform(6, 11) if big else rng.uniform(5, 9)))
        for x, y, r in nuggets: s.append(_nugget(x, y, r))
        for _ in range(6 if big else 4):  # glints
            x, y = rng.uniform(70, 190), rng.uniform(110, 170)
            s.append(f'<path d="M{f(x)} {f(y-7)} l1.6 5.4 5.4 1.6 -5.4 1.6 -1.6 5.4 -1.6 -5.4 -5.4 -1.6 5.4 -1.6Z" fill="#fff8d0"/>')
    elif kind == 'Aether':
        body, topf = _boulder(kit, 128, 182, 70, 40, rng)
        s.append(body)
        cols = AETHER[kit]
        for x, y, h, w, lean in [(104, 150, 70, 16, -10), (138, 140, 98, 20, 4), (168, 156, 58, 14, 12), (82, 164, 40, 11, -14), (156, 170, 36, 10, 8)]:
            s.append(f'<g filter="url(#pg)">{_crystal(x, y, h, w, cols, lean)}</g>')
        s.append(_nugget(92, 176, 7) + _nugget(176, 178, 6))
    elif kind == 'Debris':
        # Broken ruin fragments in the chapter's architecture.
        stone = {'emberfall': '#5a4a48', 'tidelands': '#b9ad8e', 'verdant': '#a9a38f', 'frostvoid': '#9fb8d0', 'nexus': '#ece6f5'}[kit]
        trim = {'emberfall': '#ff8a3a', 'tidelands': '#5ff7f0', 'verdant': '#7cc04f', 'frostvoid': '#ffffff', 'nexus': '#f2c45a'}[kit]
        # toppled column drum
        s.append(f'<g transform="rotate(-18 120 160)"><rect x="60" y="138" width="110" height="44" rx="8" fill="{shade(stone,-.25)}"/><rect x="60" y="130" width="110" height="40" rx="8" fill="{stone}"/>'
                 + ''.join(f'<path d="M{70+k*18} 133 v34" stroke="{shade(stone,-.3)}" stroke-width="3" opacity=".6"/>' for k in range(6))
                 + f'<ellipse cx="170" cy="150" rx="12" ry="22" fill="{shade(stone,.15)}" stroke="{shade(stone,-.3)}" stroke-width="2"/><path d="M60 136 h110" stroke="{trim}" stroke-width="3" opacity=".8"/></g>')
        # broken block and capital
        s.append(f'<path d="M150 196 l14 -46 48 4 6 40 -30 10Z" fill="{shade(stone,-.3)}"/><path d="M150 168 l14 -26 48 4 6 22 -30 6Z" fill="{stone}"/><path d="M164 142 l48 4" stroke="#fff" stroke-opacity=".5" stroke-width="2"/>')
        s.append(f'<path d="M40 200 l10 -24 30 -4 8 22 -22 12Z" fill="{shade(stone,-.15)}" stroke="{shade(stone,-.4)}" stroke-width="1.5"/>')
        for x, y in [(110, 196), (130, 202), (96, 186)]:
            s.append(f'<ellipse cx="{x}" cy="{y}" rx="8" ry="4.5" fill="url(#gold)" stroke="#6a3a04"/>')
    elif kind == 'Boulder':
        body, topf = _boulder(kit, 128, 176, 92, 52, rng, 62)
        s.append(body)
        if kit == 'emberfall':
            s.append(f'<g filter="url(#pg)"><path d="M70 150 l26 -10 18 14 24 -8 30 16" stroke="#ff7a2e" stroke-width="4" fill="none"/><path d="M70 150 l26 -10 18 14 24 -8 30 16" stroke="#ffe0a0" stroke-width="1.4" fill="none"/></g>')
        elif kit == 'tidelands':
            for x, y, c in [(84, 120, '#ff6fa8'), (150, 108, '#c17bff'), (176, 132, '#ff9d6e'), (112, 104, '#5ff7f0')]:
                s.append(''.join(f'<path d="M{x} {y+10} q{rng.uniform(-10,10):.0f} -10 {rng.uniform(-14,14):.0f} -{rng.uniform(14,24):.0f}" stroke="{c}" stroke-width="5" fill="none" stroke-linecap="round"/>' for _ in range(5)))
        elif kit == 'verdant':
            s.append('<path d="M60 132 q30 -30 70 -24 q40 4 62 30 q-36 -10 -70 -6 q-36 4 -62 0Z" fill="#4f8f36"/><path d="M76 124 q30 -18 60 -16" stroke="#9ccc5a" stroke-width="4" fill="none"/>'
                     '<path d="M178 150 q14 20 4 44 M70 146 q-14 22 -2 46" stroke="#3a6a26" stroke-width="5" fill="none" stroke-linecap="round"/>')
        elif kit == 'frostvoid':
            s.append('<path d="M52 126 q34 -34 80 -28 q46 4 70 34 q-40 -12 -76 -8 q-40 4 -74 2Z" fill="#ffffff"/><path d="M66 118 q34 -20 70 -18" stroke="#d8f3ff" stroke-width="3" fill="none"/>'
                     + '<path d="M96 168 l-6 22 M150 166 l4 24" stroke="#c9f2ff" stroke-width="4"/>')
        else:
            s.append('<g filter="url(#pg)"><path d="M96 126 l20 -10 26 12 22 -8" stroke="#f2c45a" stroke-width="3.5" fill="none"/><circle cx="128" cy="122" r="7" fill="#b98cff"/></g>')
    elif kind == 'Landmark':
        s.append(landmark(kit, rng))
    return '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">' + ''.join(s) + '</svg>'


def landmark(kit, rng):
    """Chapter centrepiece (permanent). Drawn to fill most of the 256 box."""
    if kit == 'emberfall':  # magma spire: obsidian crown around a glowing core crystal
        out = ''
        for k in range(9):
            a = k * 2 * math.pi / 9; x, y = 128 + math.cos(a) * 74, 160 + math.sin(a) * 40
            h = rng.uniform(46, 80)
            out += f'<path d="M{f(x-16)} {f(y)} L{f(x-4)} {f(y-h)} L{f(x+14)} {f(y-h*.7)} L{f(x+18)} {f(y)}Z" fill="#241414" stroke="#ff7a2e" stroke-width="1.6"/><path d="M{f(x-4)} {f(y-h)} L{f(x-10)} {f(y)}" stroke="#6a4a44" stroke-width="2"/>'
        out += '<ellipse cx="128" cy="164" rx="60" ry="30" fill="#4a1406"/><g filter="url(#pg)"><ellipse cx="128" cy="164" rx="48" ry="22" fill="#ff6a1f"/><ellipse cx="128" cy="162" rx="30" ry="13" fill="#ffd27a"/></g>'
        out += '<g filter="url(#pg)">' + _crystal(128, 158, 110, 24, ('#ff8a3a', '#fff0c0', '#b33a10')) + '</g>'
        return out
    if kit == 'tidelands':  # giant reef: coral fans around a pearl clam
        out = ''
        for k in range(11):
            a = k * 2 * math.pi / 11; x, y = 128 + math.cos(a) * 80, 160 + math.sin(a) * 44
            c = rng.choice(['#ff6fa8', '#c17bff', '#ff9d6e', '#5ff7f0', '#ffb3d0'])
            out += ''.join(f'<path d="M{f(x)} {f(y)} q{f(rng.uniform(-14,14))} -16 {f(rng.uniform(-20,20))} -{f(rng.uniform(26,46))}" stroke="{c}" stroke-width="6" fill="none" stroke-linecap="round"/>' for _ in range(4))
        out += '<path d="M70 176 q58 -96 116 0Z" fill="#e8d8f4" stroke="#8a6aa8" stroke-width="3"/>' + ''.join(f'<path d="M128 176 L{70+k*14.5:.0f} {176 - 60*math.sin(math.pi*k/8):.0f}" stroke="#b49acc" stroke-width="2"/>' for k in range(1, 8))
        out += '<path d="M70 176 q58 30 116 0" fill="#d6c4e6" stroke="#8a6aa8" stroke-width="3"/><g filter="url(#pg)"><circle cx="128" cy="166" r="18" fill="#f4fbff"/><circle cx="122" cy="160" r="6" fill="#ffffff"/></g>'
        return out
    if kit == 'verdant':  # great tree canopy, top-down with trunk peeking
        out = '<path d="M118 190 q10 -40 -4 -70 h24 q-14 30 -4 70Z" fill="#5a3a22"/>'
        for r, c in [(96, '#24521c'), (84, '#2f6a24'), (70, '#3f8a2c'), (54, '#5aa838'), (36, '#7cc04f')]:
            pts = _blob(128, 118, r, r * .82, rng, 14, .1)
            out += f'<path d="{rounded(pts, r*.3)}" fill="{c}"/>'
        for _ in range(26):
            x, y = 128 + rng.uniform(-80, 80), 118 + rng.uniform(-66, 66)
            if math.dist((x, y), (128, 118)) < 84:
                out += f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rng.uniform(3,6))}" fill="{rng.choice(["#ff8fd0","#ffd36e","#ffffff","#b98cff"])}"/>'
        out += '<g filter="url(#pg)"><circle cx="128" cy="118" r="10" fill="#c8ff7a" opacity=".8"/></g>'
        return out
    if kit == 'frostvoid':  # frozen crystal spire cluster on an ice dais
        out = '<ellipse cx="128" cy="178" rx="90" ry="34" fill="#6f8fb0"/><ellipse cx="128" cy="172" rx="84" ry="30" fill="#d8f0ff"/>'
        cols = ('#a8e8ff', '#ffffff', '#4a7ab0')
        for x, y, h, w, lean in [(86, 172, 70, 16, -12), (170, 172, 76, 16, 12), (108, 168, 110, 20, -4), (150, 168, 100, 19, 6), (128, 176, 150, 26, 0)]:
            out += f'<g filter="url(#pg)">{_crystal(x, y, h, w, cols, lean)}</g>'
        return out
    # nexus: star monolith with orbiting gold ring
    out = '<ellipse cx="128" cy="180" rx="90" ry="32" fill="#120e2a"/><ellipse cx="128" cy="176" rx="82" ry="28" fill="none" stroke="#f2c45a" stroke-width="4"/>'
    out += '<ellipse cx="128" cy="176" rx="62" ry="20" fill="none" stroke="#f2c45a" stroke-width="2" opacity=".7"/>'
    out += '<g filter="url(#pg)">' + _crystal(128, 170, 150, 30, ('#c08cff', '#f4e8ff', '#5a2aa8')) + _crystal(96, 176, 70, 14, ('#c08cff', '#f4e8ff', '#5a2aa8'), -10) + _crystal(160, 176, 76, 14, ('#c08cff', '#f4e8ff', '#5a2aa8'), 10) + '</g>'
    out += star(128, 64, 12, '#ffe08a', '#ffffff')
    return out


def badge_svg(kind):
    """Floating hex badge with a pickaxe (gold), crystal pick (aether) or hammer (debris)."""
    rim, fill, glow = {'gold': ('#ffd24a', '#7a3a08', '#ffb030'), 'aether': ('#d8b4ff', '#3a1a6a', '#b98cff'), 'debris': ('#e8e4f0', '#3c3a48', '#c9c4dc')}[kind]
    hexp = [(64 + math.cos(a) * 46, 64 + math.sin(a) * 46) for a in [math.pi / 6 + k * math.pi / 3 for k in range(6)]]
    inner = [(64 + math.cos(a) * 38, 64 + math.sin(a) * 38) for a in [math.pi / 6 + k * math.pi / 3 for k in range(6)]]
    pick = ('<path d="M40 52 q24 -22 48 0 q-24 -10 -48 0Z" fill="#e8eef6" stroke="#2a2a34" stroke-width="2"/>'
            '<path d="M62 46 L66 46 L70 92 L58 92Z" fill="#a86a2a" stroke="#4a2a10" stroke-width="2"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128"><defs>'
            f'<filter id="bg" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>'
            f'<linearGradient id="bf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{shade(fill,.25)}"/><stop offset="1" stop-color="{fill}"/></linearGradient>'
            f'<linearGradient id="br" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff6d0"/><stop offset=".4" stop-color="{rim}"/><stop offset="1" stop-color="{shade(rim,-.5)}"/></linearGradient></defs>'
            f'<path d="{pathd(hexp, True)}" fill="{glow}" filter="url(#bg)" opacity=".8"/>'
            f'<path d="{pathd(hexp, True)}" fill="url(#br)" stroke="#2a1a08" stroke-width="3"/>'
            f'<path d="{pathd(inner, True)}" fill="url(#bf)"/>'
            f'<g transform="rotate(-35 64 64)">{pick}</g>'
            f'<path d="{pathd(inner[3:]+inner[:1])}" stroke="#fff" stroke-opacity=".35" stroke-width="3" fill="none"/></svg>')


def _badge_star(cx, cy, ro, ri, n=4, rot=-90):
    pts = []
    for k in range(n * 2):
        a = math.radians(rot + k * 180 / n); r = ro if k % 2 == 0 else ri
        pts.append(f'{cx + math.cos(a) * r:.2f},{cy + math.sin(a) * r:.2f}')
    return 'M' + ' L'.join(pts) + 'Z'


def refinery_badge_svg(state):
    """Astral Refinery map marker: gold-rimmed enamel medallion on a pin, crucible + rising star emblem.
    state 'ruin' = restorable (violet enamel, dim emblem), 'active' = producing (warm enamel, bright emblem)."""
    enamel = ('#2b1a4a', '#0d0818') if state == 'ruin' else ('#4a2410', '#140a06')
    emb_hi, emb_lo = ('#f3e2b4', '#9c7a44') if state == 'ruin' else ('#fff1c2', '#d99a3a')
    glow = '#9a6cff' if state == 'ruin' else '#ffb347'
    cx, cy, R = 64, 54, 38
    # pin silhouette: circle with a tapered point (tip at y=114, the badge anchor)
    pin = (f'M{cx - R},{cy} A{R},{R} 0 0 1 {cx + R},{cy} '
           f'C{cx + R},{cy + 20} {cx + 13},{cy + 33} {cx},{114} C{cx - 13},{cy + 33} {cx - R},{cy + 20} {cx - R},{cy}Z')
    crucible = (f'M{cx - 17},{cy + 2} L{cx + 17},{cy + 2} L{cx + 15},{cy + 5} '
                f'C{cx + 14},{cy + 15} {cx + 8},{cy + 20} {cx},{cy + 20} C{cx - 8},{cy + 20} {cx - 14},{cy + 15} {cx - 15},{cy + 5}Z')
    foot = f'M{cx - 8},{cy + 21} L{cx + 8},{cy + 21} L{cx + 10},{cy + 26} L{cx - 10},{cy + 26}Z'
    melt = f'M{cx - 13.5},{cy + 5.5} L{cx + 13.5},{cy + 5.5} C{cx + 12},{cy + 9} {cx - 12},{cy + 9} {cx - 13.5},{cy + 5.5}Z'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
<defs>
 <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>
 <filter id="drop" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2"/></filter>
 <linearGradient id="rim" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" stop-color="#fff3c8"/><stop offset=".3" stop-color="#e2b860"/><stop offset=".62" stop-color="#9a6a26"/><stop offset=".8" stop-color="#d7a752"/><stop offset="1" stop-color="#5a3a12"/></linearGradient>
 <radialGradient id="en" cx=".42" cy=".32" r=".75"><stop offset="0" stop-color="{enamel[0]}"/><stop offset="1" stop-color="{enamel[1]}"/></radialGradient>
 <linearGradient id="emb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{emb_hi}"/><stop offset="1" stop-color="{emb_lo}"/></linearGradient>
 <radialGradient id="halo" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{glow}" stop-opacity=".55"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>
 <linearGradient id="gloss" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<path d="{pin}" transform="translate(0 3)" fill="#000" opacity=".55" filter="url(#drop)"/>
<path d="{pin}" fill="#1a0f06"/>
<path d="{pin}" fill="url(#rim)" transform="translate({cx} {cy}) scale(.955) translate({-cx} {-cy})"/>
<circle cx="{cx}" cy="{cy}" r="{R - 6.5}" fill="#1a0f06"/>
<circle cx="{cx}" cy="{cy}" r="{R - 7.5}" fill="url(#en)"/>
<circle cx="{cx}" cy="{cy - 2}" r="{R - 12}" fill="url(#halo)"/>
<circle cx="{cx}" cy="{cy}" r="{R - 10.5}" fill="none" stroke="#e2b860" stroke-opacity=".45" stroke-width=".9"/>
<path d="{_badge_star(cx, cy - 13, 13, 3.4, 4)}" fill="url(#emb)" stroke="#3a2208" stroke-width=".8"/>
<path d="{_badge_star(cx, cy - 13, 6.5, 1.6, 4, -45)}" fill="url(#emb)" opacity=".75"/>
<path d="{crucible}" fill="url(#emb)" stroke="#3a2208" stroke-width=".9"/>
<path d="{melt}" fill="{'#ff9a3c' if state != 'ruin' else '#7d5ac8'}"/>
<path d="{foot}" fill="url(#emb)" stroke="#3a2208" stroke-width=".8"/>
<path d="M{cx - R + 7.5},{cy} A{R - 7.5},{R - 7.5} 0 0 1 {cx + R - 7.5},{cy}Z" fill="url(#gloss)"/>
</svg>'''


def ground_tile_svg(kit, seed=3):
    """Seamless 256 tile for the area under the surface fringe (matches the painted map)."""
    K = KITS[kit]; g0, g1, g2 = K['ground']
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><defs>'
            f'<filter id="r" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".0390625" numOctaves="4" seed="{seed}" stitchTiles="stitch"/>'
            f'<feDiffuseLighting surfaceScale="{K["relief"]}" lighting-color="#fff"><feDistantLight azimuth="228" elevation="35"/></feDiffuseLighting></filter></defs>'
            f'<rect width="256" height="256" fill="{g0}"/><rect width="256" height="256" filter="url(#r)" style="mix-blend-mode:overlay" opacity="{K.get("over",.95)}"/>'
            f'<rect width="256" height="256" filter="url(#r)" style="mix-blend-mode:multiply" opacity="{K.get("mul",.35)}"/></svg>')


def backdrop_svg(kit, seed=5):
    """Chapter backdrop (1280x720): deep space with the chapter's nebula. Only Emberfall keeps the old flat floating isles
    (Chapter 1 art is locked); behind the rendered islands they read as unfinished shapes."""
    K = KITS[kit]; rng = random.Random(seed + len(kit)); a = K['accent']; g = K['glow']
    stars = ''.join(f'<circle cx="{rng.uniform(0,1280):.0f}" cy="{rng.uniform(0,720):.0f}" r="{rng.choice([.6,.9,1.3,1.8])}" fill="#fff" opacity="{rng.uniform(.3,.95):.2f}"/>' for _ in range(260))
    isles = ''
    for _ in range(6):
        x, y, r = rng.uniform(60, 1220), rng.uniform(420, 680), rng.uniform(40, 110)
        isles += (f'<path d="M{f(x-r)} {f(y)} q{f(r)} {f(-r*.35)} {f(2*r)} 0 l{f(-r*.4)} {f(r*.9)} q{f(-r*.6)} {f(r*.4)} {f(-r*1.2)} 0Z" fill="{K["edge"][0]}" stroke="{g}" stroke-opacity=".35"/>'
                  f'<path d="M{f(x-r)} {f(y)} q{f(r)} {f(-r*.35)} {f(2*r)} 0 q{f(-r)} {f(r*.18)} {f(-2*r)} 0Z" fill="{K["ground"][1]}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720"><defs>'
            f'<radialGradient id="n1" cx=".3" cy=".35" r=".6"><stop offset="0" stop-color="{g}" stop-opacity=".55"/><stop offset="1" stop-color="{g}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="n2" cx=".75" cy=".6" r=".55"><stop offset="0" stop-color="{a}" stop-opacity=".4"/><stop offset="1" stop-color="{a}" stop-opacity="0"/></radialGradient>'
            f'<filter id="cl"><feTurbulence type="fractalNoise" baseFrequency=".006" numOctaves="4" seed="{seed}"/><feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.4 -.55"/></filter></defs>'
            f'<rect width="1280" height="720" fill="#05040f"/><rect width="1280" height="720" fill="url(#n1)"/><rect width="1280" height="720" fill="url(#n2)"/>'
            f'<rect width="1280" height="720" filter="url(#cl)" opacity=".25" style="mix-blend-mode:screen"/>{stars}{isles if kit == 'emberfall' else ''}</svg>')
