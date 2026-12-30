#!/usr/bin/env python3
"""Prepare vector layers for one region file.

Inputs
  * OpenStreetMap .osm.pbf (roads, tracks, paths, the coastline + a few walker POIs)
  * the state hydrography of every state built in the cell, through its adapter
    (hydro_<source>.py: watercourses, water areas, points), drawn by the hydro brick (hydro.py)

Output: a compact JSON consumed by encode_region.ts

Only real, mapped features are used.  Nothing is derived from elevation.

Roads/tracks keep their topology: ways are cut at junction nodes into edges
that share node indices, so the phone can route on them.  Edges that cross the
region boundary are kept whole (one node outside), and the nodes on both sides
of the boundary are never simplified away, so the same two vertices appear in
both neighbouring region files and routes join up across edges.
"""
import argparse, heapq, json, math, sys
from collections import defaultdict

import osmium
from shapely.geometry import shape, box, LineString, Point, Polygon, MultiPolygon, GeometryCollection, MultiLineString
from shapely.ops import linemerge, polygonize, unary_union
from shapely.strtree import STRtree
from shapely.validation import make_valid
from shapely import wkb as shapely_wkb

import hydro
from vecgeom import COORD_SCALE, dp_simplify, m_per_deg, q  # noqa: F401  (COORD_SCALE, m_per_deg: also used by tools/checks)

OSM_TOL_M = 2.0        # Douglas-Peucker tolerance for roads/tracks (OSM traces are +-5 m)

# ---------------------------------------------------------------- OSM classes
# class ids shared with src/shared/vector.ts
C_MOTORWAY, C_TRUNK, C_PRIMARY, C_SECONDARY, C_TERTIARY, C_MINOR, C_SERVICE, C_TRACK, C_PATH, C_FOOTWAY, C_CYCLEWAY, C_BRIDLEWAY, C_STEPS = range(13)
HW_CLASS = {
    'motorway': C_MOTORWAY, 'motorway_link': C_MOTORWAY,
    'trunk': C_TRUNK, 'trunk_link': C_TRUNK,
    'primary': C_PRIMARY, 'primary_link': C_PRIMARY,
    'secondary': C_SECONDARY, 'secondary_link': C_SECONDARY,
    'tertiary': C_TERTIARY, 'tertiary_link': C_TERTIARY,
    'unclassified': C_MINOR, 'residential': C_MINOR, 'living_street': C_MINOR, 'road': C_MINOR,
    'service': C_SERVICE, 'track': C_TRACK,
    'path': C_PATH, 'footway': C_FOOTWAY, 'pedestrian': C_FOOTWAY,
    'cycleway': C_CYCLEWAY, 'bridleway': C_BRIDLEWAY, 'steps': C_STEPS,
}
DROP_FOOTWAY = {'sidewalk', 'crossing', 'traffic_island', 'access_aisle'}
DROP_SERVICE = {'driveway', 'parking_aisle', 'drive-through', 'drive_through'}
SAC = {'hiking': 1, 'mountain_hiking': 2, 'demanding_mountain_hiking': 3, 'alpine_hiking': 4,
       'demanding_alpine_hiking': 5, 'difficult_alpine_hiking': 6}
UNPAVED = {'unpaved', 'gravel', 'dirt', 'ground', 'compacted', 'fine_gravel', 'grass', 'earth', 'mud', 'sand',
           'rock', 'pebblestone', 'woodchips', 'grass_paver'}

# flags
F_BRIDGE, F_TUNNEL, F_NOFOOT, F_UNPAVED, F_PRIVATE, F_FORD = 1, 2, 4, 8, 16, 32

POI_TYPES = {  # (key, value) -> poi class id (src/shared/vector.ts)
    ('natural', 'peak'): 1, ('natural', 'saddle'): 2, ('natural', 'cave_entrance'): 3,
    ('tourism', 'alpine_hut'): 4, ('tourism', 'wilderness_hut'): 4, ('amenity', 'shelter'): 5,
    ('tourism', 'camp_site'): 6, ('amenity', 'drinking_water'): 7, ('tourism', 'viewpoint'): 8,
    ('amenity', 'toilets'): 9,
}


def classify_way(t):
    hw = t.get('highway')
    if hw not in HW_CLASS:
        return None
    if hw == 'footway' and t.get('footway') in DROP_FOOTWAY:
        return None
    if hw == 'service' and t.get('service') in DROP_SERVICE:
        return None
    if t.get('area') == 'yes' or t.get('indoor') == 'yes':
        return None
    access = t.get('access')
    foot = t.get('foot')
    if hw == 'service' and access in ('private', 'no') and foot not in ('yes', 'designated', 'permissive'):
        return None  # private driveways / yards
    return way_attrs(t)


