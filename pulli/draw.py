"""Drawing a kolam on a dot array, and writing it as SVG.

Two ways to draw, as in the paper:

* sikku  - one closed line that circles every dot, never passes through a dot
           and never encloses two dots in the same loop. Built as a mirror
           curve: the line runs diagonally between dots and bounces off
           "walls" placed between neighbouring dots. Only walls are used, so
           every dot always ends up in its own loop.
* rules  - Narasimhan's method: simple instructions applied to labelled dots
           (circle L, diamond L, join L1 L2).
"""

import math
import random
from .arrays import cells, PulliError


# ---------------------------------------------------------------- sikku ----

def sikku(dot_cells, seed=1, tries=4000, symmetric=True):
    """Return a closed path (list of points in dot-grid units) for a single-line
    kolam on the given cells, or raise PulliError if none is found."""
    cs = set(dot_cells)
    if not cs:
        raise PulliError("there are no dots to draw around")
    xs = [c[0] for c in cs]; ys = [c[1] for c in cs]
    cx, cy = min(xs) + max(xs) + 1, min(ys) + max(ys) + 1          # doubled centre

    def present(X, Y):
        return X % 2 == 1 and Y % 2 == 1 and ((X - 1) // 2, (Y - 1) // 2) in cs

    mids = set()
    for (i, j) in cs:
        C = (2 * i + 1, 2 * j + 1)
        for d in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            mids.add((C[0] + d[0], C[1] + d[1]))

    def nb(P):
        return [(P[0] - 1, P[1]), (P[0] + 1, P[1])] if P[0] % 2 == 0 else [(P[0], P[1] - 1), (P[0], P[1] + 1)]

    internal = sorted(P for P in mids if all(present(*c) for c in nb(P)))
    internal_set = set(internal)
    total = 4 * len(cs)

    def orbits(sym):
        seen, out = set(), []
        for P in internal:
            if P in seen:
                continue
            o, fr = {P}, [P]
            while fr:
                X, Y = fr.pop()
                imgs = [(2 * cx - X, Y), (X, 2 * cy - Y)] if sym else []
                for r in imgs:
                    if r in internal_set and r not in o:
                        o.add(r); fr.append(r)
            seen |= o
            out.append(sorted(o))
        return out

    def trace(walls):
        P = next(m for m in sorted(mids) if m[0] % 2 == 0)
        start = (P, (1, 1)) if present(P[0] + 1, P[1]) else (P, (-1, 1))
        segs, path = set(), []
        P, d = start
        for _ in range(4 * total + 10):
            Q = (P[0] + d[0], P[1] + d[1])
            segs.add(frozenset((P, Q)))
            path.append(P)
            P = Q
            dx, dy = d
            if not all(present(*c) for c in nb(P)) or P in walls:
                if P[0] % 2 == 0:
                    dx = -dx
                else:
                    dy = -dy
            d = (dx, dy)
            if (P, d) == start:
                break
        return len(segs) == total, path

    rng = random.Random(seed)
    for sym in ((True, False) if symmetric else (False,)):
        orbs = orbits(sym)
        for p in (0.0, 0.2, 0.35, 0.5):
            for _ in range(tries if p else 1):
                walls = set()
                for o in orbs:
                    if rng.random() < p:
                        walls.update(o)
                ok, path = trace(walls)
                if ok:
                    return [(X / 2, Y / 2) for X, Y in path]
    raise PulliError("no single-line (sikku) kolam was found for these dots; "
                     "try another seed, or `draw rules`")


def smooth_path(points, unit, off):
    """Closed quadratic spline through the midpoints of the path's corners."""
    P = [(off[0] + x * unit, off[1] + y * unit) for x, y in points]
    n = len(P)
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    m0 = mid(P[0], P[1])
    d = f"M{m0[0]:.2f} {m0[1]:.2f}"
    for k in range(1, n + 1):
        a, b = P[k % n], P[(k + 1) % n]
        m = mid(a, b)
        d += f"Q{a[0]:.2f} {a[1]:.2f} {m[0]:.2f} {m[1]:.2f}"
    return d + "Z"


# ---------------------------------------------------------------- rules ----

def rule_paths(dotmap, rules, unit, off):
    """SVG path data for Narasimhan-style rules on labelled dots."""
    pos = lambda c: (off[0] + (c[0] + 0.5) * unit, off[1] + (c[1] + 0.5) * unit)
    out = []
    for verb, args in rules:
        if verb in ("circle", "diamond"):
            for c, lab in dotmap.items():
                if lab != args[0]:
                    continue
                x, y = pos(c)
                if verb == "circle":
                    r = unit * 0.38
                    out.append(f"M{x - r:.2f} {y:.2f}a{r:.2f} {r:.2f} 0 1 0 {2 * r:.2f} 0a{r:.2f} {r:.2f} 0 1 0 {-2 * r:.2f} 0")
                else:
                    h = unit / 2
                    out.append(f"M{x:.2f} {y - h:.2f}L{x + h:.2f} {y:.2f}L{x:.2f} {y + h:.2f}L{x - h:.2f} {y:.2f}Z")
        elif verb == "join":
            a_lab, b_lab = args
            bs = [c for c, l in dotmap.items() if l == b_lab]
            for c, lab in dotmap.items():
                if lab != a_lab or not bs:
                    continue
                dist = lambda q: math.hypot(q[0] - c[0], q[1] - c[1])
                near = min(dist(q) for q in bs if q != c) if len(bs) > (c in bs) else None
                if near is None:
                    continue
                for q in bs:
                    if q != c and abs(dist(q) - near) < 1e-9:
                        (x1, y1), (x2, y2) = pos(c), pos(q)
                        out.append(f"M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}")
    if not out:
        raise PulliError("the draw rules did not match any dots; check the labels")
    return " ".join(out)


# ------------------------------------------------------------------ SVG ----

def to_svg(array, draw, title=None, px=400, line="#8C1515", dot="#2E2D29",
           background=None, show_dots=True):
    dotmap = cells(array)
    w, h = len(array[0]), len(array)
    size = px
    pad = size * 0.06
    unit = (size - 2 * pad) / max(w, h)
    off = (pad + (size - 2 * pad - w * unit) / 2, pad + (size - 2 * pad - h * unit) / 2)
    mode, opts = draw
    if mode == "sikku":
        pts = sikku(dotmap.keys(), seed=opts.get("seed", 1))
        d = smooth_path(pts, unit, off)
        stroke = unit * 0.14
    else:
        d = rule_paths(dotmap, opts, unit, off)
        stroke = unit * 0.1
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size:.0f} {size:.0f}" role="img">']
    if title:
        parts.append(f"<title>{title}</title>")
    if background:
        parts.append(f'<rect width="{size:.0f}" height="{size:.0f}" fill="{background}"/>')
    parts.append(f'<path d="{d}" fill="none" stroke="{line}" stroke-width="{stroke:.2f}" '
                 'stroke-linejoin="round" stroke-linecap="round"/>')
    if show_dots:
        r = unit * 0.08
        parts.append(f'<g fill="{dot}">' + "".join(
            f'<circle cx="{off[0] + (i + 0.5) * unit:.2f}" cy="{off[1] + (j + 0.5) * unit:.2f}" r="{r:.2f}"/>'
            for (i, j) in sorted(dotmap)) + "</g>")
    parts.append("</svg>")
    return "".join(parts)
