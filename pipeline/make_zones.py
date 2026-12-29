#!/usr/bin/env python3
"""Make the zones file of a cell shared by two or more built states (docs/BUILD_BLUEPRINT.md 12.2).

  python pipeline/make_zones.py --id S36E146 --boundaries work/boundaries/states.geojson

--boundaries: an official state boundary dataset as GeoJSON in longitude/latitude, one or more features per state
with properties.state set to the catalogue's state code (VIC, NSW, ...). Candidates (12.2): the ABS state and
territory boundaries, or Geoscape Administrative Boundaries. Natural Earth is not accurate enough.

Writes pipeline/zones/<ID>.geojson: one feature per state that shares the cell and has a hydro adapter, which
build_region.py passes to prepare_vectors.py (--zones). Each state's water is then used only inside its zone.

The zones split the cell with no gap and no overlap:
- a state's land is its zone (rule 1 of 12.2; a river on the border goes with the land the boundary gives it to);
- the rest of the cell (the sea, land of states that are not built, gaps in the dataset) goes to the nearest of
  those states' land: Voronoi cells of points every BOUNDARY_STEP_DEG along each state's coast and other outer
  borders. Where two built states meet, the line between them is not sampled, so the sea between their coasts
  is split by distance from the coasts alone.
"""
import argparse, json, os, sys

import shapely
from shapely.geometry import MultiPoint, box, mapping, shape
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import catalogue  # noqa: E402
from vecgeom import m_per_deg  # noqa: E402

WINDOW_DEG = 0.25         # land this far around the cell is seen when the rest of it is split by distance
BOUNDARY_STEP_DEG = 0.001  # ~100 m between the boundary points of the distance split
DIGITS = 7                 # 1 cm


def _polygonal(g):
    """Only the polygons of a geometry (intersections can leave lines and points on shared edges)."""
    if g.is_empty:
        return g
    if g.geom_type in ('Polygon', 'MultiPolygon'):
        return g
    parts = [p for p in getattr(g, 'geoms', []) if p.geom_type in ('Polygon', 'MultiPolygon')]
    return unary_union(parts) if parts else shapely.Polygon()


def zones_for(polys, W, S, E, N, states):
    """{state: zone polygon} for the cell W..E, S..N. polys: {state: official land polygon}; states: the built
    states that share the cell, in catalogue order (the first wins where two official polygons overlap)."""
    rect = box(W, S, E, N)
    m = WINDOW_DEG
    window = box(W - m, S - m, E + m, N + m)
    land = {s: _polygonal(shapely.make_valid(polys[s]).intersection(window)) if s in polys else shapely.Polygon() for s in states}
    zones, taken = {}, shapely.Polygon()
    for s in states:
        z = _polygonal(land[s].intersection(rect).difference(taken))
        zones[s] = z
        taken = unary_union([taken, z])
    rest = _polygonal(rect.difference(taken))
    if rest.is_empty or rest.area < 1e-14:
        return zones
    # the distance split: sample each state's outer boundary (not its line with another built state, nor the
    # window's edges), and give every Voronoi cell to the state its point belongs to
    pts, owner, seen = [], [], set()
    frame = window.exterior.buffer(1e-9)
    for s in states:
        if land[s].is_empty:
            continue
        others = unary_union([land[t] for t in states if t != s and not land[t].is_empty]) if len(states) > 1 else shapely.Polygon()
        edge = land[s].boundary.difference(frame)
        if not others.is_empty:
            edge = edge.difference(others.buffer(1e-7))
        if edge.is_empty:
            continue
        for x, y in shapely.get_coordinates(shapely.segmentize(edge, BOUNDARY_STEP_DEG)):
            k = (round(x, 9), round(y, 9))
            if k in seen:
                continue
            seen.add(k)
            pts.append((x, y))
            owner.append(s)
    if not pts:
        raise SystemExit('no state land near the cell: the boundaries do not cover it')
    cells = shapely.voronoi_polygons(MultiPoint(pts), extend_to=window, ordered=True).geoms
    for s in states:
        near = unary_union([c for c, o in zip(cells, owner) if o == s])
        zones[s] = _polygonal(unary_union([zones[s], rest.intersection(near)]).intersection(rect))
    # whatever the Voronoi edges leave over (float slivers) goes to the first state
    left = _polygonal(rect.difference(unary_union(list(zones.values()))))
    if not left.is_empty:
        zones[states[0]] = _polygonal(unary_union([zones[states[0]], left]))
    # and no overlap: later states give way to earlier ones
    taken = shapely.Polygon()
    for s in states:
        zones[s] = _polygonal(zones[s].difference(taken))
        taken = unary_union([taken, zones[s]])
    return zones


def read_boundaries(path):
    """{state: polygon} from a GeoJSON of state boundaries (properties.state)."""
    with open(path) as fh:
        fc = json.load(fh)
    parts = {}
    for f in fc['features']:
        parts.setdefault(f['properties']['state'], []).append(shapely.make_valid(shape(f['geometry'])))
    return {s: unary_union(g) for s, g in parts.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True)
    ap.add_argument('--boundaries', required=True, help='official state boundaries, GeoJSON, properties.state')
    ap.add_argument('--out', help='default pipeline/zones/<ID>.geojson')
    a = ap.parse_args()
    cat = catalogue.load()
    cell = catalogue.cell(a.id, cat)
    states = [s for s, _ in catalogue.hydro_sources(cell, cat)]
    if len(states) < 2:
        raise SystemExit(f'{a.id}: only {" ".join(states) or "no state"} built here: a zones file is needed only in a '
                         f'cell shared by two built states')
    W, S, E, N = catalogue.bounds(a.id)
    zones = zones_for(read_boundaries(a.boundaries), W, S, E, N, states)
    kx, ky = m_per_deg((S + N) / 2)
    feats = []
    for s in states:
        z = shapely.set_precision(zones[s], 10 ** -DIGITS) if not zones[s].is_empty else zones[s]
        km2 = z.area * kx * ky / 1e6
        print(f'{a.id} {s}: zone {km2:,.1f} km2 (catalogue land {cell["land"].get(s, 0):,} km2)', file=sys.stderr)
        if z.is_empty:
            print(f'  {s} has no land in the cell by these boundaries: check the catalogue (12.4)', file=sys.stderr)
        feats.append({'type': 'Feature', 'properties': {'state': s, 'km2': round(km2, 1)}, 'geometry': mapping(z)})
    out = a.out or os.path.join(HERE, 'zones', f'{a.id}.geojson')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w') as fh:
        json.dump({'type': 'FeatureCollection', 'cell': a.id, 'boundaries': os.path.basename(a.boundaries), 'features': feats}, fh)
        fh.write('\n')
    print(out)


if __name__ == '__main__':
    main()