# Ways left off the map to keep it small and uncluttered, but which walkers use: car-park aisles,
# driveways, sidewalks, crossings and pedestrian areas (walked along their outline).  They are kept
# only where they join walkable networks that are otherwise separate (bridge_links), e.g. a trail
# that starts from a car-park aisle rather than from the road, or where they save a long way round
# (shortcut_links), e.g. a campground whose roads meet the entrance road only through the car park.
LINK_SERVICE = {'parking_aisle', 'driveway'}
LINK_AREA = {'pedestrian', 'footway', 'path'}
LINK_MAX_M = 500.0     # how far a link may reach out from a network (a join is at most twice this)
SHORTCUT_MAX_M = 500.0     # a short cut is at most this long between the two network points it joins
SHORTCUT_SAVE_M = 1000.0   # ... and walking round without it is longer than that by more than this
NO_SHORTCUT = {'driveway'}  # often private ground: kept only where it joins otherwise separate networks


def link_kind(t):
    """The kind of a link way: its service= or footway= value, or '<highway> area'."""
    hw = t.get('highway')
    if hw == 'service' and t.get('service') in LINK_SERVICE:
        return t.get('service')
    if hw == 'footway' and t.get('footway') in DROP_FOOTWAY:
        return t.get('footway')
    return f'{hw} area'


def classify_link(t):
    hw = t.get('highway')
    if hw not in HW_CLASS or t.get('indoor') == 'yes':
        return None
    if not ((hw == 'service' and t.get('service') in LINK_SERVICE)
            or (hw == 'footway' and t.get('footway') in DROP_FOOTWAY)
            or (hw in LINK_AREA and t.get('area') == 'yes')):
        return None
    attrs = way_attrs(t)
    if attrs[1] & (F_NOFOOT | F_PRIVATE):
        return None
    return attrs


def way_attrs(t):
    hw = t.get('highway')
    access = t.get('access')
    foot = t.get('foot')
    cls = HW_CLASS[hw]
    flags = 0
    if t.get('bridge') not in (None, 'no'):
        flags |= F_BRIDGE
    if t.get('tunnel') not in (None, 'no'):
        flags |= F_TUNNEL
    if t.get('ford') not in (None, 'no'):
        flags |= F_FORD
    if t.get('surface') in UNPAVED or (cls == C_TRACK and t.get('surface') is None):
        flags |= F_UNPAVED
    walk_ok_tags = foot in ('yes', 'designated', 'permissive')
    if cls == C_MOTORWAY or foot in ('no', 'private', 'use_sidepath') or (access in ('no',) and not walk_ok_tags):
        flags |= F_NOFOOT
    if access in ('private', 'customers', 'permit') and not walk_ok_tags:
        flags |= F_PRIVATE
    name = t.get('name') or t.get('ref') or ''
    sac = SAC.get(t.get('sac_scale'), 0)
    return cls, flags, name, sac


class Collector(osmium.SimpleHandler):
    pass


def load_osm(path, W, S, E, N):
    ways = []        # (attrs, [(node_id, lon, lat), ...])
    links = []       # (attrs, run, kind): walkable link ways left off the map unless they join
                     # networks or save a long way round (bridge_links, shortcut_links)
    coast = []       # natural=coastline ways, [(lon, lat), ...] in way order (land on the left)
    pois = []
    fp = osmium.FileProcessor(path).with_locations().with_filter(osmium.filter.KeyFilter('highway', 'natural', 'tourism', 'amenity'))
    for o in fp:
        if o.is_node():
            t = o.tags
            if t.get('shelter_type') == 'public_transport' or t.get('highway') == 'bus_stop':
                continue
            for (k, v), cid in POI_TYPES.items():
                if t.get(k) == v:
                    lon, lat = o.location.lon, o.location.lat
                    if W <= lon <= E and S <= lat <= N:
                        ele = t.get('ele')
                        try:
                            ele = float(str(ele).replace('m', '').strip()) if ele else None
                        except ValueError:
                            ele = None
                        pois.append({'t': cid, 'lon': lon, 'lat': lat, 'name': t.get('name') or '', 'ele': ele})
                    break
            continue
        if not o.is_way():
            continue
        t = o.tags
        if t.get('natural') == 'coastline':
            try:
                coast.append([(n.location.lon, n.location.lat) for n in o.nodes])
            except osmium.InvalidLocationError:
                pass
            continue
        if 'highway' not in t:
            if t.get('shelter_type') == 'public_transport':
                continue
            # huts / campsites / shelters mapped as areas -> centroid POI
            for (k, v), cid in POI_TYPES.items():
                if t.get(k) == v and len(o.nodes) >= 3:
                    try:
                        xs = [n.location.lon for n in o.nodes]
                        ys = [n.location.lat for n in o.nodes]
                    except osmium.InvalidLocationError:
                        break
                    lon, lat = sum(xs) / len(xs), sum(ys) / len(ys)
                    if W <= lon <= E and S <= lat <= N:
                        pois.append({'t': cid, 'lon': lon, 'lat': lat, 'name': t.get('name') or '', 'ele': None})
                    break
            continue
        c = classify_way(t)
        kind = None
        if c is None:
            c = classify_link(t)
            if c is None:
                continue
            kind = link_kind(t)
        try:
            nodes = [(n.ref, n.location.lon, n.location.lat) for n in o.nodes]
        except osmium.InvalidLocationError:
            continue
        for run in cut_runs(nodes, W, S, E, N):
            if kind is None:
                ways.append((c, run))
            else:
                links.append((c, run, kind))
    return ways, pois, links, coast


