"""The hydro brick: the water of one cell, from the hydrography of every state built in it.

A state's hydrography comes in through its adapter, `hydro_<source>.py` (core 13.4). The adapter
fetches the source's raw layers for a cell and maps them into the fixed classes below. This
module then treats every source the same way:

- it clips to the cell, and in a cell shared by two built states to each state's zone (core 12.2);
- it drops water areas under MIN_WATER_AREA_M2 and simplifies with the source's own tolerances;
- it marks a lake salt where OSM salt water covers at least OSM_SALT_SHARE of it, unless its source calls the
  lake perennial (New South Wales's coastal lakes);
- it marks a lake or a river area dry where its source calls it mainly dry;
- it adds the OSM lakes that no state source maps (osm_only_lakes);
- it leaves a named watercourse unnamed where it runs inside a lake, so no label floats on a lake;
- it quantises to the file grid.

With one source and no zones the result is the same, byte for byte, as Victoria's loader before the
split (the golden test, pipeline/golden.py).
"""
import importlib
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from typing import NamedTuple

from shapely.geometry import box, Point
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

from vecgeom import dp_simplify, m_per_deg, q

# Water-line classes (src/shared/vectorcodec.ts)
W_RIVER, W_STREAM, W_CHANNEL, W_CONNECTOR = 0, 1, 2, 3
# Water-area classes (src/shared/vectorcodec.ts AC). Class 1 is the sea, from the OSM coastline
# (prepare_vectors.sea_areas). Salt lakes and salt pans are lakes that are also marked salt.
A_LAKE, A_RIVER, A_WETLAND = 0, 2, 3
# How long a water area holds water, where its source says so (Area.water)
PERENNIAL, MAINLY_DRY = 'perennial', 'mainly dry'
# Water point classes (src/shared/vector.ts)
P_WATERFALL, P_RAPID, P_SPRING = 10, 11, 12

MIN_WATER_AREA_M2 = 150.0
OSM_AREA_TOL_M = 3.0          # simplification of the OSM lakes added where no state source maps water
OSM_SALT_SHARE = 0.5          # a lake is salt where at least this share of it lies in OSM salt water
LAKE_INSET_M = 10.0           # a named watercourse loses its name where it runs more than this far inside a lake
OSM_LAKE_MIN_M2 = 10000.0     # OSM lakes from 1 ha up can fill a gap in the state sources
OSM_LAKE_COVER_SHARE = 0.2    # ... when state water covers less than this share of one
OSM_LAKE_FLAT_SHARE = 0.3     # ... and state flood flats no more than this share

# Source id -> adapter module. A state session adds its own line here (core 13.2).
ADAPTERS = {
    'vicmap': 'hydro_vicmap',
    'nswhydro': 'hydro_nswhydro',
}


def adapter(source_id):
    """The adapter module of a hydro source."""
    return importlib.import_module(ADAPTERS[source_id])


class Area(NamedTuple):
    """One water area of a source. An adapter whose source does not say how long its lakes hold water gives a
    plain tuple of the first four."""
    cls: int          # A_*
    salt: bool        # the source types it as salt
    name: str
    geom: object      # shapely polygon
    water: str = ''   # PERENNIAL or MAINLY_DRY; '' where the source says neither


@dataclass
class HydroInput:
    """One state source's water for one cell, mapped into the fixed classes by its adapter."""
    source: str          # source id, e.g. 'vicmap': its key in meta.sources and its credit id
    state: str           # the state whose water this is, e.g. 'VIC' (core 12.2)
    line_tol_m: float    # Douglas-Peucker tolerance for its lines, from the source's scale
    area_tol_m: float    # ... for its areas
    lines: list = field(default_factory=list)   # (cls W_*, name, hier 0-2, shapely line), in source order
    areas: list = field(default_factory=list)   # Area, or its first four as a tuple, in source order
    flats: list = field(default_factory=list)   # shapely polygons: flood flats, not drawn; OSM lakes on them are not added
    points: list = field(default_factory=list)  # (poi P_*, name, lon, lat)


def title_case(s):
    """'MURRAY RIVER' -> 'Murray River' (McKenzie, O'Brien, Wal-Wal), for sources that name in capitals."""
    if not s:
        return ''
    out = []
    for w in s.split(' '):
        if not w:
            continue
        lw = w.lower()
        if lw.startswith('mc') and len(w) > 3:
            out.append('Mc' + lw[2].upper() + lw[3:])
        else:
            parts = lw.split("'")
            parts = [p[:1].upper() + p[1:] for p in parts]
            ww = "'".join(parts)
            ww = '-'.join(p[:1].upper() + p[1:] for p in ww.split('-'))
            out.append(ww)
    return ' '.join(out)


def salt_share(pg, salt_polys):
    """Share of polygon pg inside the union of salt_polys (same units)."""
    if not salt_polys or pg.area <= 0:
        return 0.0
    return unary_union(salt_polys).intersection(pg).area / pg.area


