"""Unit tests for prepare_vectors: roads must join across region edges.

Run: python -m unittest discover -s pipeline -p 'test_*.py' -v

The phone joins neighbouring region files by exact vertex equality, so every
road that crosses a region edge must have at least one vertex that both files
emit with identical grid coordinates.  The hard case is a straight road: the
Douglas-Peucker step drops collinear nodes, so without care each file keeps a
different node near the edge and the two never meet.
"""
import unittest

from prepare_vectors import build_graph, cut_runs

LAT = -37.5
A_BOX = (142.0, -38.0, 143.0, -37.0)   # west region
B_BOX = (143.0, -38.0, 144.0, -37.0)   # east neighbour
ATTR = (8, 0, '', 0)                   # (class, flags, name, sac): a path


def straight_way(lon0, step, n, first_id=1):
    """A perfectly straight east-west way: every interior node is collinear."""
    return [(first_id + k, lon0 + k * step, LAT) for k in range(n)]


def file_vertices(nodes, bbox, keep_edges=True):
    ways = [(ATTR, run) for run in cut_runs(nodes, *bbox)]
    _, chains = build_graph(ways, LAT, bbox if keep_edges else None)
    verts = set()
    ends_outside = []
    W, S, E, N = (round(v * 50000) for v in bbox)
    for ch in chains:
        verts.update(ch['p'])
        for x, y in (ch['p'][0], ch['p'][-1]):
            if not (W <= x <= E and S <= y <= N):
                ends_outside.append((x, y))
    return verts, ends_outside


class EdgeJoinTest(unittest.TestCase):
    def check_join(self, nodes):
        va, outa = file_vertices(nodes, A_BOX)
        vb, outb = file_vertices(nodes, B_BOX)
        self.assertTrue(outa and outb, 'each file should carry a stub across the edge')
        shared = va & vb
        self.assertTrue(shared, 'the two files share no vertex: a route cannot cross this edge')
        # every stub that sticks out of a file must land on the other file's vertices
        # or its own chain must contain a shared vertex (that is what the router needs)
        for x, y in outa:
            self.assertTrue((x, y) in vb or shared)
        for x, y in outb:
            self.assertTrue((x, y) in va or shared)
        return shared

    def test_straight_way_without_node_on_edge(self):
        nodes = straight_way(142.9905, 0.001, 20)       # 142.9905 ... 143.0095, none at 143.0
        shared = self.check_join(nodes)
        # both nodes either side of 143E are kept by both files
        self.assertEqual(shared, {(round(142.9995 * 50000), round(LAT * 50000)), (round(143.0005 * 50000), round(LAT * 50000))})

    def test_straight_way_with_node_on_edge(self):
        nodes = straight_way(142.990, 0.001, 21)        # includes a node exactly on 143.0
        shared = self.check_join(nodes)
        self.assertIn((round(143.0 * 50000), round(LAT * 50000)), shared)

    def test_long_straight_segments(self):
        # a highway with nodes kilometres apart: the crossing segment itself is long
        nodes = straight_way(142.95, 0.0213, 6)
        self.check_join(nodes)

    def test_old_behaviour_failed(self):
        # documents the bug this guards against: without the edge rule a straight
        # road keeps different nodes in the two files and they never meet
        nodes = straight_way(142.9905, 0.001, 20)
        va, _ = file_vertices(nodes, A_BOX, keep_edges=False)
        vb, _ = file_vertices(nodes, B_BOX, keep_edges=False)
        self.assertFalse(va & vb)

    def test_collision_cannot_move_edge_nodes(self):
        # an unrelated node 0.5 m from the boundary node, present only in the west file,
        # must not push the boundary node off its grid cell there
        nodes = straight_way(142.9905, 0.001, 20, first_id=100)
        near = [(1, 142.999504, -37.500004), (2, 142.9, -37.4)]  # same 2e-5 grid cell; first in the old order
        ways_a = [(ATTR, run) for run in cut_runs(near, *A_BOX)] + [(ATTR, run) for run in cut_runs(nodes, *A_BOX)]
        _, chains_a = build_graph(ways_a, LAT, A_BOX)
        stub_end = (round(143.0005 * 50000), round(LAT * 50000))  # the straight way's end outside the west file
        crossing = [ch for ch in chains_a if stub_end in (ch['p'][0], ch['p'][-1])]
        self.assertEqual(len(crossing), 1)
        vb, _ = file_vertices(nodes, B_BOX)
        cell = (round(142.9995 * 50000), round(LAT * 50000))
        self.assertIn(cell, crossing[0]['p'], 'boundary node was nudged off its cell in the west file')
        self.assertIn(cell, vb)


