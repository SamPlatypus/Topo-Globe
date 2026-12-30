"""Unit tests for New South Wales's hydro adapter (hydro_nswhydro.py). No network: the service is played by a stub.

Run: python -m unittest discover -s pipeline -p 'test_*.py' -v
"""
import contextlib
import io
import json
import os
import tempfile
import unittest
import urllib.parse
from unittest import mock

from shapely.geometry import LineString, MultiLineString, Point, box, mapping

import catalogue
import hydro
import hydro_nswhydro as nsw
from hydro import load_hydro

CELL = (146.0, -35.0, 147.0, -34.0)
LAT = -34.5
DEG = 1 / 111000  # about a metre


def feature(geom, **props):
    return {'type': 'Feature', 'properties': props, 'geometry': geom and mapping(geom)}


def line(geom, sub=1, typ=1, rel=9, name=None, name_type=None):
    return feature(geom, classsubtype=sub, hydrotype=typ, relevance=rel, hydroname=name, hydronametype=name_type)


def area(geom, sub=1, typ=1, per=1, name=None, name_type=None):
    return feature(geom, classsubtype=sub, hydrotype=typ, perenniality=per, hydroname=name, hydronametype=name_type)


def load(**layers):
    """nsw.load() on raw files made of the given features."""
    with tempfile.TemporaryDirectory() as d:
        prefix = os.path.join(d, 'X_')
        for layer in nsw.LAYERS:
            with open(f'{prefix}{layer}.geojson', 'w') as fh:
                json.dump({'type': 'FeatureCollection', 'features': layers.get(layer, [])}, fh)
        return nsw.load(prefix)


class MappingTest(unittest.TestCase):
    def test_line_classes(self):
        self.assertEqual(nsw.line_class(1, 1), hydro.W_STREAM)
        self.assertEqual(nsw.line_class(1, 1, river=True), hydro.W_RIVER)
        self.assertEqual(nsw.line_class(1, 0), hydro.W_STREAM)      # undefined centreline
        for typ in (3, 4, 5):                                       # canal or drain, race, spillway
            self.assertEqual(nsw.line_class(1, typ), hydro.W_CHANNEL)
            self.assertEqual(nsw.line_class(1, typ, river=True), hydro.W_CHANNEL)
        self.assertIsNone(nsw.line_class(1, 6))                     # tunnel, siphon
        self.assertIsNone(nsw.line_class(2, 0))                     # connector of a creek, or without a name
        self.assertEqual(nsw.line_class(2, 0, river=True), hydro.W_CONNECTOR)
        self.assertIsNone(nsw.line_class(3, 1))                     # shoreline
        self.assertIsNone(nsw.line_class(None, None))

    def test_a_river_by_its_type_or_its_name(self):
        self.assertTrue(nsw.is_river('MURRAY', 'RIVER'))
        for name in ('EDWARD RIVER / KOLETY', 'THE BRANCH RIVER', 'RIVER LETT'):
            self.assertTrue(nsw.is_river(name, None), name)
        self.assertFalse(nsw.is_river('RIVERSIDE', 'CREEK'))
        self.assertFalse(nsw.is_river('PADDYS RIVER', 'CREEK'))     # the type decides where there is one
        self.assertFalse(nsw.is_river('RIVERVIEW', None))
        self.assertFalse(nsw.is_river(None, None))

    def test_names(self):
        self.assertEqual(nsw.full_name('MURRAY', 'RIVER'), 'Murray River')
        self.assertEqual(nsw.full_name('WAMBUUL / MACQUARIE', 'RIVER'), 'Wambuul / Macquarie River')
        self.assertEqual(nsw.full_name('LAKE GEORGE', None), 'Lake George')
        self.assertEqual(nsw.full_name('BUNDURE NO 3', 'CHANNEL'), 'Bundure No 3 Channel')
        self.assertEqual(nsw.full_name(None, None), '')
        self.assertEqual(nsw.full_name('', ''), '')

    def test_centrelines_inside_river_areas(self):
        river, stream, connector = hydro.W_RIVER, hydro.W_STREAM, hydro.W_CONNECTOR
        self.assertEqual([nsw.inside_area(river, h) for h in (2, 1, 0)], [(connector, 2), (connector, 2), (connector, 0)])
        self.assertEqual([nsw.inside_area(stream, h) for h in (2, 1, 0)], [(connector, 1), None, None])

    def test_relevance_gives_the_hierarchy(self):
        self.assertEqual([nsw.hierarchy(r) for r in range(1, 11)], [2, 2, 2, 2, 2, 2, 1, 0, 0, 0])
        self.assertEqual([nsw.hierarchy(r) for r in (0, None)], [0, 0])


