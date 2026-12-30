#!/usr/bin/env python3
"""A cell's terrain from New South Wales's own heights, where Copernicus GLO-30 is wrong: Lord Howe Island.

  python pipeline/heights_nswelevation.py --id S32E159 --vectors <ID>_vectors.json --prefix <ID>_nswelevation_ --out <ID>.f32

Copernicus has Mount Gower (875 m) at 113 m, and Balls Pyramid (572 m) at 2 m. This writes the same 3601 x 3601 grid
as prepare_dem.py (core 6.2), from:

- the state's 10 m contours and spot heights (NSW Elevation and Depth theme, Spatial Services: the terms and the
  credit of NSW Hydrography);
- the coast that the map draws: the sea of the cell's vectors JSON, at 0 m.

Their points are joined into triangles (Delaunay), and a post on land gets the height of the triangle it lies in. The
posts are 26 and 31 m apart, which would cut sharp summits off, so the post nearest to a summit gets its spot height.

The catalogue names the cells that are built this way ("heights", core 4). They must have sea along all four edges:
where two cells meet on land, both must read the same Copernicus tiles (core 11.2). docs/states/NSW.md 4.13 has the
checks.
"""
import argparse
import json

import numpy as np
import shapely
from shapely.geometry import MultiPolygon, Polygon, box

import catalogue
import hydro_nswhydro as nsw
from vecgeom import m_per_deg

SOURCE = 'nswelevation'     # meta.sources key; the credit is part of NSW Hydrography's (src/shared/credits.ts)
THEME = 'https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Elevation_and_Depth_Theme_multiCRS/FeatureServer'
LAYERS = {
    # raw file: (layer, features taken, attributes kept), as in hydro_nswhydro.py
    'spotheight': (f'{THEME}/0', '1=1', 'elevation'),
    'contour': (f'{THEME}/2', '1=1', 'elevation'),
}
CELLS = 3600                # posts per degree: the grid has one more along each side
STEP_M = 10.0               # the points along a contour or the coast are at most this far apart
A_SEA = 1                   # class of the sea in the vectors JSON


def source_note(date):
    """The meta.sources text of a file built with these heights."""
    return ('NSW Elevation and Depth theme (Spatial Services): 10 m contours and spot heights, between the coast of '
            f'OpenStreetMap at 0 m, fetched {date}')


def land_of(vectors):
    """The land of the cell, in degrees: what the sea of its vectors JSON leaves."""
    W, S, E, N = vectors['bbox']
    k = vectors['coordScale']
    sea = [Polygon(a['r'][0], a['r'][1:]) for a in vectors['waterAreas'] if a['c'] == A_SEA]
    sea = shapely.union_all([g if g.is_valid else g.buffer(0) for g in sea], grid_size=1)
    land = shapely.get_parts(box(W * k, S * k, E * k, N * k).difference(sea))
    return shapely.transform(MultiPolygon([g for g in land if g.geom_type == 'Polygon']), lambda xy: xy / k)


def triangulate(places):
    """The triangles between places, an array (n, 2) without doubles: their shapes, and their corners as rows of it."""
    key = places[:, 0] + 1j * places[:, 1]
    order = np.argsort(key)
    shapes = shapely.get_parts(shapely.delaunay_triangles(shapely.multipoints(places)))
    xy = shapely.get_coordinates(shapes).reshape(-1, 4, 2)[:, :3]
    return shapes, order[np.searchsorted(key[order], xy[..., 0] + 1j * xy[..., 1])]     # the coordinates are kept


def heights_at(posts, shapes, corners, places, heights):
    """The height of every post on the triangle it lies in; NaN outside them all."""
    post, tri = shapely.STRtree(shapes).query(shapely.points(posts), predicate='intersects')
    post, one = np.unique(post, return_index=True)      # on a side that two triangles share, both give the same
    corner = corners[tri[one]]
    a, b, c = (places[corner[:, i]] for i in range(3))
    h = heights[corner]

    def cross(u, v):
        return u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]

    p, whole = posts[post], cross(b - a, c - a)
    u, v = cross(p - a, c - a) / whole, cross(b - a, p - a) / whole
    out = np.full(len(posts), np.nan)
    out[post] = np.clip(h[:, 0] + u * (h[:, 1] - h[:, 0]) + v * (h[:, 2] - h[:, 0]), h.min(axis=1), h.max(axis=1))
    return out