def split_at_lakes(line, lakes):
    """A line cut where it enters the lakes (polygons, same units): [(piece, inside a lake?), ...]."""
    if not lakes:
        return [(line, False)]
    lk = unary_union(lakes)
    if not line.intersects(lk):
        return [(line, False)]
    out = []
    for g, inside in ((line.intersection(lk), True), (line.difference(lk), False)):
        parts = [pt for pt in (getattr(g, 'geoms', None) or [g]) if pt.geom_type == 'LineString' and not pt.is_empty]
        if len(parts) > 1:
            m = linemerge(parts)
            parts = [m] if m.geom_type == 'LineString' else list(m.geoms)
        out.extend((pt, inside) for pt in parts)
    return out


def osm_only_lakes(osm_lakes, cover, sea, rect, min_area, flats=(), pond_min_area=None):
    """The OSM lakes that no state source maps, such as the coastal lagoons Vicmap leaves to the sea
    (Mallacoota Inlet, Sydenham Inlet): [(polygon, name, salt?), ...].

    cover: every state water piece drawn in the cell. Within the cell, an OSM lake is left out when
    state water covers at least OSM_LAKE_COVER_SHARE of it; what the coastline already makes sea is
    cut off. One that the state's flood flats (flats: not drawn) cover more than OSM_LAKE_FLAT_SHARE
    of is not added: the source calls it a flat that is only sometimes under water (Lake Buloke).
    Bigger lakes go first and count as covered for the rest, so a lagoon mapped both whole and in
    parts is not drawn twice. min_area is in the units of the geometries (square degrees). Salt ponds
    ('pond' set) are drawn as salt pans: from pond_min_area up (when given; the ponds of a saltworks
    are small), and whatever flood flats lie under them, since a salt pan is only sometimes wet anyway."""
    cover = list(cover)
    tree = STRtree(cover) if cover else None
    flats = list(flats)
    flat_tree = STRtree(flats) if flats else None
    added = []
    for lk in sorted(osm_lakes, key=lambda lk: -lk['g'].area):
        pond = lk.get('pond', False)
        least = pond_min_area if pond and pond_min_area is not None else min_area
        g = lk['g'].intersection(rect)
        if g.is_empty or g.area < least:
            continue
        near = [cover[i] for i in tree.query(g, predicate='intersects')] if tree is not None else []
        near += [a for a, _, _ in added if a.intersects(g)]
        if near and unary_union(near).intersection(g).area >= OSM_LAKE_COVER_SHARE * g.area:
            continue
        near_flats = [flats[i] for i in flat_tree.query(g, predicate='intersects')] if flat_tree is not None and not pond else []
        if near_flats and unary_union(near_flats).intersection(g).area > OSM_LAKE_FLAT_SHARE * g.area:
            continue
        if sea is not None and not sea.is_empty:
            g = g.difference(sea)
        for pg in (getattr(g, 'geoms', None) or [g]):
            if pg.geom_type == 'Polygon' and pg.area >= least:
                added.append((pg, lk['n'], lk['s']))
    return added


def _rings(pg, tol_deg):
    """Simplified, quantised rings of polygon pg, or None when nothing drawable is left."""
    pg2 = pg.simplify(tol_deg, preserve_topology=True)
    if pg2.is_empty or pg2.geom_type != 'Polygon':
        return None
    rings = [list(pg2.exterior.coords)] + [list(r.coords) for r in pg2.interiors]
    rings = [[(q(x), q(y)) for x, y in r[:-1]] for r in rings if len(r) >= 4]
    if not rings or len(rings[0]) < 3:
        return None
    return rings