def is_osm_salt(t):
    """Is this OSM area salt water: a salt evaporation pond, or water or a wetland tagged salt=yes?"""
    if t.get('landuse') == 'salt_pond':
        return True
    return t.get('salt') == 'yes' and (t.get('natural') in ('water', 'wetland') or 'water' in t)


RIVER_WATER = {'river', 'canal', 'stream', 'ditch', 'drain', 'rapids'}  # OSM water=* kinds Vicmap draws as lines


def is_osm_water(t):
    """Is this OSM area open water that is there all year?  Water tagged intermittent or seasonal is left out,
    like the flood flats Vicmap leaves to flat_sti: in the Mallee and the Wimmera it is mostly lake beds that
    are dry in most years."""
    return t.get('natural') == 'water' and t.get('intermittent') != 'yes' and t.get('seasonal', 'no') == 'no'


def is_osm_lake(t):
    """Can this OSM area fill a gap in Vicmap: standing water that is there all year, not a river or canal?"""
    return is_osm_water(t) and t.get('water') not in RIVER_WATER


def is_osm_salt_pond(t):
    """Is this OSM area a salt evaporation pond (landuse=salt_pond), in use or disused?  Where Vicmap leaves
    one out it is drawn as a salt pan (osm_only_lakes): the old saltworks east of Lara, 129 disused ponds."""
    return t.get('landuse') == 'salt_pond'


def load_osm_water(path, W, S, E, N):
    """OSM water areas reaching into the cell, in one pass: (salt, lakes, rivers).  salt: salt water (is_osm_salt) as
    shapely geometries in degrees, for marking salt lakes (intermittent ones too).  lakes: lakes, lagoons and
    ponds that hold water all year (is_osm_lake) and salt ponds (is_osm_salt_pond), as {'g': geometry,
    'n': name, 's': salt?, 'pond': salt pond?}, for the water bodies Vicmap does not map (osm_only_lakes).
    rivers: the other open water, rivers and canals, as shapely geometries (hydro.stretch_to_sea).
    Multipolygons (Lake Tyrrell) are assembled from their member ways; one whose members are not all in the
    extract is skipped."""
    fab = osmium.geom.WKBFactory()
    rect = box(W, S, E, N)
    salt, lakes, rivers = [], [], []
    flt = osmium.filter.TagFilter(('salt', 'yes'), ('landuse', 'salt_pond'), ('natural', 'water'))
    for o in osmium.FileProcessor(path).with_areas(flt).with_filter(flt):
        if not o.is_area():
            continue
        t = o.tags
        is_salt = is_osm_salt(t)
        is_lake = is_osm_lake(t)
        is_pond = is_osm_salt_pond(t)
        if not (is_salt or is_osm_water(t)):
            continue
        try:
            g = shapely_wkb.loads(fab.create_multipolygon(o), hex=True)
        except (RuntimeError, ValueError, osmium.InvalidLocationError):
            continue
        if not g.is_valid:
            g = make_valid(g)
        if g.is_empty or not g.intersects(rect):
            continue
        if is_salt:
            salt.append(g)
        if is_lake or is_pond:
            lakes.append({'g': g, 'n': t.get('name') or '', 's': is_salt, 'pond': is_pond})
        elif is_osm_water(t):
            rivers.append(g)
    return salt, lakes, rivers


def cut_runs(nodes, W, S, E, N):
    """Pieces of one way that belong in this region: runs of inside nodes plus one
    outside neighbour on each side.  nodes: [(node_id, lon, lat), ...]."""
    inside = [W <= x <= E and S <= y <= N for _, x, y in nodes]
    if not any(inside):
        # a way can still cross the region without a node inside: test segments
        rect = box(W, S, E, N)
        if not any(LineString([nodes[k][1:], nodes[k + 1][1:]]).intersects(rect) for k in range(len(nodes) - 1)):
            return []
        return [list(nodes)]  # keep whole way piece (rare: long segment through a corner)
    keep = [False] * len(nodes)
    for k, ins in enumerate(inside):
        if ins:
            keep[k] = True
            if k > 0:
                keep[k - 1] = True
            if k + 1 < len(nodes):
                keep[k + 1] = True
    runs, run = [], []
    for k, kp in enumerate(keep):
        if kp:
            run.append(nodes[k])
        elif run:
            if len(run) >= 2:
                runs.append(run)
            run = []
    if len(run) >= 2:
        runs.append(run)
    return runs


