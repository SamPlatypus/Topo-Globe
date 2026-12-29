"""Unit tests for the hydro brick (hydro.py) and Victoria's adapter (hydro_vicmap.py).

Run: python -m unittest discover -s pipeline -p 'test_*.py' -v
"""
import json
import os
import tempfile
import unittest

from shapely.geometry import LineString, box, mapping

import hydro
import hydro_vicmap
from hydro import HydroInput, load_hydro, title_case

LAT = -36.5
CELL = (146.0, -37.0, 147.0, -36.0)


class AdapterRegistryTest(unittest.TestCase):
    def test_every_adapter_has_the_interface(self):
        for source_id in hydro.ADAPTERS:
            m = hydro.adapter(source_id)
            self.assertEqual(m.SOURCE, source_id)
            self.assertTrue(m.STATE.isupper())
            self.assertGreater(m.LINE_TOL_M, 0)
            self.assertGreater(m.AREA_TOL_M, 0)
            for fn in ('fetch', 'load', 'source_note'):
                self.assertTrue(callable(getattr(m, fn)), (source_id, fn))
            self.assertIn('2026-12-29', m.source_note('2026-12-29'))


class VicmapMappingTest(unittest.TestCase):
    def test_watercourse_classes(self):
        lc = hydro_vicmap.line_class
        self.assertEqual(lc('watercourse_river'), hydro.W_RIVER)
        self.assertEqual(lc('watercourse_stream'), hydro.W_STREAM)
        self.assertEqual(lc('connector_structure'), hydro.W_STREAM)
        for t in ('watercourse_channel', 'watercourse_drain', 'watercourse_channel_drain'):
            self.assertEqual(lc(t), hydro.W_CHANNEL)
        self.assertEqual(lc('connector_river'), hydro.W_CONNECTOR)
        self.assertIsNone(lc('connector_waterbody'))  # links through lakes and swamps are not drawn
        self.assertIsNone(lc(''))

    def test_hierarchy(self):
        self.assertEqual([hydro_vicmap.HIER.get(h, 0) for h in ('H', 'M', 'L', None, 'X')], [2, 1, 0, 0, 0])

    def test_points(self):
        pc = hydro_vicmap.point_class
        self.assertEqual([pc('waterfall'), pc('rapid'), pc('spring')], [hydro.P_WATERFALL, hydro.P_RAPID, hydro.P_SPRING])
        self.assertIsNone(pc('dam_wall'))

    def test_names_in_capitals_become_proper_case(self):
        self.assertEqual(title_case('MURRAY RIVER'), 'Murray River')
        self.assertEqual(title_case('MCKENZIE CREEK'), 'McKenzie Creek')
        self.assertEqual(title_case("O'BRIENS CROSSING"), "O'Briens Crossing")
        self.assertEqual(title_case('WAL-WAL SWAMP'), 'Wal-Wal Swamp')
        self.assertEqual(title_case(''), '')


def feature(geom, **props):
    return {'type': 'Feature', 'properties': props, 'geometry': mapping(geom)}


class VicmapLoadTest(unittest.TestCase):
    def test_raw_layers_are_mapped(self):
        with tempfile.TemporaryDirectory() as d:
            prefix = os.path.join(d, 'X_')
            layers = {
                'hy_water_area_polygon': [
                    feature(box(146.1, -36.9, 146.2, -36.8), feature_type_code='wb_lake_salt', name='LAKE TYRRELL'),
                    feature(box(146.3, -36.9, 146.4, -36.8), feature_type_code='flat_sti', name=''),
                    feature(box(146.5, -36.9, 146.6, -36.8), feature_type_code='wetland_swamp', name=None),
                    feature(box(146.7, -36.9, 146.8, -36.8), feature_type_code='landfill', name=''),
                ],
                'hy_watercourse': [
                    feature(LineString([(146.1, -36.5), (146.9, -36.5)]), feature_type_code='watercourse_river',
                            name='MURRAY RIVER', hierarchy='H'),
                    feature(LineString([(146.1, -36.4), (146.9, -36.4)]), feature_type_code='connector_waterbody'),
                ],
                'hy_water_point': [
                    {'type': 'Feature', 'properties': {'feature_type_code': 'waterfall', 'name': 'STEAVENSON FALLS'},
                     'geometry': {'type': 'Point', 'coordinates': [146.5, -36.5]}},
                    {'type': 'Feature', 'properties': {'feature_type_code': 'bore', 'name': ''},
                     'geometry': {'type': 'Point', 'coordinates': [146.6, -36.5]}},
                ],
            }
            for layer, feats in layers.items():
                with open(f'{prefix}{layer}.geojson', 'w') as fh:
                    json.dump({'type': 'FeatureCollection', 'features': feats}, fh)
            src = hydro_vicmap.load(prefix)
        self.assertEqual((src.source, src.state, src.line_tol_m, src.area_tol_m), ('vicmap', 'VIC', 4.0, 3.0))
        self.assertEqual([(c, s, n) for c, s, n, _ in src.areas], [(hydro.A_LAKE, True, 'Lake Tyrrell'), (hydro.A_WETLAND, False, '')])
        self.assertEqual(len(src.flats), 1)
        self.assertEqual([(c, n, h) for c, n, h, _ in src.lines], [(hydro.W_RIVER, 'Murray River', 2)])
        self.assertEqual(src.points, [(hydro.P_WATERFALL, 'Steavenson Falls', 146.5, -36.5)])


def source(state, areas=(), lines=(), points=()):
    s = HydroInput(state.lower(), state, 4.0, 3.0)
    s.areas = list(areas)
    s.lines = list(lines)
    s.points = list(points)
    return s