class LoadTest(unittest.TestCase):
    def test_raw_layers_are_mapped(self):
        b = [box(146.1 + i / 10, -34.9, 146.15 + i / 10, -34.8) for i in range(8)]
        src = load(
            hydroarea=[area(b[0], name='LAKE WYANGAN'), area(b[1], per=3, name='BARREN BOX', name_type='SWAMP'),
                       area(b[2], per=2), area(b[3], typ=2, name='TOP', name_type='TANK'),
                       area(b[4], sub=2, name='MURRUMBIDGEE', name_type='RIVER'), area(b[5], sub=2, typ=2, per=3),
                       area(None)],
            dlsarea=[feature(b[6], classsubtype=8, generalname=None), feature(b[7], classsubtype=2, generalname=None),
                     feature(b[7], classsubtype=9, generalname=None)],
            hydroline=[line(LineString([(146.1, -34.5), (146.9, -34.5)]), typ=3, rel=7, name='MAIN', name_type='CANAL'),
                       line(MultiLineString([[(146.1, -34.4), (146.2, -34.4)], [(146.3, -34.4), (146.4, -34.4)]])),
                       line(LineString([(146.1, -34.3), (146.2, -34.3)]), sub=2, typ=0)],
            ancillaryhydropoint=[feature(Point(146.5, -34.2), ancillaryhydrotype=6, generalname='HORSESHOE FALLS'),
                                 feature(Point(146.6, -34.2), ancillaryhydrotype=3, generalname=None),
                                 feature(Point(146.7, -34.2), ancillaryhydrotype=4, generalname='BLACK SPRING'),
                                 feature(Point(146.8, -34.2), ancillaryhydrotype=1, generalname='A BORE')])
        self.assertEqual((src.source, src.state, src.line_tol_m, src.area_tol_m), ('nswhydro', 'NSW', 4.0, 3.0))
        self.assertTrue(src.join_sea)   # its harbours stop short of the sea (NSW.md 4.5)
        self.assertEqual([(a.cls, a.salt, a.name, a.water) for a in src.areas], [
            (hydro.A_RIVER, False, '', hydro.MAINLY_DRY), (hydro.A_WETLAND, False, '', ''),    # dry swamp, wet swamp
            (hydro.A_LAKE, False, 'Lake Wyangan', hydro.PERENNIAL), (hydro.A_LAKE, False, 'Barren Box Swamp', hydro.MAINLY_DRY),
            (hydro.A_LAKE, False, '', ''), (hydro.A_LAKE, False, 'Top Tank', hydro.PERENNIAL),
            (hydro.A_RIVER, False, 'Murrumbidgee River', hydro.PERENNIAL), (hydro.A_RIVER, False, '', hydro.MAINLY_DRY)])
        self.assertEqual(len(src.flats), 1)
        self.assertEqual([(c, n, h) for c, n, h, _ in src.lines], [
            (hydro.W_CHANNEL, 'Main Canal', 1), (hydro.W_STREAM, '', 0), (hydro.W_STREAM, '', 0)])
        self.assertEqual(src.points, [(hydro.P_WATERFALL, 'Horseshoe Falls', 146.5, -34.2), (hydro.P_RAPID, '', 146.6, -34.2),
                                      (hydro.P_SPRING, 'Black Spring', 146.7, -34.2)])

    def test_centrelines_are_cut_at_river_areas(self):
        river = box(146.3, -34.6, 146.5, -34.4)

        def across(lat, **kw):
            return line(LineString([(146.1, lat), (146.7, lat)]), **kw)

        src = load(hydroarea=[area(river, sub=2)], hydroline=[
            across(-34.5, rel=4, name='MURRUMBIDGEE', name_type='RIVER'), across(-34.51, rel=6, name='YANCO', name_type='CREEK'),
            across(-34.52, rel=7, name='BUNDIDGERRY', name_type='CREEK'), across(-34.53, rel=9), across(-34.54, typ=3)])
        got = {}
        for c, n, h, g in src.lines:
            got.setdefault(n or c, []).append((c, h, round(g.bounds[0], 6), round(g.bounds[2], 6)))
        W, E = (146.1, 146.3), (146.5, 146.7)          # the parts outside the area
        self.assertEqual({k: sorted(v) for k, v in got.items()}, {
            'Murrumbidgee River': [(hydro.W_RIVER, 2, *W), (hydro.W_RIVER, 2, *E), (hydro.W_CONNECTOR, 2, 146.3, 146.5)],
            'Yanco Creek': [(hydro.W_STREAM, 2, *W), (hydro.W_STREAM, 2, *E), (hydro.W_CONNECTOR, 1, 146.3, 146.5)],
            'Bundidgerry Creek': [(hydro.W_STREAM, 1, *W), (hydro.W_STREAM, 1, *E)],
            hydro.W_STREAM: [(hydro.W_STREAM, 0, *W), (hydro.W_STREAM, 0, *E)],
            hydro.W_CHANNEL: [(hydro.W_CHANNEL, 0, 146.1, 146.7)]})        # a canal is never cut

    def test_scraps_of_the_cut_are_dropped(self):
        # a creek that ends 3 m inside a river area, and one that only touches it
        river = box(146.3, -34.6, 146.5, -34.4)
        src = load(hydroarea=[area(river, sub=2)], hydroline=[
            line(LineString([(146.1, -34.5), (146.3 + 3 * DEG, -34.5)]), rel=1),
            line(LineString([(146.1, -34.55), (146.3, -34.55)]), rel=1)])
        self.assertEqual([c for c, _, _, _ in src.lines], [hydro.W_STREAM, hydro.W_STREAM])
        self.assertTrue(all(g.bounds[2] <= 146.3 for _, _, _, g in src.lines))

    def test_an_invalid_river_area_still_cuts(self):
        bow_tie = {'type': 'Polygon', 'coordinates': [[[146.3, -34.6], [146.5, -34.4], [146.5, -34.6], [146.3, -34.4], [146.3, -34.6]]]}
        a = area(box(0, 0, 1, 1), sub=2)
        a['geometry'] = bow_tie
        src = load(hydroarea=[a], hydroline=[line(LineString([(146.1, -34.55), (146.7, -34.55)]), rel=1)])
        self.assertIn(hydro.W_CONNECTOR, [c for c, _, _, _ in src.lines])

    def test_the_links_of_a_river_are_kept(self):
        def link(lat, **kw):
            return line(LineString([(146.1, lat), (146.7, lat)]), sub=2, typ=0, **kw)

        src = load(hydroline=[
            link(-34.5, rel=3, name='PAROO', name_type='RIVER'), link(-34.51, rel=9, name='EDWARD RIVER / KOLETY'),
            link(-34.52, rel=3, name='CUTTABURRA', name_type='CREEK'), link(-34.53, rel=3)])
        # as a river inside a river area: from the zoom its river shows from (hierarchy 2 or 0)
        self.assertEqual([(c, n, h) for c, n, h, _ in src.lines],
                         [(hydro.W_CONNECTOR, 'Paroo River', 2), (hydro.W_CONNECTOR, 'Edward River / Kolety', 0)])

    def test_dry_swamps_lie_under_the_creeks_and_beside_the_rivers(self):
        swamp, river = box(146.2, -34.8, 146.6, -34.4), box(146.5, -34.7, 146.9, -34.5)
        named = box(146.2, -34.3, 146.4, -34.2)
        src = load(
            dlsarea=[feature(swamp, classsubtype=9, generalname=None), feature(named, classsubtype=9, generalname='REEDY LAKE')],
            hydroarea=[area(river, sub=2, name='WILLANDRA', name_type='CREEK')],
            hydroline=[line(LineString([(146.1, -34.75), (146.7, -34.75)]), name='MIDDLE', name_type='CREEK')])
        first, second, third = src.areas
        self.assertEqual((first.cls, first.name, first.water), (hydro.A_RIVER, '', hydro.MAINLY_DRY))
        self.assertAlmostEqual(first.geom.area, 0.4 * 0.4 - 0.1 * 0.2)       # without the river area over it
        self.assertAlmostEqual(first.geom.intersection(river).area, 0)
        self.assertEqual((second.cls, second.name, second.water), (hydro.A_LAKE, 'Reedy Lake', hydro.MAINLY_DRY))
        self.assertEqual((third.name, third.geom.area), ('Willandra Creek', river.area))
        with contextlib.redirect_stderr(io.StringIO()):
            lines, areas, _ = load_hydro([src], *CELL, LAT)
        self.assertEqual([(a['c'], a['n'], a.get('d')) for a in areas],
                         [(hydro.A_RIVER, '', 1), (hydro.A_LAKE, 'Reedy Lake', 1), (hydro.A_RIVER, 'Willandra Creek', None)])
        # the creek crosses the swamp in one piece and keeps its name there
        self.assertEqual([(ln['c'], ln['n'], len(ln['p'])) for ln in lines], [(hydro.W_STREAM, 'Middle Creek', 2)])

    def test_the_marks_reach_the_file(self):
        """A perennial lake under OSM salt water stays fresh; a mainly dry one is marked dry (hydro.load_hydro)."""
        lakes = [box(146.1, -34.9, 146.2, -34.8), box(146.3, -34.9, 146.4, -34.8), box(146.5, -34.9, 146.6, -34.8)]
        src = load(hydroarea=[area(lakes[0], per=1, name='LAKE MACQUARIE'), area(lakes[1], per=2, name='LAKE COWAL'),
                              area(lakes[2], per=3, name='LAKE MUNGO')])
        with contextlib.redirect_stderr(io.StringIO()):
            _, areas, _ = load_hydro([src], *CELL, LAT, osm_salt=lakes[:2])
        self.assertEqual({a['n']: (a.get('s'), a.get('d')) for a in areas},
                         {'Lake Macquarie': (None, None), 'Lake Cowal': (1, None), 'Lake Mungo': (None, 1)})