def at_edge(run, W, S, E, N):
    """Does this piece of a way reach the region's edge: has it a node outside the region, or on its
    boundary?  The region on the other side cuts a piece of the same way that reaches the same edge."""
    return any(not (W < x < E and S < y < N) for _, x, y in run)


def edge_links(links, W, S, E, N):
    """Leave out the link pieces that reach the region's edge, on both sides of it.  bridge_links and
    shortcut_links look at one region's networks, so the two regions either side of an edge could decide
    a link that crosses it differently, and the one that kept it would end it in a stub at the edge (its
    chain runs into the neighbour, which has nothing there).  Keeping them all on both sides instead would
    draw the sidewalks of every street that runs along a region edge (some 100 km in each Melbourne cell),
    while the rule here changes a handful of pieces: a link that joins networks only across the edge is
    rare, and one that seems to inside a region usually joins a way that the edge has cut.
    Returns the links inside the region, for bridge_links and shortcut_links, and the number left out."""
    inside = [l for l in links if not at_edge(l[1], W, S, E, N)]
    return inside, len(links) - len(inside)


def bridge_links(ways, links, lat0, max_m=LINK_MAX_M):
    """The pieces of link ways (car-park aisles, sidewalks, crossings ...) that join walkable
    networks which would otherwise be separate, shortest joins first.  Returns runs to add to ways.

    A multi-source Dijkstra over the link ways starts from every node a link shares with a
    walkable way, each wave labelled with that way's network, and reaches at most max_m out.
    Wherever two waves of different networks meet on a link edge, the path through that edge is
    the shortest link between the two networks.  Those joins are accepted shortest first while they
    still connect two different networks (Kruskal), so no more links are kept than needed.
    """
    kx, ky = m_per_deg(lat0)

    def metres(a, b):
        return math.hypot((a[1] - b[1]) * kx, (a[2] - b[2]) * ky)

    parent = {}

    def find(a):
        root = a
        while parent.setdefault(root, root) != root:
            root = parent[root]
        while parent[a] != root:
            parent[a], a = root, parent[a]
        return root

    for attr, run in ways:
        if attr[1] & (F_NOFOOT | F_PRIVATE):
            continue  # the phone does not route on these
        for k in range(1, len(run)):
            ra, rb = find(run[k - 1][0]), find(run[k][0])
            if ra != rb:
                parent[ra] = rb
    networks = {n: find(n) for n in parent}

    adj = defaultdict(list)  # node -> [(other node, metres, link index, segment index)]
    for li, link in enumerate(links):
        run = link[1]
        for k in range(1, len(run)):
            a, b = run[k - 1], run[k]
            L = metres(a, b)
            adj[a[0]].append((b[0], L, li, k))
            adj[b[0]].append((a[0], L, li, k))
    dist, label, pred, heap = {}, {}, {}, []
    for n in adj:
        if n in networks:
            dist[n], label[n], pred[n] = 0.0, networks[n], None
            heap.append((0.0, n))
    heapq.heapify(heap)
    while heap:
        d, n = heapq.heappop(heap)
        if d > dist[n]:
            continue
        for m, L, li, k in adj[n]:
            nd = d + L
            if nd <= max_m and nd < dist.get(m, math.inf):
                dist[m], label[m], pred[m] = nd, label[n], (n, li, k)
                heapq.heappush(heap, (nd, m))
    joins = []
    for li, link in enumerate(links):
        run = link[1]
        for k in range(1, len(run)):
            a, b = run[k - 1][0], run[k][0]
            if a in label and b in label and label[a] != label[b]:
                total = dist[a] + metres(run[k - 1], run[k]) + dist[b]
                if total <= 2 * max_m:
                    joins.append((total, a, b, li, k))
    joins.sort()
    merged = {}

    def top(a):
        while merged.get(a, a) != a:
            a = merged[a]
        return a

    keep = set()
    for _, a, b, li, k in joins:
        ra, rb = top(label[a]), top(label[b])
        if ra == rb:
            continue
        merged[ra] = rb
        keep.add((li, k))
        for n in (a, b):
            while pred[n] is not None:
                n, pli, pk = pred[n]
                keep.add((pli, pk))
    return kept_runs(links, keep)