if __name__ == '__main__':
    unittest.main()


# ---------------------------------------------------------------- link ways that join networks
from prepare_vectors import bridge_links, classify_way, classify_link, edge_links, link_kind, shortcut_links, F_NOFOOT  # noqa: E402

ROAD = (5, 0, 'Road', 0)
TRAIL = (8, 0, 'Trail', 0)
AISLE = (6, 0, 'Car Park', 0)
WALK = (9, 0, '', 0)


def nd(i, dx, dy):
    """node i, dx/dy degrees from 142.5 E 37.5 S"""
    return (i, 142.5 + dx, LAT + dy)


def ids(out):
    return [[n[0] for n in run] for _, run in out]


class LinkBridgeTest(unittest.TestCase):
    def setUp(self):
        # a road, and a trail that starts 60 m beyond the road's end without touching it
        self.road = (ROAD, [nd(1, 0, 0), nd(2, 0.005, 0), nd(3, 0.01, 0)])
        self.trail = (TRAIL, [nd(10, 0.0107, 0), nd(11, 0.015, 0.003), nd(12, 0.02, 0.006)])

    def test_aisle_joins_trail_to_road(self):
        aisle = (AISLE, [nd(3, 0.01, 0), nd(20, 0.0103, -0.0002), nd(21, 0.0106, -0.0002), nd(10, 0.0107, 0)])
        dead_end = (AISLE, [nd(3, 0.01, 0), nd(30, 0.0101, 0.0004), nd(31, 0.0104, 0.0005)])
        sidewalk = (WALK, [nd(2, 0.005, 0), nd(40, 0.006, 0.0001), nd(41, 0.009, 0.0001), nd(3, 0.01, 0)])
        self.assertEqual(ids(bridge_links([self.road, self.trail], [aisle, dead_end, sidewalk], LAT)), [[3, 20, 21, 10]])

    def test_chain_of_links(self):
        a = (AISLE, [nd(3, 0.01, 0), nd(20, 0.0103, -0.0002)])
        b = (WALK, [nd(20, 0.0103, -0.0002), nd(21, 0.0106, -0.0002), nd(10, 0.0107, 0)])
        self.assertEqual(sorted(map(tuple, ids(bridge_links([self.road, self.trail], [a, b], LAT)))), [(3, 20), (20, 21, 10)])

    def test_only_the_shorter_of_two_joins(self):
        short = (AISLE, [nd(3, 0.01, 0), nd(10, 0.0107, 0)])                         # ~60 m
        longer = (WALK, [nd(2, 0.005, 0), nd(50, 0.0065, 0.001), nd(11, 0.015, 0.003)])  # ~900 m
        self.assertEqual(ids(bridge_links([self.road, self.trail], [longer, short], LAT)), [[3, 10]])

    def test_link_beyond_reach_is_not_kept(self):
        far = (WALK, [nd(1, 0, 0), nd(60, 0, -0.01), nd(61, 0.0107, -0.01), nd(10, 0.0107, 0)])  # ~3 km
        self.assertEqual(bridge_links([self.road, self.trail], [far], LAT), [])

    def test_link_to_a_no_foot_way_is_not_kept(self):
        motorway = ((0, F_NOFOOT, 'M1', 0), [nd(70, 0.0107, 0.001), nd(71, 0.03, 0.001)])
        aisle = (AISLE, [nd(3, 0.01, 0), nd(70, 0.0107, 0.001)])
        self.assertEqual(bridge_links([self.road, motorway], [aisle], LAT), [])

    def test_links_with_their_kind(self):
        # load_osm gives link pieces a third element, their kind; bridging works the same with it
        aisle = (AISLE, [nd(3, 0.01, 0), nd(20, 0.0103, -0.0002), nd(21, 0.0106, -0.0002), nd(10, 0.0107, 0)], 'driveway')
        self.assertEqual(ids(bridge_links([self.road, self.trail], [aisle], LAT)), [[3, 20, 21, 10]])

    def test_classification(self):
        self.assertIsNone(classify_way({'highway': 'service', 'service': 'parking_aisle'}))
        self.assertIsNotNone(classify_link({'highway': 'service', 'service': 'parking_aisle'}))
        self.assertIsNotNone(classify_link({'highway': 'footway', 'footway': 'sidewalk'}))
        self.assertIsNotNone(classify_link({'highway': 'pedestrian', 'area': 'yes'}))
        self.assertIsNone(classify_link({'highway': 'service', 'service': 'driveway', 'access': 'private'}))
        self.assertIsNone(classify_link({'highway': 'service', 'service': 'drive-through'}))
        self.assertIsNone(classify_link({'highway': 'residential'}))  # a road: kept anyway, not a link
        self.assertEqual(link_kind({'highway': 'service', 'service': 'driveway'}), 'driveway')
        self.assertEqual(link_kind({'highway': 'service', 'service': 'parking_aisle'}), 'parking_aisle')
        self.assertEqual(link_kind({'highway': 'footway', 'footway': 'crossing'}), 'crossing')
        self.assertEqual(link_kind({'highway': 'pedestrian', 'area': 'yes'}), 'pedestrian area')


