"""Unit tests for the border method's zones (make_zones.py) and the catalogue (catalogue.py).

Run: python -m unittest discover -s pipeline -p 'test_*.py' -v
"""
import copy
import os
import re
import unittest

from shapely.geometry import LineString, Point, box

import build_region
import catalogue
import hydro
from hydro import HydroInput, load_hydro
from make_zones import zones_for

CELL = (146.0, -37.0, 147.0, -36.0)
CELL_AREA = 1.0


def partition_problems(zones):
    out = []
    total = sum(z.area for z in zones.values())
    if abs(total - CELL_AREA) > 1e-9:
        out.append(f'zones cover {total} of {CELL_AREA}')
    names = list(zones)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if zones[a].intersection(zones[b]).area > 1e-12:
                out.append(f'{a} and {b} overlap')
    return out


class ZonesTest(unittest.TestCase):
    # a border on 146.4 E, the coast on 36.8 S, the sea south of it
    vic = box(145.0, -36.8, 146.4, -35.0)
    nsw = box(146.4, -36.8, 148.0, -35.0)

    def test_land_and_sea_are_split_without_gap_or_overlap(self):
        z = zones_for({'VIC': self.vic, 'NSW': self.nsw}, *CELL, ['VIC', 'NSW'])
        self.assertEqual(partition_problems(z), [])
        # land: the official boundary
        self.assertTrue(z['VIC'].covers(Point(146.2, -36.5)))
        self.assertTrue(z['NSW'].covers(Point(146.6, -36.5)))
        # sea: the nearest coast
        self.assertTrue(z['VIC'].covers(Point(146.2, -36.95)))
        self.assertTrue(z['NSW'].covers(Point(146.6, -36.95)))
        self.assertAlmostEqual(z['VIC'].area, 0.4, places=3)

    def test_land_of_a_state_not_built_goes_to_the_nearest_built_state(self):
        sa = box(145.0, -37.5, 146.1, -36.8)  # under VIC's coast in the west of the cell
        z = zones_for({'VIC': self.vic, 'NSW': self.nsw, 'SA': sa}, *CELL, ['VIC', 'NSW'])
        self.assertEqual(sorted(z), ['NSW', 'VIC'])
        self.assertEqual(partition_problems(z), [])
        self.assertTrue(z['VIC'].covers(Point(146.05, -36.9)))

    def test_the_first_state_wins_where_official_polygons_overlap(self):
        nsw = box(146.3, -36.8, 148.0, -35.0)  # overlaps VIC by 0.1 degree
        z = zones_for({'VIC': self.vic, 'NSW': nsw}, *CELL, ['VIC', 'NSW'])
        self.assertEqual(partition_problems(z), [])
        self.assertTrue(z['VIC'].covers(Point(146.35, -36.5)))

    def test_each_state_draws_its_own_water_in_a_shared_cell(self):
        z = zones_for({'VIC': self.vic, 'NSW': self.nsw}, *CELL, ['VIC', 'NSW'])
        river = LineString([(146.1, -36.5), (146.9, -36.5)])  # crosses the border; both states map it
        vic = HydroInput('vicmap', 'VIC', 4.0, 3.0, lines=[(hydro.W_RIVER, 'Border River', 2, river)], areas=[], flats=[], points=[])
        nsw = HydroInput('nswtest', 'NSW', 4.0, 3.0, lines=[(hydro.W_RIVER, 'Border River', 2, river)], areas=[], flats=[], points=[])
        lines, _, _ = load_hydro([vic, nsw], *CELL, -36.5, zones=z)
        spans = sorted((min(x for x, _ in l['p']), max(x for x, _ in l['p'])) for l in lines)
        self.assertEqual(spans, [(146.1 * 50000, 146.4 * 50000), (146.4 * 50000, 146.9 * 50000)])

    def test_a_zones_file_must_name_every_source(self):
        vic = HydroInput('vicmap', 'VIC', 4.0, 3.0, lines=[], areas=[], flats=[], points=[])
        nsw = HydroInput('nswtest', 'NSW', 4.0, 3.0, lines=[], areas=[], flats=[], points=[])
        with self.assertRaises(ValueError):
            load_hydro([vic, nsw], *CELL, -36.5, zones={'VIC': self.vic})