def shortcut_links(ways, links, lat0, max_m=SHORTCUT_MAX_M, save_m=SHORTCUT_SAVE_M):
    """The pieces of link ways that are short cuts: where walking between two points of the
    network without the link would be more than save_m longer than along it.  The typical case is a
    campground whose own roads meet the entrance road only through the car park while a long loop
    walk also reaches it; another is a footpath that meets the road only at a crossing.

    `ways` already includes the bridges (bridge_links).  Candidates are the link paths of at most
    max_m between two nodes of the walkable network, driveways excepted (often private ground):
    a Dijkstra over the link ways from every network node they touch, stopping at the first network
    nodes it reaches.  They are judged shortest first, and each one kept joins the network before
    the next is judged, so of two parallel short cuts only one is kept.  Returns runs to add to ways.
    """
    kx, ky = m_per_deg(lat0)

    def metres(a, b):
        return math.hypot((a[1] - b[1]) * kx, (a[2] - b[2]) * ky)

    net = defaultdict(list)  # walkable network: node -> [(other node, metres)]
    pos = {}
    for attr, run in ways:
        if attr[1] & (F_NOFOOT | F_PRIVATE):
            continue
        for k in range(1, len(run)):
            a, b = run[k - 1], run[k]
            L = metres(a, b)
            net[a[0]].append((b[0], L))
            net[b[0]].append((a[0], L))
            pos[a[0]], pos[b[0]] = a, b
    ladj = defaultdict(list)  # link ways: node -> [(other node, metres, link index, segment index)]
    for li, link in enumerate(links):
        if len(link) > 2 and link[2] in NO_SHORTCUT:
            continue
        run = link[1]
        for k in range(1, len(run)):
            a, b = run[k - 1], run[k]
            L = metres(a, b)
            ladj[a[0]].append((b[0], L, li, k))
            ladj[b[0]].append((a[0], L, li, k))

    cands = []  # (metres along the links, network node, network node, [(link index, segment index)])
    for s in sorted(n for n in ladj if n in net):
        dist, pred, heap = {s: 0.0}, {s: None}, [(0.0, s)]
        while heap:
            d, n = heapq.heappop(heap)
            if d > dist[n]:
                continue
            if n != s and n in net:
                if s < n:  # each pair once
                    segs, m = [], n
                    while pred[m] is not None:
                        m, li, k = pred[m]
                        segs.append((li, k))
                    cands.append((d, s, n, segs))
                continue  # a path stops at the first network node it reaches
            for m, L, li, k in ladj[n]:
                nd = d + L
                if nd <= max_m and nd < dist.get(m, math.inf):
                    dist[m], pred[m] = nd, (n, li, k)
                    heapq.heappush(heap, (nd, m))
    cands.sort(key=lambda c: c[:3])

    def walk_within(a, b, limit):
        """Whether the network reaches b from a within `limit` metres (A* on straight-line distance)."""
        pb = pos[b]
        g = {a: 0.0}
        heap = [(metres(pos[a], pb), 0.0, a)]
        while heap:
            _, d, n = heapq.heappop(heap)
            if n == b:
                return True
            if d > g[n]:
                continue
            for m, L in net[n]:
                nd = d + L
                if nd < g.get(m, math.inf):
                    f = nd + metres(pos[m], pb)
                    if f <= limit:
                        g[m] = nd
                        heapq.heappush(heap, (f, nd, m))
        return False

    keep = set()
    for L, a, b, segs in cands:
        if walk_within(a, b, L + save_m):
            continue
        keep.update(segs)
        for li, k in segs:  # the short cut is part of the network from now on
            run = links[li][1]
            p, q = run[k - 1], run[k]
            d = metres(p, q)
            net[p[0]].append((q[0], d))
            net[q[0]].append((p[0], d))
            pos[p[0]], pos[q[0]] = p, q
    return kept_runs(links, keep)


def kept_runs(links, keep):
    """The kept segments {(link index, segment index)} of the link ways, as runs with their attributes."""
    out = []
    for li, link in enumerate(links):
        attr, run = link[0], link[1]
        cur = None
        for k in range(1, len(run)):
            if (li, k) in keep:
                cur = cur or [run[k - 1]]
                cur.append(run[k])
            elif cur:
                out.append((attr, cur))
                cur = None
        if cur:
            out.append((attr, cur))
    return out


# ---------------------------------------------------------------- sea, from the OSM coastline
SEA_CLS = 1            # water-area class of the sea (shared with src/shared/vectorcodec.ts AC.SEA)
SEA_TOL_M = 3.0        # coastline simplification
SEA_PIECES = 8         # the sea is split along the file's 8 x 8 vector chunk grid (encode_region.ts)