class LinkShortcutTest(unittest.TestCase):
    """A campground whose roads meet the entrance road only through the car park, while a long loop
    walk (about 3.6 km round) also reaches it: the car-park aisle is a short cut worth keeping."""

    def setUp(self):
        self.road = (ROAD, [nd(1, 0, 0), nd(2, 0.005, 0), nd(3, 0.01, 0)])
        self.camp = (ROAD, [nd(100, 0.0107, 0), nd(101, 0.0107, 0.002)])
        self.loop = (TRAIL, [nd(101, 0.0107, 0.002), nd(102, 0.0107, 0.008), nd(103, 0, 0.008), nd(1, 0, 0)])
        self.ways = [self.road, self.camp, self.loop]

    def test_car_park_aisle_saves_the_loop(self):
        aisle = (AISLE, [nd(3, 0.01, 0), nd(100, 0.0107, 0)], 'parking_aisle')  # ~62 m
        self.assertEqual(ids(shortcut_links(self.ways, [aisle], LAT)), [[3, 100]])
        self.assertEqual(bridge_links(self.ways, [aisle], LAT), [])  # one network already: no bridge

    def test_no_short_cut_when_the_way_round_is_short(self):
        near = (TRAIL, [nd(101, 0.0107, 0.002), nd(3, 0.01, 0)])  # the campground is also ~230 m from the road
        aisle = (AISLE, [nd(3, 0.01, 0), nd(100, 0.0107, 0)], 'parking_aisle')
        self.assertEqual(shortcut_links(self.ways + [near], [aisle], LAT), [])

    def test_driveway_is_never_a_short_cut(self):
        drive = (AISLE, [nd(3, 0.01, 0), nd(100, 0.0107, 0)], 'driveway')
        self.assertEqual(shortcut_links(self.ways, [drive], LAT), [])

    def test_too_long_to_be_a_short_cut(self):
        far = (AISLE, [nd(3, 0.01, 0), nd(110, 0.01, -0.003), nd(111, 0.0107, -0.003), nd(100, 0.0107, 0)], 'parking_aisle')  # ~730 m
        self.assertEqual(shortcut_links(self.ways, [far], LAT), [])

    def test_only_one_of_two_parallel_short_cuts(self):
        a = (AISLE, [nd(3, 0.01, 0), nd(100, 0.0107, 0)], 'parking_aisle')                                   # ~62 m
        b = (AISLE, [nd(3, 0.01, 0), nd(120, 0.0103, 0.0006), nd(101, 0.0107, 0.002)], 'parking_aisle')     # ~230 m
        self.assertEqual(ids(shortcut_links(self.ways, [b, a], LAT)), [[3, 100]])

    def test_short_cut_through_several_link_pieces(self):
        a = (AISLE, [nd(3, 0.01, 0), nd(130, 0.0103, -0.0002)], 'parking_aisle')
        b = (WALK, [nd(130, 0.0103, -0.0002), nd(131, 0.0106, -0.0002), nd(100, 0.0107, 0)], 'sidewalk')
        self.assertEqual(sorted(map(tuple, ids(shortcut_links(self.ways, [a, b], LAT)))), [(3, 130), (130, 131, 100)])

    def test_a_bridge_is_not_kept_twice(self):
        trail = (TRAIL, [nd(10, 0.0107, 0), nd(11, 0.015, 0.003)])  # a separate network: bridged, not a short cut
        aisle = (AISLE, [nd(3, 0.01, 0), nd(10, 0.0107, 0)], 'parking_aisle')
        bridges = bridge_links([self.road, trail], [aisle], LAT)
        self.assertEqual(ids(bridges), [[3, 10]])
        self.assertEqual(shortcut_links([self.road, trail] + bridges, [aisle], LAT), [])


