"""Unit tests for a cell's terrain from New South Wales's own heights (heights_nswelevation.py). No network.

Run: python -m unittest discover -s pipeline -p 'test_*.py' -v
"""
import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box

import build_region
import catalogue
import heights_nswelevation as nswheights
import hydro_nswhydro as nsw

CELL = (159, -32, 160, -31)
ROW, COL = 1800, 1800                       # the post in the middle of the cell
LON, LAT = 159.5, -31.5
KX, KY = nswheights.m_per_deg(LAT)


def at(dx, dy):
    """The place dx metres east and dy metres north of the post in the middle."""
    return LON + dx / KX, LAT + dy / KY


def ring(radius, x=0, y=0, n=240):
    """A closed line around the middle post, or around the place x metres east and y metres north of it."""
    turn = np.linspace(0, 2 * np.pi, n + 1)
    return LineString([at(x + radius * np.cos(t), y + radius * np.sin(t)) for t in turn])


def island(radius):
    return MultiPolygon([Polygon(ring(radius))])


def post(g, dx, dy):
    """The height of the post nearest to a place."""
    return float(g[ROW - round(dy / (KY / 3600)), COL + round(dx / (KX / 3600))])


class GridTest(unittest.TestCase):
    # a cone: 0 m on the coast 1000 m out, 10 m at 750 m, 20 m at 500 m, 30 m at 250 m
    CONE = [(10, ring(750)), (20, ring(500)), (30, ring(250))]

    def test_heights_between_the_coast_and_the_contours(self):
        g = nswheights.grid(CELL, island(1000), self.CONE, [])
        self.assertEqual((g.shape, g.dtype), ((3601, 3601), np.float32))
        lat, lon = -31 - np.arange(3601) / 3600, 159 + np.arange(3601) / 3600
        out = np.hypot((lon[None, :] - LON) * KX, (lat[:, None] - LAT) * KY)
        cone = np.clip((1000 - out) / 25, 0, 30)            # flat inside the highest contour
        self.assertLess(np.abs(g - cone).max(), 0.6)
        self.assertEqual(g[out > 1000].max(), 0)            # the sea

    def test_a_summit_keeps_its_height_at_the_nearest_post(self):
        x, y = 9, 7                                         # metres from the middle post, which is the nearest
        g = nswheights.grid(CELL, island(1000), self.CONE, [(38.4, Point(at(x, y)))])
        self.assertAlmostEqual(post(g, 0, 0), 38.4, places=3)
        self.assertEqual(g.max(), post(g, 0, 0))
        # one that is as high as the contour around it counts as a summit too (Balls Pyramid)
        g = nswheights.grid(CELL, island(1000), [*self.CONE, (40, ring(3, x, y))], [(40, Point(at(x, y)))])
        self.assertEqual(post(g, 0, 0), 40)

    def test_a_spot_height_on_a_slope_raises_no_post(self):
        steep = [(10 * h, line) for h, line in self.CONE]
        # 257 m high, 12 m uphill from the nearest post, which is at 252 m and stays there
        g = nswheights.grid(CELL, island(1000), steep, [(257.2, Point(at(357, 0)))])
        self.assertAlmostEqual(post(g, 369, 0), 252.4, delta=1)

    def test_spot_heights_in_the_sea_of_the_map_are_left_out(self):
        plain = nswheights.grid(CELL, island(1000), self.CONE, [])
        # a rock one metre off the coast, whose nearest post is on land, and a reef
        reef = nswheights.grid(CELL, island(1000), self.CONE, [(7, Point(at(1001, 0))), (5, Point(at(1500, 0)))])
        self.assertTrue(np.array_equal(plain, reef))

    def test_land_is_never_below_the_sea(self):
        g = nswheights.grid(CELL, island(1000), self.CONE, [(-1.4, Point(at(900, 0)))])
        self.assertEqual(g.min(), 0)

    def test_an_islet_without_heights_is_at_sea_level(self):
        land = MultiPolygon([Polygon(ring(1000)), box(*at(1500, 0), *at(1700, 200))])
        self.assertEqual(post(nswheights.grid(CELL, land, self.CONE, []), 1600, 100), 0)

    def test_land_at_the_edge_of_the_cell_stops_the_build(self):
        # there the neighbour's terrain is Copernicus, and both files must hold the same posts
        with self.assertRaises(SystemExit):
            nswheights.grid(CELL, MultiPolygon([box(159, -31.6, 159.2, -31.5)]), self.CONE, [])