def sea_polygon(coast, W, S, E, N, lat0):
    """The sea inside the cell as one shapely geometry (None when no coastline crosses the cell).

    coast: coastline ways as [(lon, lat), ...] in way order.  OSM draws the coastline with the
    land on the left and the water on the right, so the cell is cut along the coastline into
    faces, and every coastline segment votes (by its length) with a test point 1 cm to its right
    for "sea" and 1 cm to its left for "land" in whichever face holds that point."""
    cell = box(W, S, E, N)
    kx, ky = m_per_deg(lat0)
    lines, segs = [], []
    for pts in coast:
        if len(pts) < 2:
            continue
        ls = LineString(pts)
        if not ls.intersects(cell):
            continue
        part = ls.intersection(cell)
        lines += [g for g in getattr(part, 'geoms', [part]) if g.geom_type in ('LineString', 'MultiLineString')]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if W < (ax + bx) / 2 < E and S < (ay + by) / 2 < N:
                segs.append((ax, ay, bx, by))
    if not segs:
        return None
    faces = list(polygonize(unary_union([cell.exterior] + lines)))
    tree = STRtree(faces)
    votes = [[0.0, 0.0] for _ in faces]  # [sea, land] metres of coastline
    for ax, ay, bx, by in segs:
        dx, dy = (bx - ax) * kx, (by - ay) * ky
        L = math.hypot(dx, dy)
        if L == 0:
            continue
        nx, ny = dy / L, -dx / L  # unit normal to the right, in metres
        mx, my = (ax + bx) / 2, (ay + by) / 2
        for k, sgn in ((0, 0.01), (1, -0.01)):
            for i in tree.query(Point(mx + sgn * nx / kx, my + sgn * ny / ky), predicate='within'):
                votes[i][k] += L
    sea = [f for f, (vs, vl) in zip(faces, votes) if vs > vl]
    return unary_union(sea) if sea else None


def _dp_ring(coords, tol_m, lat0, keep):
    """Douglas-Peucker on a closed ring (no repeated closing point) that never drops a vertex for
    which keep(x, y) is true, so edges along the cell boundary stay exactly on it."""
    n = len(coords)
    if n < 4:
        return coords
    pins = [i for i, (x, y) in enumerate(coords) if keep(x, y)]
    if not pins:
        # anchor at the first vertex and the one farthest from it
        kx, ky = m_per_deg(lat0)
        x0, y0 = coords[0]
        far = max(range(n), key=lambda i: ((coords[i][0] - x0) * kx) ** 2 + ((coords[i][1] - y0) * ky) ** 2)
        pins = [0, far] if far else [0]
    out = []
    for a, b in zip(pins, pins[1:] + [pins[0] + n]):
        sec = [coords[i % n] for i in range(a, b + 1)]
        out += dp_simplify(sec, tol_m, lat0)[:-1]
    return out


def sea_areas(coast, W, S, E, N, lat0, pieces=SEA_PIECES):
    """Water-area records for the sea in the cell: simplified, split along the vector chunk grid
    (so no single feature spans the file), quantised.  Pieces meet exactly along grid lines and the
    cell edge, so neighbouring cells and chunks join without gaps."""
    seapoly = sea_polygon(coast, W, S, E, N, lat0)
    if seapoly is None or seapoly.is_empty:
        return []
    eps = 1e-9
    on_edge = lambda x, y: abs(x - W) < eps or abs(x - E) < eps or abs(y - S) < eps or abs(y - N) < eps
    simple = []
    for pg in getattr(seapoly, 'geoms', [seapoly]):
        if pg.geom_type != 'Polygon':
            continue
        shell = _dp_ring(list(pg.exterior.coords)[:-1], SEA_TOL_M, lat0, on_edge)
        holes = [_dp_ring(list(r.coords)[:-1], SEA_TOL_M, lat0, on_edge) for r in pg.interiors]
        cand = Polygon(shell, [h for h in holes if len(h) >= 3]) if len(shell) >= 3 else None
        if cand is None or cand.is_empty:
            continue
        if not cand.is_valid:
            cand = make_valid(cand)
        simple.append(cand)
    seapoly = unary_union(simple).intersection(box(W, S, E, N))
    kx, ky = m_per_deg(lat0)
    out = []
    dx, dy = (E - W) / pieces, (N - S) / pieces
    for j in range(pieces):
        for i in range(pieces):
            cb = box(W + i * dx, S + j * dy, W + (i + 1) * dx if i < pieces - 1 else E, S + (j + 1) * dy if j < pieces - 1 else N)
            part = seapoly.intersection(cb)
            for pg in getattr(part, 'geoms', [part]):
                if pg.geom_type != 'Polygon' or pg.area * kx * ky < 1.0:
                    continue
                rings = []
                for r in [pg.exterior] + list(pg.interiors):
                    qr = []
                    for x, y in list(r.coords)[:-1]:
                        pt = (q(x), q(y))
                        if not qr or qr[-1] != pt:
                            qr.append(pt)
                    if len(qr) > 1 and qr[0] == qr[-1]:
                        qr.pop()
                    if len(qr) >= 3:
                        rings.append(qr)
                    elif not rings:
                        break
                if rings:
                    out.append({'c': SEA_CLS, 'n': '', 'r': rings})
    return out


_RINGS = {}


def grid_ring(r):
    """Grid offsets at Chebyshev distance r, nearest first (east before west, north before south)."""
    if r not in _RINGS:
        _RINGS[r] = sorted(((dx, dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1) if max(abs(dx), abs(dy)) == r),
                           key=lambda d: (d[0] * d[0] + d[1] * d[1], -d[0], -d[1]))
    return _RINGS[r]