def region_file(ways_nodes, bbox, links_nodes=()):
    """One region's file in miniature: the ways cut to the region, and the link pieces, of which those that
    reach the region's edge are left out (the ones inside it would go to bridge_links and shortcut_links).
    Returns the file's vertices and the ends of its chains that lie outside the region."""
    ways = [(ATTR, run) for nodes in ways_nodes for run in cut_runs(nodes, *bbox)]
    links = [(WALK, run, kind) for nodes, kind in links_nodes for run in cut_runs(nodes, *bbox)]
    inside, _ = edge_links(links, *bbox)
    _, chains = build_graph(ways + [(c, run) for c, run, _ in inside], LAT, bbox)
    W, S, E, N = (round(v * 50000) for v in bbox)
    verts = {p for ch in chains for p in ch['p']}
    out = [p for ch in chains for p in (ch['p'][0], ch['p'][-1]) if not (W <= p[0] <= E and S <= p[1] <= N)]
    return verts, out


class EdgeLinkTest(unittest.TestCase):
    """A sidewalk that leaves a cycleway a little inside the east region and crosses into the west one (as
    at Bundoora, on 145 E).  Each region used to decide such a link from its own networks: where the west
    one kept it and the east one did not, the west file's sidewalk ran to a cycleway node that the east
    file had simplified away, a stub that joins nothing.  Now both leave it out."""
    CYCLE = [(1, 142.990, LAT), (2, 142.998, LAT), (3, 143.002, LAT), (4, 143.006, LAT), (5, 143.010, LAT)]
    SIDEWALK = [(4, 143.006, LAT), (50, 142.999, LAT + 0.001), (51, 142.990, LAT + 0.001)]

    def test_a_link_across_the_edge_is_left_out_on_both_sides(self):
        for kind in ('sidewalk', 'crossing', 'parking_aisle', 'driveway', 'pedestrian area'):
            for box in (A_BOX, B_BOX):
                links = [(WALK, run, kind) for run in cut_runs(self.SIDEWALK, *box)]
                self.assertEqual(edge_links(links, *box), ([], 1), (kind, box))

    def test_the_two_files_join_where_it_crossed(self):
        va, outa = region_file([self.CYCLE], A_BOX, [(self.SIDEWALK, 'sidewalk')])
        vb, outb = region_file([self.CYCLE], B_BOX, [(self.SIDEWALK, 'sidewalk')])
        self.assertEqual(len(outa), 1)  # only the cycleway runs out of the west file
        for p in outa:
            self.assertIn(p, vb)
        for p in outb:
            self.assertIn(p, va)

    def test_old_behaviour_left_a_stub(self):
        va, outa = region_file([self.CYCLE, self.SIDEWALK], A_BOX)  # kept in the west: it joined networks there
        vb, _ = region_file([self.CYCLE], B_BOX)                     # left out in the east
        self.assertEqual([p for p in outa if p not in vb], [(round(143.006 * 50000), round(LAT * 50000))])

    def test_links_inside_the_region_are_left_to_bridges_and_short_cuts(self):
        aisle = (AISLE, [nd(3, 0.01, 0), nd(100, 0.0107, 0)], 'parking_aisle')
        drive = (AISLE, [nd(3, 0.01, 0), nd(101, 0.01, 0.001)], 'driveway')
        self.assertEqual(edge_links([aisle, drive], *A_BOX), ([aisle, drive], 0))

    def test_a_link_that_ends_on_the_edge_line(self):
        # a node exactly on 143 E is inside both regions: the link reaches the edge on both sides all the same
        way = [(60, 142.998, LAT), (61, 143.0, LAT)]
        for box in (A_BOX, B_BOX):
            links = [(WALK, run, 'crossing') for run in cut_runs(way, *box)]
            self.assertEqual(edge_links(links, *box), ([], 1), box)