class CatalogueTest(unittest.TestCase):
    cat = catalogue.load()

    def test_the_catalogue_is_consistent(self):
        self.assertEqual(catalogue.problems(self.cat), [])

    def test_victoria_keeps_its_40_cells_and_file_names(self):
        vic = catalogue.ids('VIC', self.cat)
        self.assertEqual(len(vic), 40)
        self.assertEqual(catalogue.ids('all', self.cat), vic)
        for cid in vic:
            self.assertEqual(catalogue.cell(cid, self.cat)['file'], f'vic_{cid}.topo')

    def test_bounds_from_the_south_west_corner(self):
        self.assertEqual(catalogue.bounds('S38E145'), (145, -38, 146, -37))
        self.assertEqual(catalogue.bounds('N01W002'), (-2, 1, -1, 2))

    def test_the_sliver_rule(self):
        # 3.7 km2 of NSW in S37E145: not shared; 10,040 km2 in S36E146: shared, but NSW is not built yet
        self.assertEqual(catalogue.states_in(catalogue.cell('S37E145', self.cat), self.cat), ['VIC'])
        self.assertEqual(catalogue.states_in(catalogue.cell('S36E146', self.cat), self.cat), ['VIC', 'NSW'])
        self.assertEqual(catalogue.hydro_sources(catalogue.cell('S36E146', self.cat), self.cat), [('VIC', 'vicmap')])

    def test_a_cell_shared_by_two_built_states_needs_its_zones_file(self):
        cat = copy.deepcopy(self.cat)
        for st in cat['states']:
            if st['code'] == 'NSW':
                st.update(hydro='nswtest', built=True)
        self.assertEqual(catalogue.hydro_sources(catalogue.cell('S36E146', cat), cat), [('VIC', 'vicmap'), ('NSW', 'nswtest')])
        if not os.path.exists(build_region.zones_path('S36E146')):
            with self.assertRaises(SystemExit):
                build_region.plan('S36E146', cat)
        # a cell NSW does not share stays Victoria's alone
        self.assertEqual(build_region.plan('S37E145', cat)[2], [('VIC', 'vicmap')])

    def test_a_cell_can_include_a_state_under_the_sliver_rule(self):
        # Lord Howe Island (owner's decision, 29 Dec 2026): 14.3 km2 of NSW, listed whatever it measures
        cat = copy.deepcopy(self.cat)
        for st in cat['states']:
            if st['code'] == 'NSW':
                st.update(hydro='nswtest')
        lhi = {'id': 'S32E159', 'name': 'Lord Howe Island', 'file': 'nsw_S32E159.topo', 'builtBy': None,
               'land': {'NSW': 14.3}}
        cat['cells'].append(lhi)
        self.assertEqual(catalogue.states_in(lhi, cat), [])
        with self.assertRaises(SystemExit):           # no source: the build would stop
            build_region.plan('S32E159', cat)
        lhi['include'] = ['NSW']
        self.assertEqual(catalogue.states_in(lhi, cat), ['NSW'])
        self.assertEqual(build_region.plan('S32E159', cat)[2], [('NSW', 'nswtest')])
        self.assertEqual(build_region.plan('S32E159', cat)[3], None)   # one source: no zones file
        lhi['include'] = ['QLD']                       # a state with no land in the cell
        self.assertIn('S32E159: include must list states that have land in the cell', catalogue.problems(cat))

    def test_the_neighbours_of_a_run(self):
        self.assertEqual(catalogue.neighbours(['S39E140'], self.cat), ['vic_S39E141.topo', 'vic_S38E140.topo'])
        self.assertEqual(catalogue.neighbours(catalogue.ids('all', self.cat), self.cat), [])

    def test_the_app_workflow_tests_the_catalogue_sample(self):
        with open(os.path.join(catalogue.ROOT, '.github', 'workflows', 'app.yml')) as fh:
            m = re.search(r'SAMPLE_REGION: (\S+)', fh.read())
        self.assertEqual(m.group(1), self.cat['sample'])
        self.assertEqual(catalogue.cell(self.cat['sample'], self.cat)['file'], f'vic_{self.cat["sample"]}.topo')


if __name__ == '__main__':
    unittest.main()