def build_graph(ways, lat0, bbox=None):
    """Cut ways into junction-to-junction edges, simplify each edge, then merge
    edges with identical attributes through simple (degree-2) nodes into chains.

    Returns chains as lists of quantised points.  Topology is carried by exact
    coordinate equality: every junction is emitted with identical coordinates in
    every chain that uses it, and distinct OSM nodes are guaranteed never to share
    a quantised coordinate (a collision moves the later node to the nearest free
    grid cell; a node that only this file has is never moved out of the region).

    Region edges (bbox = west, south, east, north): where a piece leaves the
    region, the outside end node AND the inside node next to it are both kept
    as vertices (never simplified away).  The neighbouring region's file keeps
    the same two nodes from its side, so the two files share exact vertices at
    every crossing and the router joins them.  These boundary nodes also claim
    their grid cells first, in node-id order, so a collision nudge elsewhere in
    one file can never move them.
    """
    use = defaultdict(int)
    edge_nodes = {}  # node id -> node, for the nodes either side of the region boundary

    def outside(n):
        W, S, E, N = bbox
        return not (W <= n[1] <= E and S <= n[2] <= N)

    for _, run in ways:
        ids = [n[0] for n in run]
        for k, nid in enumerate(ids):
            use[nid] += 1 if 0 < k < len(ids) - 1 else 2
        if bbox is not None:
            for end, nxt in ((0, 1), (len(run) - 1, len(run) - 2)):
                if outside(run[end]):
                    edge_nodes[run[end][0]] = run[end]
                    edge_nodes[run[nxt][0]] = run[nxt]
                    use[run[nxt][0]] += 2  # a vertex of its own: DP may not drop it
    # quantise with collision avoidance
    qpos = {}
    taken = {}
    if bbox is not None:
        qW, qS, qE, qN = (q(v) for v in bbox)

    def only_here(x, y):
        """Is this point strictly inside the region, so that the neighbouring files do not have it?"""
        return bbox is not None and bbox[0] < x < bbox[2] and bbox[1] < y < bbox[3]

    def free_cell(x, y, keep_in):
        """Grid cell (x, y) if no node has claimed it, else the nearest free cell around it.  keep_in: never
        nudge across the region's edge.  A node or point only this file has must stay inside the region:
        nudged out, it would look like a way running into the neighbour, which has nothing there."""
        if (x, y) not in taken:
            return x, y
        r = 0
        while True:
            r += 1
            for dx, dy in grid_ring(r):
                c = (x + dx, y + dy)
                if c not in taken and (not keep_in or (qW <= c[0] <= qE and qS <= c[1] <= qN)):
                    return c

    def qnode(n):
        nid = n[0]
        if nid in qpos:
            return qpos[nid]
        # The boundary nodes are nudged the same way in both files (no keep_in: the same nodes, claimed in
        # the same order); every other node of the region stays inside it.
        pos = free_cell(q(n[1]), q(n[2]), nid not in edge_nodes and only_here(n[1], n[2]))
        taken[pos] = nid
        qpos[nid] = pos
        return pos

    for nid in sorted(edge_nodes):
        qnode(edge_nodes[nid])

    edges = []  # (attr, nodeA, nodeB, [interior quantised pts])
    for attr, run in ways:
        start = 0
        for k in range(1, len(run)):
            if use[run[k][0]] >= 2 or k == len(run) - 1:
                seg = run[start:k + 1]
                pts = dp_simplify([(p[1], p[2]) for p in seg], OSM_TOL_M, lat0)
                interior = []
                for x, y in pts[1:-1]:
                    # interior points never coincide with any junction position, nor leave the region
                    interior.append(free_cell(q(x), q(y), only_here(x, y)))
                a = seg[0][0]
                b = seg[-1][0]
                qnode(seg[0]); qnode(seg[-1])
                if a == b and not interior:
                    start = k
                    continue
                edges.append([attr, a, b, interior])
                start = k
    # merge through degree-2 nodes with equal attributes
    inc = defaultdict(list)
    for i, e in enumerate(edges):
        inc[e[1]].append(i)
        inc[e[2]].append(i)
    used = [False] * len(edges)
    chains = []

    def other(e, n):
        return e[2] if e[1] == n else e[1]

    def pts_from(e, n):
        """points of edge e starting at node n (excluding n)."""
        if e[1] == n:
            return e[3] + [qpos[e[2]]]
        return list(reversed(e[3])) + [qpos[e[1]]]

    for i, e in enumerate(edges):
        if used[i]:
            continue
        used[i] = True
        attr = e[0]
        # walk backwards from e[1] to find chain start
        seq = [qpos[e[1]]] + e[3] + [qpos[e[2]]]
        # extend forward
        cur_node, cur = e[2], i
        while True:
            nb = inc[cur_node]
            if len(nb) != 2 or e[1] == e[2]:
                break
            j = nb[0] if nb[1] == cur else nb[1]
            if used[j] or edges[j][0] != attr or j == cur:
                break
            used[j] = True
            seq += pts_from(edges[j], cur_node)
            cur_node, cur = other(edges[j], cur_node), j
        # extend backward
        cur_node, cur = e[1], i
        while True:
            nb = inc[cur_node]
            if len(nb) != 2 or e[1] == e[2]:
                break
            j = nb[0] if nb[1] == cur else nb[1]
            if used[j] or edges[j][0] != attr or j == cur:
                break
            used[j] = True
            back = pts_from(edges[j], cur_node)  # from cur_node outward
            seq = list(reversed(back)) + seq
            cur_node, cur = other(edges[j], cur_node), j
        cls, flags, name, sac = attr
        chains.append({'c': cls, 'f': flags, 'n': name, 's': sac, 'p': seq})
    return len(qpos), chains