class EdgeNudgeTest(unittest.TestCase):
    """Two nodes in one grid cell: the later one is moved to a free cell next to it."""

    def test_a_node_only_this_file_has_is_not_nudged_out_of_the_region(self):
        # a 0.2 m footway just inside 143 E (as at the Whyte Street reserve, on 145 E): both nodes round onto
        # the edge line, and a nudge east would put the second one in the neighbour, a stub that joins nothing
        way = [(1, 142.999996, LAT), (2, 142.999998, LAT)]
        _, chains = build_graph([(ATTR, way)], LAT, A_BOX)
        pts = [p for ch in chains for p in ch['p']]
        self.assertEqual(len(set(pts)), 2)
        for x, y in pts:
            self.assertLessEqual(x, round(143.0 * 50000))

    def test_boundary_nodes_are_nudged_alike_in_both_files(self):
        # u (just west of 143 E) and v (just east of it) round onto the same grid cell, and both are boundary
        # nodes in both files.  u has the higher id, so it is the one moved: east, to the cell next to the edge,
        # in both files.  (Kept inside the west region in its own file, it would sit elsewhere in the east file
        # and the two ways would stop joining there.)
        u, v = (40, 142.999996, LAT), (30, 143.000004, LAT)
        p = [(10, 142.99, LAT), u, (11, 143.01, LAT)]
        r = [(12, 142.99, LAT + 0.0005), v, (13, 143.01, LAT + 0.0005)]
        cell = (round(143.0 * 50000), round(LAT * 50000))
        near = []
        for box in (A_BOX, B_BOX):
            ways = [(ATTR, run) for nodes in (p, r) for run in cut_runs(nodes, *box)]
            _, chains = build_graph(ways, LAT, box)
            near.append({pt for ch in chains for pt in ch['p'] if abs(pt[0] - cell[0]) <= 2 and abs(pt[1] - cell[1]) <= 2})
        self.assertEqual(near[0], {cell, (cell[0] + 1, cell[1])})
        self.assertEqual(near[0], near[1])


# ---------------------------------------------------------------- sea from the OSM coastline
from shapely.geometry import Point, Polygon as SPolygon  # noqa: E402
from prepare_vectors import sea_polygon, sea_areas, SEA_CLS  # noqa: E402

CELL = (142.0, -39.0, 143.0, -38.0)
LAT0 = -38.5


def area_of(records):
    """total area (deg^2) of quantised sea records"""
    tot = 0.0
    for rec in records:
        rings = [[(x / 50000, y / 50000) for x, y in r] for r in rec['r']]
        tot += SPolygon(rings[0], rings[1:]).area
    return tot


