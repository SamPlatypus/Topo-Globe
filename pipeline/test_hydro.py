"""Unit tests for the hydro brick (hydro.py) and Victoria's adapter (hydro_vicmap.py).

Run: python -m unittest discover -s pipeline -p 'test_*.py' -v
"""
import json
import os
import tempfile
import unittest

from shapely.geometry import LineString, Polygon, box, mapping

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
        self.assertFalse(src.join_sea)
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


class SeaGapTest(unittest.TestCase):
    """A state's water is stretched to the sea where OSM has water between the two (core 6.4)."""
    M = 1 / 111000                                    # about a metre, north to south
    coast = -36.5                                     # the sea is south of this line, in the whole cell
    sea = box(146.0, -37.0, 147.0, -36.5)

    def strip(self, metres, **more):
        """A state's harbour that ends this far north of the sea, and the same harbour in OSM, down to the sea."""
        top = self.coast + metres * self.M
        args = {'areas': [(hydro.A_LAKE, False, 'Sydney Harbour', box(146.4, top, 146.41, -36.48), hydro.PERENNIAL)],
                'osm': [box(146.4, self.coast, 146.41, -36.48)], 'join': True, 'zones': None, **more}
        nsw = source('NSW', areas=args['areas'])
        nsw.join_sea = args['join']
        sources = [nsw] if args['zones'] is None else [source('VIC'), nsw]
        _, areas, _ = load_hydro(sources, *CELL, LAT, sea=self.sea, zones=args['zones'], osm_rivers=args['osm'])
        return {a['n']: a for a in areas}

    def south(self, area):
        """How many metres north of the sea the area ends (negative: it reaches into the sea)."""
        return (min(y for ring in area['r'] for _, y in ring) / 50000 - self.coast) / self.M

    def test_a_harbour_that_stops_short_is_stretched_to_the_sea(self):
        areas = self.strip(63)
        self.assertEqual(list(areas), ['Sydney Harbour'])          # stretched, not a second area beside it
        self.assertLess(self.south(areas['Sydney Harbour']), 0)
        self.assertGreater(self.south(areas['Sydney Harbour']), -10)   # a few metres over, no more

    def test_only_for_a_source_that_asks_for_it(self):
        self.assertGreater(self.south(self.strip(63, join=False)['Sydney Harbour']), 60)

    def test_land_between_the_two_stays_land(self):
        # a lagoon behind a beach: OSM's water ends at the beach too
        beach = [box(146.4, self.coast + 63 * self.M, 146.41, -36.48)]
        self.assertGreater(self.south(self.strip(63, osm=beach)['Sydney Harbour']), 60)

    def test_a_strip_narrower_than_the_limit_is_left(self):
        self.assertGreater(self.south(self.strip(hydro.SEA_GAP_M - 2)['Sydney Harbour']), 2)

    def test_osm_can_cut_the_river_into_sections(self):
        # the last section touches the sea, and only the next one touches the state's water
        mid = self.coast + 200 * self.M
        sections = [box(146.4, self.coast, 146.41, mid), box(146.4, mid, 146.41, -36.48)]
        self.assertLess(self.south(self.strip(300, osm=sections)['Sydney Harbour']), 0)

    def test_a_river_far_inland_is_no_strip(self):
        # the Genoa River: an area in OSM for 52 km, a line in the state's data
        self.assertGreater(self.south(self.strip(1500)['Sydney Harbour']), 1490)

    def test_joined_to_the_lake_or_river_it_lies_against_the_most(self):
        top = self.coast + 63 * self.M
        areas = self.strip(63, areas=[(hydro.A_WETLAND, False, 'Swamp', box(146.4, self.coast, 146.41, -36.48)),
                                      (hydro.A_RIVER, False, 'Creek', box(146.4, top, 146.402, -36.48)),
                                      (hydro.A_LAKE, False, 'Harbour', box(146.402, top, 146.41, -36.48))])
        self.assertLess(self.south(areas['Harbour']), 0)
        self.assertGreater(self.south(areas['Creek']), 60)
        self.assertAlmostEqual(self.south(areas['Swamp']), 0, delta=2)

    def test_a_pond_behind_a_narrow_bank_is_not_taken_in(self):
        pond = box(146.41 + 4 * self.M, self.coast + 10 * self.M, 146.415, -36.48)   # beside the harbour, not on the sea
        areas = self.strip(63, osm=[box(146.4, self.coast, 146.41, -36.48), pond])
        self.assertEqual(list(areas), ['Sydney Harbour'])
        self.assertFalse(Polygon([(x / 50000, y / 50000) for x, y in areas['Sydney Harbour']['r'][0]]).intersects(pond))

    def test_a_line_of_land_in_both_maps_does_not_send_it_to_another_lake(self):
        top = self.coast + 63 * self.M
        far, harbour = box(146.7, -36.3, 146.71, -36.29), box(146.4, top, 146.41, -36.48)
        areas = [hydro.Area(hydro.A_LAKE, False, 'Far Lake', far), hydro.Area(hydro.A_LAKE, False, 'Harbour', harbour)]
        strip = box(146.4, self.coast, 146.41, top - 2 * self.M)   # 2 m of land between it and the harbour
        out, strips = hydro.stretch_to_sea(areas, [strip], self.sea, *hydro.m_per_deg(LAT))
        self.assertEqual(len(strips), 1)
        self.assertTrue(out[0].geom.equals(far))
        self.assertGreater(out[1].geom.area, harbour.area)

    def test_in_a_shared_cell_only_in_its_own_zone(self):
        zones = {'VIC': box(146.0, -37.0, 146.405, -36.0), 'NSW': box(146.405, -37.0, 147.0, -36.0)}
        areas = self.strip(63, zones=zones)
        self.assertLess(self.south(areas['Sydney Harbour']), 0)
        self.assertEqual(min(x for ring in areas['Sydney Harbour']['r'] for x, _ in ring), round(146.405 * 50000))


if __name__ == '__main__':
    unittest.main()