def summits(corners, heights):
    """Which points are at least as high as every point they share a triangle with."""
    top = np.full(len(heights), -np.inf)
    for i, j in ((0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1)):
        np.maximum.at(top, corners[:, i], heights[corners[:, j]])
    return heights >= top


def grid(bbox, land, contours, spots):
    """The grid of the cell, north row first: 0 m in the sea, the state's heights on land.

    land in degrees; contours: [(height, line)] and spots: [(height, point)], in degrees too."""
    W, S, E, N = bbox
    x0, y0, x1, y1 = land.bounds
    if x0 <= W or y0 <= S or x1 >= E or y1 >= N:
        raise SystemExit("land at the edge of the cell: its terrain must come from Copernicus, like its neighbours'")
    kx, ky = m_per_deg((S + N) / 2)

    def metres(xy):
        return (np.asarray(xy, float) - (W, S)) * (kx, ky)

    # the points of known height; at one place the first counts: a spot height, then a contour, then the coast
    at = shapely.get_coordinates([p for _, p in spots]).reshape(-1, 2)
    on = shapely.contains_xy(land, at)                  # the others stand on rocks and reefs in the sea of the map
    places, heights = [metres(at[on])], [np.array([h for h, _ in spots], float)[on]]
    for h, line in [*contours, (0.0, land.boundary)]:
        xy = shapely.get_coordinates(shapely.segmentize(shapely.transform(line, metres), STEP_M))
        places.append(xy)
        heights.append(np.full(len(xy), float(h)))
    places, heights = np.round(np.concatenate(places), 3), np.concatenate(heights)
    first = np.unique(places, axis=0, return_index=True)[1]
    places, heights, spot = places[first], heights[first], first < on.sum()
    shapes, corners = triangulate(places)

    lon, lat = W + np.arange(CELLS + 1) / CELLS, N - np.arange(CELLS + 1) / CELLS
    rows, cols = np.flatnonzero((lat >= y0) & (lat <= y1)), np.flatnonzero((lon >= x0) & (lon <= x1))
    r, c = (i.ravel() for i in np.meshgrid(rows, cols, indexing='ij'))
    on_land = shapely.contains_xy(land, lon[c], lat[r])
    r, c = r[on_land], c[on_land]
    found = heights_at(metres(np.column_stack([lon[c], lat[r]])), shapes, corners, places, heights)
    if np.isnan(found).any():
        raise SystemExit(f'{np.isnan(found).sum()} posts on land have no height')
    g = np.full((CELLS + 1, CELLS + 1), np.nan)
    g[r, c] = np.maximum(found, 0)

    top = spot & summits(corners, heights)
    for (x, y), h in zip(places[top], heights[top]):
        x, y = x / kx * CELLS, (N - S) * CELLS - y / ky * CELLS                          # its column and row
        around = [(i, j) for i in (int(y), int(y) + 1) for j in (int(x), int(x) + 1) if not np.isnan(g[i, j])]
        if around:
            near = min(around, key=lambda p: ((p[0] - y) * ky) ** 2 + ((p[1] - x) * kx) ** 2)
            g[near] = max(g[near], h)
    return np.nan_to_num(g).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True, help='e.g. S32E159')
    ap.add_argument('--vectors', required=True, help="the cell's vectors JSON: its sea is the coast")
    ap.add_argument('--prefix', required=True, help='path prefix of the raw files')
    ap.add_argument('--out', required=True, help='output .f32 path')
    a = ap.parse_args()
    bbox = catalogue.bounds(a.id)
    nsw.fetch(bbox, a.prefix, LAYERS)
    contours, spots = ([(p['elevation'], g) for p, g in nsw.read(a.prefix, layer)] for layer in ('contour', 'spotheight'))
    if not contours or not spots:
        raise SystemExit(f'{a.id}: the elevation service has {len(contours)} contours and {len(spots)} spot heights here')
    with open(a.vectors) as fh:
        land = land_of(json.load(fh))
    g = grid(bbox, land, contours, spots)
    g.tofile(a.out)
    print(json.dumps({'id': a.id, 'min': float(g.min()), 'max': float(g.max()), 'heights': SOURCE,
                      'contours': len(contours), 'spotHeights': len(spots), 'postsAboveSea': int((g > 0).sum())}))


if __name__ == '__main__':
    main()
