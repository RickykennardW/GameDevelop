"""Route geometry for chapter maps: filleted polylines, sampling and clearance audit.

Pure standard library. Corners may meet at any angle; each bend is replaced by a
circular fillet so enemies, road art and placement all share one centerline.
A corner may be [x, y] or [x, y, radius] to override the map's default radius.
"""
import math

SAMPLE_STEP = 24.0  # world units between emitted waypoints on straights and arcs


def _unit(a, b):
    d = math.dist(a, b)
    return ((b[0]-a[0])/d, (b[1]-a[1])/d), d


def fillet(corners, default_radius):
    """Return a list of primitives: ('line', a, b) and ('arc', center, r, start, sweep)."""
    pts = [(float(c[0]), float(c[1])) for c in corners]
    radii = [float(c[2]) if len(c) > 2 else float(default_radius) for c in corners]
    prims, cursor = [], pts[0]
    for i in range(1, len(pts)-1):
        a, b, c = pts[i-1], pts[i], pts[i+1]
        u, lin = _unit(a, b)
        v, lout = _unit(b, c)
        cross = u[0]*v[1]-u[1]*v[0]
        dot = max(-1.0, min(1.0, u[0]*v[0]+u[1]*v[1]))
        turn = math.acos(dot)  # deflection angle
        if abs(cross) < 1e-9 and dot > 0:
            continue  # collinear, no bend
        assert turn < math.pi-1e-3, ('reversal at', b)
        r = radii[i]
        t = r*math.tan(turn/2)
        # Never consume more than half of either adjacent leg.
        limit = min(lin*(0.5 if i > 1 else 0.95), lout*(0.5 if i < len(pts)-2 else 0.95))
        if t > limit:
            t = limit
            r = t/math.tan(turn/2)
        entry = (b[0]-u[0]*t, b[1]-u[1]*t)
        exit_ = (b[0]+v[0]*t, b[1]+v[1]*t)
        side = 1 if cross > 0 else -1  # +1: turning clockwise on screen (y down)
        normal = (-u[1]*side, u[0]*side)
        center = (entry[0]+normal[0]*r, entry[1]+normal[1]*r)
        start = math.atan2(entry[1]-center[1], entry[0]-center[0])
        prims.append(('line', cursor, entry))
        prims.append(('arc', center, r, start, turn*side))
        cursor = exit_
    prims.append(('line', cursor, pts[-1]))
    return [p for p in prims if p[0] == 'arc' or math.dist(p[1], p[2]) > 1e-6]


def sample(corners, default_radius, step=SAMPLE_STEP):
    """Dense centerline points (rounded to 4 decimals) following the fillets."""
    out = []
    for p in fillet(corners, default_radius):
        if p[0] == 'line':
            _, a, b = p
            n = max(1, math.ceil(math.dist(a, b)/step))
            seq = [(a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n) for k in range(n+1)]
        else:
            _, c, r, start, sweep = p
            n = max(2, math.ceil(abs(sweep)*r/step))
            seq = [(c[0]+r*math.cos(start+sweep*k/n), c[1]+r*math.sin(start+sweep*k/n)) for k in range(n+1)]
        for q in seq:
            if not out or math.dist(out[-1], q) > 1e-6:
                out.append(q)
    return [(round(x, 4), round(y, 4)) for x, y in out]


def svg_path(corners, default_radius):
    """Exact SVG path data with true arcs, used for crisp road art."""
    prims = fillet(corners, default_radius)
    first = prims[0][1] if prims[0][0] == 'line' else None
    d = f'M{first[0]:.2f} {first[1]:.2f}'
    for p in prims:
        if p[0] == 'line':
            d += f' L{p[2][0]:.2f} {p[2][1]:.2f}'
        else:
            _, c, r, start, sweep = p
            end = start+sweep
            ex, ey = c[0]+r*math.cos(end), c[1]+r*math.sin(end)
            d += f' A{r:.2f} {r:.2f} 0 0 {1 if sweep > 0 else 0} {ex:.2f} {ey:.2f}'
    return d


def length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def cumulative(points):
    acc, out = 0.0, [0.0]
    for a, b in zip(points, points[1:]):
        acc += math.dist(a, b)
        out.append(acc)
    return out


def point_segment(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    L = dx*dx+dy*dy
    t = 0 if L == 0 else max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L))
    return math.dist(p, (a[0]+t*dx, a[1]+t*dy))


def distance_to_route(p, points):
    return min(point_segment(p, a, b) for a, b in zip(points, points[1:]))


def min_lane_gap(points, along=260.0):
    """Smallest Euclidean gap between route parts at least `along` apart by travel."""
    cum = cumulative(points)
    best = (float('inf'), None)
    for i in range(0, len(points), 2):
        for j in range(i+1, len(points), 2):
            if cum[j]-cum[i] < along:
                continue
            d = math.dist(points[i], points[j])
            if d < best[0]:
                best = (d, (points[i], points[j]))
    return best


def turns(points, threshold_deg=30.0):
    """Count distinct bends by accumulated heading change between straights."""
    count, acc = 0, 0.0
    heading = None
    for a, b in zip(points, points[1:]):
        h = math.atan2(b[1]-a[1], b[0]-a[0])
        if heading is not None:
            d = (h-heading+math.pi) % (2*math.pi)-math.pi
            if abs(d) < 1e-4:
                if abs(acc) >= math.radians(threshold_deg):
                    count += 1
                acc = 0.0
            else:
                acc += d
        heading = h
    if abs(acc) >= math.radians(threshold_deg):
        count += 1
    return count