class LakeMarksTest(unittest.TestCase):
    """How a lake is marked salt or dry, and a river area dry (core 6.4)."""
    lake = box(146.2, -36.7, 146.4, -36.3)
    osm_salt = [box(146.1, -36.8, 146.5, -36.2)]   # OSM salt water over the whole lake

    def marks(self, *area, osm_salt=()):
        _, areas, _ = load_hydro([source('NSW', areas=[area])], *CELL, LAT, osm_salt=list(osm_salt))
        self.assertEqual(len(areas), 1)
        return areas[0].get('s'), areas[0].get('d')

    def test_osm_marks_a_lake_salt(self):
        self.assertEqual(self.marks(hydro.A_LAKE, False, 'Lake Tyrrell', self.lake), (None, None))
        self.assertEqual(self.marks(hydro.A_LAKE, False, 'Lake Tyrrell', self.lake, osm_salt=self.osm_salt), (1, None))

    def test_not_one_its_source_calls_perennial(self):
        # Lake Macquarie: salt=yes in OSM, a perennial natural waterbody in NSW Hydrography
        self.assertEqual(self.marks(hydro.A_LAKE, False, 'Lake Macquarie', self.lake, hydro.PERENNIAL, osm_salt=self.osm_salt), (None, None))
        # what the source itself types as salt stays salt
        self.assertEqual(self.marks(hydro.A_LAKE, True, 'Salt Lake', self.lake, hydro.PERENNIAL), (1, None))

    def test_a_mainly_dry_lake_is_marked_dry(self):
        self.assertEqual(self.marks(hydro.A_LAKE, False, 'Lake Mungo', self.lake, hydro.MAINLY_DRY), (None, 1))
        self.assertEqual(self.marks(hydro.A_LAKE, False, 'Pimpara Lake', self.lake, hydro.MAINLY_DRY, osm_salt=self.osm_salt), (1, 1))

    def test_a_mainly_dry_river_area_is_marked_dry_too(self):
        # Willandra Creek in S34E143: a chain of dry lakes that New South Wales maps as a river area
        self.assertEqual(self.marks(hydro.A_RIVER, False, '', self.lake, hydro.MAINLY_DRY, osm_salt=self.osm_salt), (None, 1))
        self.assertEqual(self.marks(hydro.A_RIVER, False, '', self.lake, hydro.PERENNIAL), (None, None))
        self.assertEqual(self.marks(hydro.A_WETLAND, False, '', self.lake, hydro.MAINLY_DRY), (None, None))


class SharedCellTest(unittest.TestCase):
    """Core 12.2: in a cell shared by two built states, each state's water is used only in its own zone."""
    vic_zone = box(146.0, -37.0, 147.0, -36.5)   # the south half
    nsw_zone = box(146.0, -36.5, 147.0, -36.0)   # the north half

    def test_one_source_covers_the_whole_cell(self):
        river = LineString([(146.5, -36.9), (146.5, -36.1)])
        lines, areas, pois = load_hydro([source('VIC', lines=[(hydro.W_RIVER, 'Murray River', 2, river)])], *CELL, LAT)
        ys = [y for l in lines for _, y in l['p']]
        self.assertEqual((min(ys), max(ys)), (round(-36.9 * 50000), round(-36.1 * 50000)))

    def test_each_source_is_cut_to_its_zone(self):
        lake_across = box(146.2, -36.7, 146.4, -36.3)  # mapped by both states
        vic = source('VIC', areas=[(hydro.A_LAKE, False, 'Lake Both', lake_across)],
                     lines=[(hydro.W_RIVER, 'Murray River', 2, LineString([(146.5, -36.9), (146.5, -36.1)]))],
                     points=[(hydro.P_SPRING, 'South Spring', 146.6, -36.8), (hydro.P_SPRING, 'Vicmap North', 146.6, -36.2)])
        nsw = source('NSW', areas=[(hydro.A_LAKE, False, 'Lake Both', lake_across)],
                     lines=[(hydro.W_RIVER, 'Murray River', 2, LineString([(146.52, -36.9), (146.52, -36.1)]))],
                     points=[(hydro.P_SPRING, 'North Spring', 146.7, -36.2)])
        zones = {'VIC': self.vic_zone, 'NSW': self.nsw_zone}
        lines, areas, pois = load_hydro([vic, nsw], *CELL, LAT, zones=zones)
        # the lake is drawn once on each side of the zone line, never twice
        halves = sorted(sorted({y for r in a['r'] for _, y in r}) for a in areas)
        self.assertEqual(len(areas), 2)
        self.assertEqual(halves[0][-1], halves[1][0])  # the two pieces meet on the zone line
        # each river is kept only in its own state's zone
        spans = sorted((min(y for _, y in l['p']), max(y for _, y in l['p'])) for l in lines)
        self.assertEqual(spans, [(round(-36.9 * 50000), round(-36.5 * 50000)), (round(-36.5 * 50000), round(-36.1 * 50000))])
        self.assertEqual(sorted(p['name'] for p in pois), ['North Spring', 'South Spring'])

    def test_osm_lakes_are_added_only_where_no_state_maps_water(self):
        osm = [{'g': box(146.2, -36.7, 146.4, -36.3), 'n': 'OSM Lake', 's': False},
               {'g': box(146.7, -36.7, 146.9, -36.6), 'n': 'Lagoon', 's': False}]
        nsw = source('NSW', areas=[(hydro.A_LAKE, False, 'Lake Both', box(146.2, -36.5, 146.4, -36.3))])
        zones = {'VIC': self.vic_zone, 'NSW': self.nsw_zone}
        _, areas, _ = load_hydro([source('VIC'), nsw], *CELL, LAT, osm_lakes=osm, zones=zones)
        self.assertEqual(sorted(a['n'] for a in areas), ['Lagoon', 'Lake Both'])  # half covered: not added again


if __name__ == '__main__':
    unittest.main()