class LandTest(unittest.TestCase):
    def test_land_is_what_the_sea_leaves(self):
        k = 50000
        q = lambda *lonlat: [[round(x * k), round(y * k)] for x, y in lonlat]
        W, S, E, N = CELL
        west = q((W, S), (LON, S), (LON, N), (W, N))
        east = q((LON, S), (E, S), (E, N), (LON, N))
        hole = q((159.7, -31.3), (159.8, -31.3), (159.8, -31.2), (159.7, -31.2))
        lake = q((159.72, -31.28), (159.74, -31.28), (159.74, -31.26))
        vectors = {'bbox': list(CELL), 'coordScale': k, 'waterAreas': [
            {'c': 1, 'n': '', 'r': [west]}, {'c': 1, 'n': '', 'r': [east, hole]}, {'c': 0, 'n': 'A lake', 'r': [lake]}]}
        land = nswheights.land_of(vectors)
        self.assertEqual(len(land.geoms), 1)
        self.assertAlmostEqual(land.symmetric_difference(box(159.7, -31.3, 159.8, -31.2)).area, 0, places=9)


class SourceTest(unittest.TestCase):
    def test_the_two_layers_are_fetched_as_the_water_is(self):
        asked = []

        def service(url, params, tries=6):
            asked.append(url)
            if params.get('returnCountOnly'):
                return {'count': 1}
            return {'features': [{'type': 'Feature', 'properties': {'OBJECTID': 1, 'elevation': 10.0},
                                  'geometry': {'type': 'Point', 'coordinates': [LON, LAT]}}]}

        with tempfile.TemporaryDirectory() as d, mock.patch.object(nsw, 'ask', service), \
                contextlib.redirect_stderr(io.StringIO()):
            nsw.fetch(CELL, os.path.join(d, 'X_'), nswheights.LAYERS)
            self.assertEqual(sorted(os.listdir(d)), ['X_contour.geojson', 'X_spotheight.geojson'])
            read = [p['elevation'] for p, _ in nsw.read(os.path.join(d, 'X_'), 'contour')]
        self.assertEqual(read, [10.0])
        self.assertEqual({u.split('/services/')[1].split('/query')[0] for u in asked},
                         {f'NSW_Elevation_and_Depth_Theme_multiCRS/FeatureServer/{i}' for i in (0, 2)})

    def test_lord_howe_island_alone_has_heights_of_its_own(self):
        cat = catalogue.load()
        self.assertEqual({c['id']: c['heights'] for c in cat['cells'] if 'heights' in c}, {'S32E159': nswheights.SOURCE})
        self.assertEqual(catalogue.neighbours(['S32E159'], cat), [])        # no cell shares an edge with it
        wrong = copy.deepcopy(cat)
        catalogue.cell('S32E159', wrong)['heights'] = 'elsewhere'
        self.assertEqual(catalogue.problems(wrong),
                         ["S32E159: heights from 'elsewhere', but there is no pipeline/heights_elsewhere.py"])

    def build(self, rid):
        """The commands of build_region.py for a cell, in order, and the sources it writes into the file."""
        ran, sources = [], []

        def run(cmd, **kw):
            name = next(os.path.basename(w) for w in cmd if w.endswith(('.py', '.ts')) or w == 'osmium')
            ran.append((name, cmd))
            if '--meta' in cmd:
                with open(cmd[cmd.index('--meta') + 1]) as fh:
                    sources.append(json.load(fh)['sources'])
            for flag in ('--out', '-o'):
                if flag in cmd:
                    open(cmd[cmd.index(flag) + 1], 'w').close()

        adapter = mock.Mock(LINE_TOL_M=4.0, source_note=lambda date: 'water')
        with tempfile.TemporaryDirectory() as d, mock.patch.object(build_region, 'run', run), \
                mock.patch.object(build_region.hydro, 'adapter', lambda source: adapter), \
                mock.patch.object(sys, 'argv', ['build_region.py', '--id', rid, '--osm', 'australia.osm.pbf', '--work', d,
                                                '--out', os.path.join(d, 'out'), '--neighbours', d]), \
                contextlib.redirect_stdout(io.StringIO()):
            build_region.main()
        return ran, sources[0]

    def test_only_a_marked_cell_takes_its_heights_from_the_state(self):
        steps = lambda ran: [name for name, _ in ran if name != 'osmium']
        ran, sources = self.build('S32E159')
        # after the vectors, whose sea is its coast, and before the edges and the file, which read the terrain
        self.assertEqual(steps(ran), ['prepare_vectors.py', 'heights_nswelevation.py', 'edge_match.ts', 'encode_region.ts'])
        self.assertEqual(list(sources), ['nswelevation', 'nswhydro', 'osm'])
        cmds = dict(ran)
        dem = cmds['heights_nswelevation.py'][-1]
        self.assertEqual(cmds['encode_region.ts'][cmds['encode_region.ts'].index('--dem') + 1], dem)
        for rid, water in (('S38E145', 'vicmap'), ('S33E152', 'nswhydro')):
            ran, sources = self.build(rid)
            self.assertEqual(steps(ran), ['prepare_dem.py', 'prepare_vectors.py', 'edge_match.ts', 'encode_region.ts'])
            self.assertEqual(list(sources), ['copernicus', water, 'osm'])


if __name__ == '__main__':
    unittest.main()
