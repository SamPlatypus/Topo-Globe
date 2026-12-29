"""Geometry helpers shared by the bricks of the vectors stage (prepare_vectors.py, hydro.py).

The coordinate grid of the region files, metres per degree, and the Douglas-Peucker simplification.
"""
import math

COORD_SCALE = 50000   # 2e-5 degree grid (~2 m; rounding <= 1.1 m)


def m_per_deg(lat):
    a = 6378137.0
    f = 1 / 298.257223563
    e2 = f * (2 - f)
    p = math.radians(lat)
    w = math.sqrt(1 - e2 * math.sin(p) ** 2)
    N = a / w
    M = a * (1 - e2) / w ** 3
    return math.radians(1) * N * math.cos(p), math.radians(1) * M


def dp_simplify(pts, tol_m, lat0):
    """Douglas-Peucker on lon/lat points using a local metric scale. Keeps endpoints."""
    if len(pts) <= 2:
        return pts
    kx, ky = m_per_deg(lat0)
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    tol2 = tol_m * tol_m
    while stack:
        i, j = stack.pop()
        ax, ay = pts[i][0] * kx, pts[i][1] * ky
        bx, by = pts[j][0] * kx, pts[j][1] * ky
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        best, bi = -1.0, -1
        for k in range(i + 1, j):
            px, py = pts[k][0] * kx - ax, pts[k][1] * ky - ay
            if L2 == 0:
                d2 = px * px + py * py
            else:
                tt = max(0.0, min(1.0, (px * dx + py * dy) / L2))
                ex, ey = px - tt * dx, py - tt * dy
                d2 = ex * ex + ey * ey
            if d2 > best:
                best, bi = d2, k
        if best > tol2:
            keep[bi] = True
            stack.append((i, bi))
            stack.append((bi, j))
    return [p for p, k in zip(pts, keep) if k]


def q(v):
    return int(round(v * COORD_SCALE))