def load_hydro(sources, W, S, E, N, lat0, osm_salt=(), osm_lakes=(), sea=None, zones=None):
    """Water lines, areas and points of the cell from every state source: (lines, areas, pois).

    sources: HydroInput per built state, in catalogue order. zones: {state: polygon} in a cell shared
    by two built states (core 12.2), each state's source clipped to its own zone; None or {} elsewhere,
    where each source covers the whole cell. osm_salt and osm_lakes: OSM water (load_osm_water). sea:
    the cell's sea (sea_polygon), cut off the OSM lakes. The app draws lakes over the watercourses,
    which hides a river's course across a lake; its name is also left off there."""
    rect = box(W, S, E, N)
    kx, ky = m_per_deg(lat0)
    zones = zones or {}
    missing = [src.state for src in sources if zones and src.state not in zones]
    if missing:
        raise ValueError(f'the zones file has no zone for {", ".join(missing)}')
    zones = {st: z.intersection(rect) for st, z in zones.items()}  # a zone never reaches past the cell
    areas = []
    lakes = []   # class-0 pieces as drawn (shapely, degrees): watercourses lose their names inside them
    cover = []   # every state water piece drawn, whatever its class
    flats = []   # state flood flats (not drawn): OSM water on them is not added (osm_only_lakes)
    salt_tree = STRtree(osm_salt) if osm_salt else None
    from_osm = 0
    for src in sources:
        clip = zones.get(src.state, rect)
        for g in src.flats:
            g = (g if g.is_valid else g.buffer(0)).intersection(clip)
            if not g.is_empty:
                flats.append(g)
        for cls, salt, name, g, water in (Area(*a) for a in src.areas):
            if not g.is_valid:
                g = g.buffer(0)
            g = g.intersection(clip)
            if g.is_empty:
                continue
            polys = [g] if g.geom_type == 'Polygon' else [gg for gg in getattr(g, 'geoms', []) if gg.geom_type == 'Polygon']
            for pg in polys:
                if pg.area * kx * ky < MIN_WATER_AREA_M2:
                    continue
                rings = _rings(pg, src.area_tol_m / ky)
                if rings is None:
                    continue
                piece_salt = salt
                if cls == A_LAKE and not salt and water != PERENNIAL and salt_tree is not None:
                    near = [osm_salt[i] for i in salt_tree.query(pg, predicate='intersects')]
                    if near and salt_share(pg, near) >= OSM_SALT_SHARE:
                        piece_salt = True
                        from_osm += 1
                area = {'c': cls, 'n': name, 'r': rings}
                if piece_salt:
                    area['s'] = 1
                if cls in (A_LAKE, A_RIVER) and water == MAINLY_DRY:
                    area['d'] = 1
                areas.append(area)
                cover.append(pg)
                if cls == A_LAKE:
                    lakes.append(pg)
    # lakes no state source maps, from OSM
    from_osm_lakes = osm_only_lakes(osm_lakes, cover, sea, rect, OSM_LAKE_MIN_M2 / (kx * ky), flats,
                                    MIN_WATER_AREA_M2 / (kx * ky))
    for pg, name, salt_osm in from_osm_lakes:
        rings = _rings(pg, OSM_AREA_TOL_M / ky)
        if rings is None:
            continue
        area = {'c': A_LAKE, 'n': name, 'r': rings}
        if salt_osm:
            area['s'] = 1
        areas.append(area)
        lakes.append(pg)
    if from_osm_lakes:
        named = sorted({n for _, n, _ in from_osm_lakes if n})
        print(f'OSM lakes: {len(from_osm_lakes)} pieces ({sum(pg.area for pg, _, _ in from_osm_lakes) * kx * ky / 1e6:.1f} km2) '
              f'that no state source maps, added{": " + ", ".join(named[:12]) if named else ""}', file=sys.stderr)
    # watercourses
    lake_tree = STRtree(lakes) if lakes else None
    insets = {}

    def inset(i):  # lake i shrunk by LAKE_INSET_M (may be empty for a narrow one)
        if i not in insets:
            insets[i] = lakes[i].buffer(-LAKE_INSET_M / ky)
        return insets[i]

    unnamed = 0
    lines = []
    for src in sources:
        clip = zones.get(src.state, rect)
        lines_by_key = defaultdict(list)
        for cls, name, hier, g in src.lines:
            lines_by_key[(cls, name, hier)].append(g)
        for (cls, name, hier), geoms in lines_by_key.items():
            merged = linemerge(geoms)
            parts = [merged] if merged.geom_type == 'LineString' else list(merged.geoms)
            for part in parts:
                clipped = part.intersection(clip)
                if clipped.is_empty:
                    continue
                pieces = [clipped] if clipped.geom_type == 'LineString' else [gg for gg in getattr(clipped, 'geoms', []) if gg.geom_type == 'LineString']
                for pc in pieces:
                    cut = [(pc, False)]
                    if name and lake_tree is not None:
                        near = [inset(i) for i in lake_tree.query(pc, predicate='intersects')]
                        cut = split_at_lakes(pc, [lk for lk in near if not lk.is_empty])
                    for sub, inside in cut:
                        pts = dp_simplify(list(sub.coords), src.line_tol_m, lat0)
                        if len(pts) < 2:
                            continue
                        unnamed += inside
                        lines.append({'c': cls, 'n': '' if inside else name, 'h': hier, 'p': [(q(x), q(y)) for x, y in pts]})
    dry = [a['c'] for a in areas if a.get('d')]
    print(f'Lakes: {len(lakes)} lake pieces, {sum(1 for a in areas if a.get("s"))} salt ({from_osm} of them from '
          f'{len(osm_salt)} OSM salt areas), {dry.count(A_LAKE)} mainly dry; {dry.count(A_RIVER)} mainly dry river '
          f'areas; {unnamed} named watercourse pieces inside lakes left unnamed', file=sys.stderr)
    pois = []
    for src in sources:
        zone = zones.get(src.state)
        for cid, name, x, y in src.points:
            if W <= x <= E and S <= y <= N and (zone is None or zone.covers(Point(x, y))):
                pois.append({'t': cid, 'lon': x, 'lat': y, 'name': name, 'ele': None})
    return lines, areas, pois