def read_zones(path):
    """{state: polygon} from a zones GeoJSON (core 12.2): one feature per state, properties.state."""
    with open(path) as fh:
        fc = json.load(fh)
    return {f['properties']['state']: shape(f['geometry']) for f in fc['features']}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--osm', required=True)
    ap.add_argument('--hydro', action='append', default=[], metavar='SOURCE=PREFIX',
                    help='a state hydro source and the prefix of its raw files, e.g. vicmap=work/S38E145/S38E145_; '
                         'repeat for each state built in the cell, in catalogue order')
    ap.add_argument('--zones', help='GeoJSON of the state zones in a cell shared by two built states (core 12.2)')
    ap.add_argument('--bbox', required=True, help='west,south,east,north')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    W, S, E, N = map(float, a.bbox.split(','))
    lat0 = (S + N) / 2
    ways, osm_pois, links, coast = load_osm(a.osm, W, S, E, N)
    nlinks = len(links)
    links, at_edge_n = edge_links(links, W, S, E, N)
    bridges = bridge_links(ways, links, lat0)
    shortcuts = shortcut_links(ways + bridges, links, lat0)
    kx, ky = m_per_deg(lat0)

    def run_km(runs):
        return sum(math.hypot((r[k][1] - r[k - 1][1]) * kx, (r[k][2] - r[k - 1][2]) * ky) for _, r in runs for k in range(1, len(r))) / 1000

    print(f'Links: {nlinks} car-park aisle / driveway / sidewalk / crossing pieces, {at_edge_n} of them left out '
          f'as they reach the region edge; {len(bridges)} pieces ({run_km(bridges):.1f} km) kept where they join '
          f'otherwise separate walkable networks, {len(shortcuts)} ({run_km(shortcuts):.1f} km) where they save a '
          f'walk of over {SHORTCUT_SAVE_M / 1000:g} km', file=sys.stderr)
    ways += bridges + shortcuts
    njunc, chains = build_graph(ways, lat0, (W, S, E, N))
    print(f'OSM: {len(ways)} way pieces -> {njunc} junction nodes, {len(chains)} chains, '
          f'{sum(len(e["p"]) for e in chains)} points, {len(osm_pois)} POIs', file=sys.stderr)
    osm_salt, osm_lakes, osm_rivers = load_osm_water(a.osm, W, S, E, N)
    sources = []
    for spec in a.hydro:
        source_id, prefix = spec.split('=', 1)
        sources.append(hydro.adapter(source_id).load(prefix))
    zones = read_zones(a.zones) if a.zones else None
    lines, areas, water_pois = hydro.load_hydro(sources, W, S, E, N, lat0, osm_salt, osm_lakes,
                                                sea_polygon(coast, W, S, E, N, lat0), zones, osm_rivers)
    sea = sea_areas(coast, W, S, E, N, lat0)
    print(f'Sea: {len(coast)} coastline ways -> {len(sea)} sea pieces '
          f'({sum(len(r) for s_ in sea for r in s_["r"])} pts)', file=sys.stderr)
    areas += sea
    print(f'Water ({", ".join(s_.source for s_ in sources) or "no state source"}{"; zones " + ", ".join(sorted(zones)) if zones else ""}): '
          f'{len(lines)} lines ({sum(len(l["p"]) for l in lines)} pts), {len(areas)} areas '
          f'({sum(sum(len(r) for r in ar["r"]) for ar in areas)} pts), {len(water_pois)} points', file=sys.stderr)
    out = {
        'bbox': [W, S, E, N], 'coordScale': COORD_SCALE,
        'sea': True,  # land and sea come from this file: class-1 areas are sea, the rest of the cell is land
        'roads': chains,
        'waterLines': lines, 'waterAreas': areas,
        'pois': osm_pois + water_pois,
    }
    with open(a.out, 'w') as fh:
        json.dump(out, fh, separators=(',', ':'))


if __name__ == '__main__':
    main()