class CellsTest(unittest.TestCase):
    def test_new_south_wales_has_97_cells(self):
        cat = catalogue.load()
        mine = [c for c in cat['cells'] if 'NSW' in catalogue.states_in(c, cat)]
        self.assertEqual(len(mine), 97)
        for c in mine:
            self.assertIn(('NSW', nsw.SOURCE), catalogue.hydro_sources(c, cat))
        # 14 were built by Victoria and keep their file names; the other 83 are New South Wales's
        self.assertEqual(sum(c['builtBy'] == 'VIC' and c['file'] == f"vic_{c['id']}.topo" for c in mine), 14)
        self.assertEqual(sum(c['builtBy'] in (None, 'NSW') and c['file'] == f"nsw_{c['id']}.topo" for c in mine), 83)


class Service:
    """Plays the portal: `total` features, answered in pages. `faults` are raised or answered first."""

    def __init__(self, total, faults=(), lost=0):
        self.total, self.faults, self.lost, self.queries = total, list(faults), lost, []

    def __call__(self, url, timeout):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        self.queries.append(q)
        if self.faults:
            fault = self.faults.pop(0)
            if isinstance(fault, Exception):
                raise fault
            return io.BytesIO(json.dumps(fault).encode())
        if q.get('returnCountOnly'):
            return io.BytesIO(json.dumps({'count': self.total}).encode())
        start = int(q['resultOffset'])
        ids = range(start, min(start + int(q['resultRecordCount']), self.total))
        if self.lost and start:
            self.lost -= 1
            ids = ids[1:]
        return io.BytesIO(json.dumps({'features': [{'properties': {'OBJECTID': i}} for i in ids]}).encode())


