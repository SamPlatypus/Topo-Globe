"""Sea from the OSM coastline, checked against places known to be land or sea.

Builds each cell's sea the way the pipeline does (prepare_vectors.sea_polygon / sea_areas) and reports its
area, how many pieces and points it is stored as, and whether each known place lands on the right side.
A cell with no known places still gets its area and pieces reported. Add places to KNOWN as regions are built.
Use an extract whose coastline runs on past the cell, as the build's Australia extract does: a state extract cuts
the coastline at the border, and in a cell where the border meets the coast (S38E149, at Cape Howe) the coastline
then ends inside the cell and the whole cell comes out as sea. sea-points.mts checks a built file instead.

usage: python3 tools/checks/osm_sea.py <extract.osm.pbf> [CELL ...]   (default: every cell in KNOWN)
"""
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'pipeline'))
import osmium  # noqa: E402
from shapely.geometry import Point  # noqa: E402
from prepare_vectors import sea_areas, sea_polygon  # noqa: E402

KNOWN = {  # cell -> {place: (lon, lat, 'land' | 'sea')}
    'S39E140': {'Port MacDonnell': (140.70041, -38.05189, 'land'), 'Allendale East': (140.70975, -38.00444, 'land'),
                'Donovans': (140.96034, -38.01179, 'land'), 'Mount Ruskin (Vic)': (140.9706, -38.04903, 'land'),
                'off Port MacDonnell': (140.70, -38.12, 'sea'), 'off Cape Douglas': (140.59, -38.08, 'sea'),
                'Discovery Bay': (140.96, -38.15, 'sea'), 'open ocean': (140.5, -38.6, 'sea')},
    'S39E141': {'Portland, Percy Street': (141.6010, -38.3390, 'land'), 'Portland Bay': (141.7000, -38.3500, 'sea'),
                'Cape Bridgewater headland': (141.3900, -38.3700, 'land'), 'Bridgewater Bay': (141.4700, -38.3800, 'sea'),
                'Discovery Bay offshore': (141.1500, -38.3000, 'sea'), 'Nelson': (141.0094, -38.0469, 'land'),
                'Swan Lake Campground': (141.31112, -38.21362, 'land'), 'Mount Richmond': (141.41806, -38.26752, 'land'),
                'off Cape Nelson': (141.5500, -38.4700, 'sea'), 'Laurence Rocks': (141.67083, -38.40797, 'land'),
                'Deen Maar (west of 142E)': (141.99809, -38.41960, 'land'), 'open ocean': (141.5, -38.8, 'sea')},
    'S38E147': {'Lakes Entrance, Esplanade': (147.9900, -37.8800, 'land'), 'Bass Strait off Lakes Entrance': (147.9500, -37.9700, 'sea'),
                'Metung': (147.8540, -37.8880, 'land'), 'Bairnsdale': (147.6100, -37.8300, 'land'),
                'Lake King (a lake behind the coast, not sea)': (147.8000, -37.9000, 'land')},
    'S38E148': {'Orbost': (148.45547, -37.70371, 'land'), 'Marlo': (148.53183, -37.79507, 'land'),
                'Corringle Slips Campground': (148.5225, -37.8, 'land'), 'Yerung Estuary Lookout': (148.77375, -37.79013, 'land'),
                'Bemm River': (148.96827, -37.76008, 'land'), 'Lake Tyers Beach': (148.08312, -37.858, 'land'),
                'off Marlo': (148.53, -37.87, 'sea'), 'off Cape Conran': (148.73, -37.86, 'sea'),
                'off Bemm River': (148.97, -37.84, 'sea'), 'open ocean': (148.5, -37.98, 'sea')},
    'S38E149': {'Mallacoota': (149.75692, -37.56034, 'land'), 'Cann River': (149.14995, -37.56568, 'land'),
                'Genoa': (149.59177, -37.47392, 'land'), 'Gipsy Point': (149.68161, -37.47807, 'land'),
                'Thurra River Campground': (149.30826, -37.78085, 'land'), 'Wingan Inlet Campground': (149.49757, -37.74171, 'land'),
                'Shipwreck Creek Campground': (149.69887, -37.64468, 'land'), 'Mallacoota Lookout': (149.82705, -37.43459, 'land'),
                'off Point Hicks': (149.27, -37.86, 'sea'), 'off Mallacoota': (149.80, -37.65, 'sea'),
                'off Cape Howe': (149.95, -37.60, 'sea'), 'south of Gabo Island': (149.92, -37.62, 'sea'),
                'open ocean': (149.5, -37.95, 'sea')},
    'S39E143': {'Colac': (143.58585, -38.33998, 'land'), 'Camperdown': (143.14658, -38.23187, 'land'),
                'Lorne': (143.97482, -38.54117, 'land'), 'Apollo Bay': (143.66915, -38.75474, 'land'),
                'Lavers Hill': (143.39141, -38.67931, 'land'), 'Forrest': (143.71646, -38.51864, 'land'),
                'Princetown': (143.15557, -38.69342, 'land'), 'Lawrys Hill (Cape Otway)': (143.51364, -38.83942, 'land'),
                'Mount Leura': (143.15761, -38.24439, 'land'),
                'Lake Corangamite (a lake, not sea)': (143.45, -38.18, 'land'),
                'off Apollo Bay': (143.70, -38.80, 'sea'), 'off Cape Otway': (143.50, -38.92, 'sea'),
                'off the Twelve Apostles': (143.10, -38.71, 'sea'), 'off Lorne': (143.99, -38.58, 'sea'),
                'open ocean': (143.5, -38.98, 'sea')},
    'S39E144': {'Geelong CBD': (144.3600, -38.1490, 'land'), 'Lara': (144.40883, -38.02353, 'land'),
                'Drysdale': (144.57107, -38.17283, 'land'), 'Leopold': (144.4645, -38.18915, 'land'),
                'Torquay': (144.31341, -38.32666, 'land'), 'Anglesea': (144.18896, -38.40519, 'land'),
                'Ocean Grove': (144.52487, -38.26705, 'land'), 'Bannockburn': (144.17384, -38.04434, 'land'),
                'Arthurs Seat': (144.95071, -38.35364, 'land'), 'Mount Duneed': (144.31586, -38.2404, 'land'),
                'Peters Hill': (144.00397, -38.39656, 'land'),
                'Corio Bay': (144.40, -38.09, 'sea'), 'Port Phillip south': (144.80, -38.20, 'sea'),
                'off Torquay': (144.32, -38.42, 'sea'), 'off Point Lonsdale': (144.60, -38.34, 'sea'),
                'off Cape Schanck': (144.88, -38.55, 'sea'), 'open ocean': (144.5, -38.8, 'sea')},
    'S39E145': {'Hastings': (145.1905, -38.30772, 'land'), 'Cowes': (145.23898, -38.45024, 'land'),
                'Wonthaggi': (145.59134, -38.60437, 'land'), 'Inverloch': (145.72795, -38.63316, 'land'),
                'Koo Wee Rup': (145.49285, -38.19906, 'land'), 'Leongatha': (145.94586, -38.47616, 'land'),
                'Red Hill': (145.02093, -38.36838, 'land'), 'Mount Martha': (145.00284, -38.29648, 'land'),
                'The Pinnacles (French Island)': (145.30703, -38.35933, 'land'), 'Mount Wellington (French Island)': (145.36102, -38.33717, 'land'),
                'Mount Liptrap': (145.96657, -38.85002, 'land'),
                'Port Phillip off Mornington': (145.01, -38.20, 'sea'), 'Western Port between French and Phillip Islands': (145.30, -38.43, 'sea'),
                'Bass Strait south of Phillip Island': (145.25, -38.60, 'sea'), 'off Wonthaggi': (145.60, -38.70, 'sea'),
                'open ocean': (145.5, -38.95, 'sea')},
    'S39E146': {'Morwell': (146.39776, -38.23632, 'land'), 'Foster': (146.20186, -38.65097, 'land'),
                'Welshpool': (146.43725, -38.66593, 'land'), 'Fish Creek': (146.0843, -38.6944, 'land'),
                'Woodside': (146.87522, -38.52441, 'land'), 'Mount Latrobe (Wilsons Prom)': (146.37849, -38.99962, 'land'),
                'Mount Hunter': (146.44998, -38.82238, 'land'),
                'Waratah Bay': (146.05, -38.90, 'sea'), 'Corner Inlet': (146.33108, -38.7857, 'sea'),
                'off Port Albert': (146.80, -38.80, 'sea'), 'off McLoughlins Beach': (146.95, -38.70, 'sea'),
                'east of Wilsons Prom': (146.60, -38.95, 'sea')},
    'S39E147': {'Sale': (147.06567, -38.10945, 'land'), 'Longford': (147.08607, -38.17127, 'land'),
                'Seaspray': (147.19072, -38.37397, 'land'), 'Golden Beach': (147.39822, -38.21069, 'land'),
                'Loch Sport': (147.58666, -38.04468, 'land'), 'Hollands Landing': (147.46046, -38.05405, 'land'),
                'Lake Wellington (a lake behind the coast, not sea)': (147.35, -38.10, 'land'),
                'off Seaspray': (147.20, -38.45, 'sea'), 'off Golden Beach': (147.40, -38.30, 'sea'),
                'off Loch Sport': (147.62, -38.15, 'sea'), 'open ocean': (147.5, -38.8, 'sea')},
    'S40E146': {'Tidal River': (146.32184, -39.03027, 'land'), 'Mount Oberon': (146.34486, -39.04031, 'land'),
                'Mount Wilson': (146.40423, -39.05506, 'land'), 'Mount Boulder': (146.40326, -39.08986, 'land'),
                'South Peak': (146.41526, -39.11978, 'land'), 'Halfway Hut Campsite': (146.38406, -39.08529, 'land'),
                'off Norman Point': (146.29, -39.05, 'sea'), 'off Oberon Bay': (146.30, -39.08, 'sea'),
                'off South Point': (146.37, -39.20, 'sea'), 'east of the Prom': (146.55, -39.05, 'sea'),
                'open ocean': (146.5, -39.5, 'sea')},
    'S39E142': {'Deen Maar (east of 142E)': (142.00169, -38.41874, 'land'),'Warrnambool Liebig St': (142.4817, -38.3818, 'land'), 'Flagstaff Hill': (142.4870, -38.3860, 'land'),
                'Lady Bay': (142.4900, -38.4000, 'sea'), 'Port Campbell town': (142.9946, -38.6197, 'land'),
                'off London Bridge': (142.9300, -38.6300, 'sea'), 'Griffiths Is lighthouse': (142.25388, -38.39090, 'land'),
                'Port Fairy bay': (142.2700, -38.4000, 'sea'), 'Tower Hill': (142.3600, -38.3200, 'land'),
                'open ocean': (142.5, -38.9, 'sea')},
    'S38E140': {'Millicent': (140.35265, -37.59494, 'land'), 'Penola': (140.84042, -37.37617, 'land'),
                'Tantanoola': (140.45558, -37.69659, 'land'), 'Kongorong': (140.5566, -37.89984, 'land'),
                'Rendelsham': (140.22501, -37.5506, 'land'), 'Mount Schank': (140.73503, -37.94019, 'land'),
                'Mount Burr': (140.48221, -37.60203, 'land'), 'Centenary Tower, Mount Gambier': (140.75628, -37.8403, 'land'),
                'Princess Margaret Rose Caves (Vic)': (140.99185, -37.98688, 'land'),
                'Rivoli Bay': (140.06, -37.53, 'sea'), 'off the Canunda coast': (140.15, -37.75, 'sea'),
                'south of Carpenter Rocks': (140.40, -37.97, 'sea'), 'open ocean': (140.05, -37.95, 'sea')},
    'S38E144': {'Melbourne CBD': (144.9631, -37.8136, 'land'), 'St Kilda pier head': (144.9600, -37.8670, 'sea'),
                'Port Phillip north': (144.9000, -37.9000, 'sea'), 'Williamstown': (144.8980, -37.8610, 'land'),
                'Werribee South': (144.6900, -37.9500, 'land'), 'Port Phillip west': (144.7500, -37.9800, 'sea'),
                'Macedon': (144.5600, -37.4200, 'land')},
    'S38E145': {'Mentone': (145.0700, -37.9800, 'land'), 'bay off Beaumaris': (145.0100, -37.9900, 'sea'), 'bay off Sandringham': (145.0050, -37.9600, 'sea'),
                'Dandenongs': (145.3500, -37.8600, 'land')},
    'S34E151': {'Sydney CBD': (151.20828, -33.86984, 'land'), 'Bondi Beach': (151.27241, -33.89070, 'land'),
                'Manly': (151.28798, -33.79719, 'land'), 'Mona Vale': (151.30296, -33.67699, 'land'),
                'Palm Beach': (151.32315, -33.60055, 'land'), 'La Perouse': (151.23208, -33.98863, 'land'),
                'Hornsby': (151.10058, -33.70403, 'land'), 'Gosford': (151.34173, -33.42502, 'land'),
                'Terrigal': (151.44277, -33.44833, 'land'), 'The Entrance': (151.49602, -33.34406, 'land'),
                'Norah Head': (151.56778, -33.28167, 'land'), 'Swansea': (151.63461, -33.08665, 'land'),
                'Scotland Island (Pittwater)': (151.29117, -33.63975, 'land'), 'Dangar Island (Hawkesbury)': (151.23949, -33.53871, 'land'),
                'Tuggerah Lake (a lake behind the coast, not sea)': (151.4950, -33.3100, 'land'),
                'Sydney Harbour (behind the coastline at the Heads: state water, not sea)': (151.2520, -33.8570, 'land'),
                'between the Heads': (151.2920, -33.8280, 'sea'), 'Botany Bay': (151.2000, -33.9900, 'sea'),
                'Pittwater': (151.3050, -33.6200, 'sea'), 'Broken Bay': (151.3350, -33.5700, 'sea'),
                'off Bondi': (151.3000, -33.9000, 'sea'), 'off Manly': (151.3100, -33.7900, 'sea'),
                'off Terrigal': (151.5000, -33.4600, 'sea'), 'off The Entrance': (151.5300, -33.3500, 'sea'),
                'off Swansea Heads': (151.6800, -33.1000, 'sea'), 'open ocean': (151.9, -33.5, 'sea')},
}