class SeaTest(unittest.TestCase):
    def test_straight_coast_land_on_the_left(self):
        east = [(141.9, -38.5), (142.5, -38.5), (143.1, -38.5)]  # heading east: land north, sea south
        sea = sea_polygon([east], *CELL, LAT0)
        self.assertAlmostEqual(sea.area, 0.5, places=6)
        self.assertTrue(sea.contains(Point(142.5, -38.8)))
        self.assertFalse(sea.contains(Point(142.5, -38.2)))
        west = list(reversed(east))  # heading west: the sea is north
        self.assertTrue(sea_polygon([west], *CELL, LAT0).contains(Point(142.5, -38.2)))

    def test_island_is_a_hole(self):
        east = [(141.9, -38.5), (143.1, -38.5)]
        # anticlockwise ring: land (on the left) inside
        island = [(142.45, -38.85), (142.55, -38.85), (142.55, -38.75), (142.45, -38.75), (142.45, -38.85)]
        sea = sea_polygon([east, island], *CELL, LAT0)
        self.assertFalse(sea.contains(Point(142.5, -38.8)))
        self.assertTrue(sea.contains(Point(142.3, -38.8)))
        self.assertAlmostEqual(sea.area, 0.5 - 0.01, places=6)

    def test_bay_from_the_cell_edge(self):
        bay = [(142.3, -39.1), (142.3, -38.7), (142.7, -38.7), (142.7, -39.1)]
        sea = sea_polygon([bay], *CELL, LAT0)
        self.assertAlmostEqual(sea.area, 0.4 * 0.3, places=6)
        self.assertTrue(sea.contains(Point(142.5, -38.9)))
        self.assertFalse(sea.contains(Point(142.1, -38.9)))

    def test_no_coastline_means_all_land(self):
        self.assertIsNone(sea_polygon([], *CELL, LAT0))
        self.assertEqual(sea_areas([[(140.0, -38.5), (141.0, -38.5)]], *CELL, LAT0), [])

    def test_pieces_cover_the_sea_on_the_chunk_grid(self):
        wiggly = [(141.9, -38.5)] + [(142.0 + k * 0.01, -38.5 + 0.03 * ((k % 7) - 3) / 3) for k in range(101)] + [(143.1, -38.5)]
        recs = sea_areas([wiggly], *CELL, LAT0)
        self.assertTrue(all(r['c'] == SEA_CLS for r in recs))
        self.assertGreater(len(recs), 32)  # split along the 8 x 8 grid
        whole = sea_polygon([wiggly], *CELL, LAT0).area
        self.assertAlmostEqual(area_of(recs), whole, delta=whole * 0.002)
        for r in recs:  # every piece inside one chunk
            xs = [x for x, _ in r['r'][0]]
            ys = [y for _, y in r['r'][0]]
            self.assertLessEqual(max(xs) - min(xs), 50000 // 8 + 1)
            self.assertLessEqual(max(ys) - min(ys), 50000 // 8 + 1)

    def test_neighbouring_cells_meet_exactly(self):
        coast = [(141.9, -38.3), (142.8, -38.4), (142.95, -38.47), (143.02, -38.52), (143.2, -38.6), (144.1, -38.7)]  # crosses 143 E
        a = sea_areas([coast], 142.0, -39.0, 143.0, -38.0, LAT0)
        b = sea_areas([coast], 143.0, -39.0, 144.0, -38.0, LAT0)
        edge = 143 * 50000
        ya = sorted({y for r in a for ring in r['r'] for x, y in ring if x == edge})
        yb = sorted({y for r in b for ring in r['r'] for x, y in ring if x == edge})
        self.assertTrue(ya and ya == yb, (ya, yb))


from hydro_vicmap import area_class  # noqa: E402


class WaterAreaClassTest(unittest.TestCase):
    def test_salt_lakes_are_kept_and_marked(self):
        self.assertEqual(area_class('wb_lake_salt'), (0, True))
        self.assertEqual(area_class('pondage_saltpan'), (0, True))

    def test_fresh_water_is_not_salt(self):
        self.assertEqual(area_class('wb_lake'), (0, False))
        self.assertEqual(area_class('reservoir'), (0, False))
        self.assertEqual(area_class('wetland_swamp'), (3, False))
        self.assertEqual(area_class('watercourse_area_river'), (2, False))

    def test_other_areas_are_left_out(self):
        self.assertIsNone(area_class('flat_sti'))
        self.assertIsNone(area_class(None))


from shapely.geometry import LineString, box as sbox  # noqa: E402
from prepare_vectors import is_osm_salt  # noqa: E402
from hydro import salt_share, split_at_lakes  # noqa: E402


class OsmSaltTest(unittest.TestCase):
    def test_salt_tags(self):
        self.assertTrue(is_osm_salt({'landuse': 'salt_pond'}))
        self.assertTrue(is_osm_salt({'natural': 'water', 'water': 'lake', 'salt': 'yes', 'intermittent': 'yes'}))  # Lake Tyrrell
        self.assertTrue(is_osm_salt({'natural': 'wetland', 'wetland': 'saltmarsh', 'salt': 'yes'}))
        self.assertFalse(is_osm_salt({'natural': 'water', 'water': 'lake'}))
        self.assertFalse(is_osm_salt({'salt': 'yes'}))  # not water: e.g. a salt store

    def test_share_of_a_lake_in_salt_water(self):
        lake = sbox(0, 0, 2, 1)
        self.assertAlmostEqual(salt_share(lake, [sbox(1, -1, 3, 2)]), 0.5)
        self.assertAlmostEqual(salt_share(lake, [sbox(-1, -1, 0.5, 2), sbox(0.4, -1, 1, 2)]), 0.5)  # overlapping OSM areas count once
        self.assertEqual(salt_share(lake, []), 0.0)


class LakeCrossingTest(unittest.TestCase):
    def test_a_river_across_a_lake_is_cut_at_its_shores(self):
        river = LineString([(-5, 0.5), (5, 0.5)])
        cut = split_at_lakes(river, [sbox(-1, 0, 1, 1)])
        self.assertEqual(sorted((round(p.length, 6), inside) for p, inside in cut), [(2.0, True), (4.0, False), (4.0, False)])

    def test_a_line_that_stays_out_of_the_lakes_is_kept_whole(self):
        shore = LineString([(-5, 1.5), (5, 1.5)])
        self.assertEqual(split_at_lakes(shore, [sbox(-1, 0, 1, 1)]), [(shore, False)])
        self.assertEqual(split_at_lakes(shore, []), [(shore, False)])

    def test_a_river_through_two_lakes(self):
        river = LineString([(0, 0.5), (10, 0.5)])
        cut = split_at_lakes(river, [sbox(1, 0, 2, 1), sbox(5, 0, 7, 1)])
        self.assertEqual(round(sum(p.length for p, inside in cut if inside), 6), 3.0)
        self.assertEqual(round(sum(p.length for p, inside in cut if not inside), 6), 7.0)
        self.assertEqual(sum(1 for _, inside in cut if not inside), 3)


from hydro import osm_only_lakes  # noqa: E402


class OsmOnlyLakeTest(unittest.TestCase):
    rect = sbox(0, 0, 100, 100)

    def lake(self, g, n='', s=False):
        return {'g': g, 'n': n, 's': s}

    def test_a_lagoon_vicmap_leaves_out_is_added(self):
        added = osm_only_lakes([self.lake(sbox(10, 10, 30, 20), 'Bottom Lake')], [], None, self.rect, 1.0)
        self.assertEqual([(round(pg.area), n) for pg, n, _ in added], [(200, 'Bottom Lake')])

    def test_a_lake_vicmap_maps_is_not_added_again(self):
        vic = [sbox(10, 10, 20, 20)]  # covers half of it
        self.assertEqual(osm_only_lakes([self.lake(sbox(10, 10, 30, 20))], vic, None, self.rect, 1.0), [])
        # a small Vicmap swamp in a big lagoon does not stop the lagoon
        self.assertEqual(len(osm_only_lakes([self.lake(sbox(10, 10, 30, 20))], [sbox(10, 10, 12, 12)], None, self.rect, 1.0)), 1)

    def test_what_the_coastline_makes_sea_is_cut_off(self):
        sea = sbox(0, 0, 100, 12)  # the lagoon's mouth is sea
        added = osm_only_lakes([self.lake(sbox(10, 10, 30, 20), 'Sydenham Inlet', True)], [], sea, self.rect, 1.0)
        self.assertEqual([(round(pg.area), n, s) for pg, n, s in added], [(160, 'Sydenham Inlet', True)])

    def test_a_lagoon_mapped_whole_and_in_parts_is_added_once(self):
        whole, part = self.lake(sbox(10, 10, 50, 30), 'Mallacoota Inlet'), self.lake(sbox(10, 10, 20, 20), 'Bottom Lake')
        added = osm_only_lakes([part, whole], [], None, self.rect, 1.0)
        self.assertEqual([n for _, n, _ in added], ['Mallacoota Inlet'])

    def test_small_ponds_and_lakes_outside_the_cell_are_left(self):
        self.assertEqual(osm_only_lakes([self.lake(sbox(10, 10, 10.5, 10.5))], [], None, self.rect, 1.0), [])
        self.assertEqual(osm_only_lakes([self.lake(sbox(200, 200, 230, 220))], [], None, self.rect, 1.0), [])
        clipped = osm_only_lakes([self.lake(sbox(90, 10, 130, 20))], [], None, self.rect, 1.0)
        self.assertEqual([round(pg.area) for pg, _, _ in clipped], [100])


from prepare_vectors import is_osm_lake, is_osm_water  # noqa: E402


class OsmLakeTagTest(unittest.TestCase):
    def test_standing_water_all_year(self):
        self.assertTrue(is_osm_lake({'natural': 'water'}))  # Bottom Lake, Mallacoota
        self.assertTrue(is_osm_lake({'natural': 'water', 'water': 'lagoon', 'intermittent': 'no'}))
        self.assertTrue(is_osm_lake({'natural': 'water', 'water': 'lake', 'seasonal': 'no'}))

    def test_rivers_and_ephemeral_water_are_left_out(self):
        self.assertFalse(is_osm_lake({'natural': 'water', 'water': 'river'}))
        self.assertFalse(is_osm_lake({'natural': 'water', 'intermittent': 'yes'}))  # a Mallee lake bed
        self.assertFalse(is_osm_lake({'natural': 'water', 'water': 'lake', 'seasonal': 'yes'}))
        self.assertFalse(is_osm_lake({'natural': 'water', 'seasonal': 'wet_season'}))
        self.assertFalse(is_osm_lake({'natural': 'wetland'}))

    def test_rivers_count_as_open_water(self):
        # what closes a strip between a state's water and the sea (hydro.stretch_to_sea)
        self.assertTrue(is_osm_water({'natural': 'water', 'water': 'river'}))
        self.assertTrue(is_osm_water({'natural': 'water', 'water': 'harbour'}))
        self.assertFalse(is_osm_water({'natural': 'water', 'water': 'river', 'intermittent': 'yes'}))
        self.assertFalse(is_osm_water({'natural': 'wetland'}))


class OsmLakeOnFloodFlatTest(unittest.TestCase):
    rect = sbox(0, 0, 100, 100)

    def test_a_lake_on_vicmap_flood_flats_is_not_added(self):
        lake = {'g': sbox(10, 10, 30, 20), 'n': '', 's': False}  # 200
        self.assertEqual(osm_only_lakes([lake], [], None, self.rect, 1.0, [sbox(10, 10, 17, 20)]), [])  # 35% flats
        kept = osm_only_lakes([lake], [], None, self.rect, 1.0, [sbox(10, 10, 15, 20)])  # 25% flats
        self.assertEqual([round(pg.area) for pg, _, _ in kept], [200])
        self.assertEqual(len(osm_only_lakes([lake], [], None, self.rect, 1.0, [sbox(10, 10, 16, 20)])), 1)  # exactly 30%: kept


from prepare_vectors import is_osm_salt_pond  # noqa: E402


class SaltPondTest(unittest.TestCase):
    """OSM salt ponds that Vicmap leaves out are drawn as salt pans (the disused saltworks east of Lara)."""
    rect = sbox(0, 0, 100, 100)

    def pond(self, g):
        return {'g': g, 'n': '', 's': True, 'pond': True}

    def test_salt_pond_tags(self):
        self.assertTrue(is_osm_salt_pond({'landuse': 'salt_pond'}))
        self.assertTrue(is_osm_salt_pond({'landuse': 'salt_pond', 'disused': 'yes'}))  # Lara
        self.assertFalse(is_osm_salt_pond({'natural': 'water', 'salt': 'yes'}))  # a salt lake: is_osm_lake decides

    def test_ponds_smaller_than_a_lake_are_added_as_salt(self):
        small = sbox(10, 10, 11, 10.5)  # 0.5: under the lakes' minimum (1.0), over the ponds' (0.1)
        added = osm_only_lakes([self.pond(small)], [], None, self.rect, 1.0, (), 0.1)
        self.assertEqual([(round(pg.area, 2), s) for pg, _, s in added], [(0.5, True)])
        self.assertEqual(osm_only_lakes([self.pond(small)], [], None, self.rect, 1.0), [])  # no pond minimum given
        lake = {'g': small, 'n': '', 's': False}
        self.assertEqual(osm_only_lakes([lake], [], None, self.rect, 1.0, (), 0.1), [])  # a lake that small is not

    def test_a_grid_of_ponds_sharing_their_banks_is_added_whole(self):
        ponds = [self.pond(sbox(10 + 2 * i, 10 + 2 * j, 12 + 2 * i, 12 + 2 * j)) for i in range(3) for j in range(3)]
        added = osm_only_lakes(ponds, [], None, self.rect, 1.0, (), 0.1)
        self.assertEqual((len(added), round(sum(pg.area for pg, _, _ in added))), (9, 36))

    def test_ponds_vicmap_maps_are_not_added_again(self):
        # Cheetham Salt Works: Vicmap maps these ponds, and OSM's salt marks them salt
        self.assertEqual(osm_only_lakes([self.pond(sbox(10, 10, 20, 20))], [sbox(10, 10, 20, 20)], None, self.rect,
                                        1.0, (), 0.1), [])

    def test_flood_flats_do_not_stop_a_pond(self):
        flats = [sbox(0, 0, 100, 100)]
        added = osm_only_lakes([self.pond(sbox(10, 10, 20, 20))], [], None, self.rect, 1.0, flats, 0.1)
        self.assertEqual([round(pg.area) for pg, _, _ in added], [100])
        lake = {'g': sbox(10, 10, 20, 20), 'n': '', 's': False}
        self.assertEqual(osm_only_lakes([lake], [], None, self.rect, 1.0, flats, 0.1), [])  # a lake still is