class FetchTest(unittest.TestCase):
    box = (145.995, -35.005, 147.005, -33.995)

    def run_layer(self, service, layer='hydroline'):
        log = io.StringIO()
        with mock.patch('urllib.request.urlopen', service), mock.patch('time.sleep'), contextlib.redirect_stderr(log):
            return [f['properties']['OBJECTID'] for f in nsw.fetch_layer(layer, self.box)], log.getvalue()

    def test_every_page_is_fetched_in_order(self):
        for total, pages in ((0, 0), (1, 1), (2000, 1), (4500, 3)):
            s = Service(total)
            ids, _ = self.run_layer(s)
            self.assertEqual(ids, list(range(total)))
            self.assertEqual(len(s.queries), 1 + pages)

    def test_the_count_and_the_pages_ask_for_the_same_box(self):
        s = Service(2500)
        self.run_layer(s, 'dlsarea')
        same = {tuple(q[k] for k in ('where', 'geometry', 'inSR', 'outSR', 'spatialRel')) for q in s.queries}
        self.assertEqual(same, {('classsubtype IN (2,8,9)', '145.995000,-35.005000,147.005000,-33.995000', '7844', '7844',
                                 'esriSpatialRelIntersects')})

    def test_an_error_inside_an_answer_is_retried(self):
        s = Service(3, faults=[{'error': {'code': 500, 'message': 'busy'}}, OSError('connection reset')])
        ids, log = self.run_layer(s)
        self.assertEqual(ids, [0, 1, 2])
        self.assertIn('busy', log)
        self.assertIn('connection reset', log)

    def test_a_missing_feature_is_noticed(self):
        ids, log = self.run_layer(Service(2500, lost=1))     # once: asked again
        self.assertEqual(len(ids), 2500)
        self.assertIn('2499 of 2500', log)
        with self.assertRaises(SystemExit) as e:             # every time: the build stops
            self.run_layer(Service(2500, lost=9))
        self.assertIn('only 2499 of 2500', str(e.exception))


if __name__ == '__main__':
    unittest.main()