if len(sys.argv) < 2:
    sys.exit(__doc__)
cells = sys.argv[2:] or list(KNOWN)
coast = []
t0 = time.time()
fp = osmium.FileProcessor(sys.argv[1]).with_locations().with_filter(osmium.filter.TagFilter(('natural', 'coastline')))
for o in fp:
    if o.is_way():
        try:
            coast.append([(n.location.lon, n.location.lat) for n in o.nodes])
        except osmium.InvalidLocationError:
            pass
print(f'{len(coast)} coastline ways in the extract ({time.time() - t0:.0f} s)')
bad = 0
for cell in cells:
    m = re.fullmatch(r'S(\d\d)E(\d\d\d)', cell)
    if not m:
        sys.exit(f'not a cell name: {cell} (expected e.g. S39E142)')
    S, W = -int(m[1]), int(m[2])
    E, N = W + 1, S + 1
    t0 = time.time()
    lat0 = (S + N) / 2
    sea = sea_polygon(coast, W, S, E, N, lat0)
    recs = sea_areas(coast, W, S, E, N, lat0)
    npts = sum(len(r) for rec in recs for r in rec['r'])
    print(f'{cell}: sea {sea.area if sea else 0:.3f} deg^2 of 1; {len(recs)} pieces, {npts} points ({time.time() - t0:.1f} s)')
    for name, (x, y, want) in KNOWN.get(cell, {}).items():
        got = 'sea' if sea is not None and sea.contains(Point(x, y)) else 'land'
        bad += got != want
        print(f"   {'ok ' if got == want else 'BAD'} {name}: {got}")
sys.exit(1 if bad else 0)
