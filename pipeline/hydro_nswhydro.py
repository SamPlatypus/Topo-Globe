"""New South Wales's hydro adapter: NSW Hydrography (Spatial Services), mapped into the classes of the hydro
brick (hydro.py).

fetch() downloads the raw layers of a cell from the ArcGIS REST services of the NSW spatial portal; load() maps
them. The survey answers (core 13.4, measured on 29 December 2026) are in docs/states/NSW.md sections 3 and 4:

1. Licence: CC BY 4.0, (c) State of New South Wales (Spatial Services, a business unit of the Department of
   Customer Service NSW).
2. Access: FeatureServer queries, 2000 features per page, longitude first, GDA2020. An error comes back as
   HTTP 200 with the error in the body.
3. Scale: 1:25 000 mapping and newer, with some 1:50 000, so lines are simplified within 4 m and areas within 3 m.
4. Classes: the tables below. Wetlands, dry swamps and flood flats come from a second service. The source does not
   mark salt lakes; it does say which lakes are perennial and which are mainly dry.
5. Coverage: it stops at the Victorian and the Queensland border, and covers the ACT, Jervis Bay Territory and
   Lord Howe Island.
6. Recovery after an outage: feature counts per cell (NSW.md section 8).
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from shapely.affinity import scale
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

from hydro import (Area, HydroInput, split_at_lakes, title_case, MAINLY_DRY, PERENNIAL, W_RIVER, W_STREAM, W_CHANNEL,
                   W_CONNECTOR, A_LAKE, A_RIVER, A_WETLAND, P_WATERFALL, P_RAPID, P_SPRING)
from vecgeom import m_per_deg

SOURCE = 'nswhydro'     # meta.sources key and credit id (src/shared/credits.ts)
STATE = 'NSW'
LINE_TOL_M = 4.0        # as Vicmap: inside the stated accuracy (10 m for half of the lines, 15-20 m for most others)
AREA_TOL_M = 3.0
MARGIN_DEG = 0.005      # fetched around the cell, so features crossing the edge are clipped exactly at it

WATER = 'https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Water_Theme_multiCRS/FeatureServer'
LANDFORM = 'https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Physiography_Category_multiCRS/FeatureServer'
LAYERS = {
    # raw file: (layer, features taken, attributes kept)
    'hydroline': (f'{WATER}/5', '1=1', 'classsubtype,hydrotype,relevance,hydroname,hydronametype'),
    'hydroarea': (f'{WATER}/6', '1=1', 'classsubtype,hydrotype,perenniality,hydroname,hydronametype'),
    'ancillaryhydropoint': (f'{WATER}/1', 'ancillaryhydrotype IN (3,4,6)', 'ancillaryhydrotype,generalname'),
    'dlsarea': (f'{LANDFORM}/5', 'classsubtype IN (2,8,9)', 'classsubtype,generalname'),
}
CRS = 7844              # GDA2020, asked for in the box and in the answer: with two different ones the service moves
#                         the box by 1.5 m, and the count and the pages differ by a few features
PAGE = 2000             # the service's limit
AT_ONCE = 4             # pages asked for at the same time

# (classsubtype, hydrotype) of a HydroLine. The rest is left off the map: tunnels and siphons (1, 6), and shorelines
# (3, any).
NATURAL = {(1, 0), (1, 1)}             # centrelines: undefined, natural watercourse
CHANNELS = {(1, 3), (1, 4), (1, 5)}    # canal or drain, race, spillway
LINK = (2, 0)                          # connector: a network link where no channel is mapped, through a water body or
#                                        over a flood plain. Kept for rivers only (154 km of the Paroo), as Vicmap's
# classsubtype of a HydroArea: waterbody (natural or man-made), watercourse (river or canal)
AREA_CLS = {1: A_LAKE, 2: A_RIVER}
HOLDS_WATER = {1: PERENNIAL, 3: MAINLY_DRY}    # perenniality; 2 is non-perennial
SWAMP_WET, SWAMP_DRY, FLOOD_FLAT = 8, 9, 2     # classsubtype of a DLSArea; flood flats are not drawn
POINT_CLS = {6: P_WATERFALL, 3: P_RAPID, 4: P_SPRING}    # ancillaryhydrotype
CUT_MIN_M = 5.0         # a scrap of centreline this short, left where a line is cut at a river area, is dropped


def hierarchy(relevance):
    """Hierarchy 0-2 from NSW's relevance, 1 (most important) to 10. Its own hierarchy field is empty. On the same
    ground Vicmap ranks 86 % of the length high at relevance 1-6, 52 % at 7 and 3 % at 8-9 (Corowa)."""
    if not relevance:
        return 0
    return 2 if relevance <= 6 else 1 if relevance == 7 else 0


def full_name(name, name_type):
    """'MURRAY' + 'RIVER' -> 'Murray River'. Some names hold their type: 'LAKE GEORGE', 'EDWARD RIVER / KOLETY'."""
    return title_case(' '.join(w for w in (name, name_type) if w))


def is_river(name, name_type):
    """Is this watercourse called a river? By its type, or by its name where the type is missing."""
    return name_type == 'RIVER' or (not name_type and 'RIVER' in (name or '').split())


def line_class(classsubtype, hydrotype, river=False):
    """Water-line class of a HydroLine outside the river areas, or None for a kind left off the map."""
    kind = (classsubtype, hydrotype)
    if kind in NATURAL:
        return W_RIVER if river else W_STREAM
    if kind == LINK:
        return W_CONNECTOR if river else None
    return W_CHANNEL if kind in CHANNELS else None


def inside_area(cls, hier):
    """(class, hierarchy) of the part of a centreline inside a river area; None leaves it off, and the area alone
    shows it. NSW types it as any other watercourse. The app draws a connector up to zoom 13 only, where the area
    takes over: from zoom 7 at hierarchy 2, else from 9. That fits a river (from 7, or 9 at hierarchy 0) and a major
    creek (from 9). A smaller creek (from 10 or 12) would show in the areas before the rest of it, and as short thick
    ribs where it enters a wide river."""
    if cls == W_RIVER:
        return W_CONNECTOR, 2 if hier else 0
    return (W_CONNECTOR, 1) if hier == 2 else None


def source_note(date):
    """The meta.sources text of a file built with this source."""
    return f'NSW Hydrography (Spatial Services) via the NSW Water Theme and Physiography services, fetched {date}'


# ---------------------------------------------------------------- download
def ask(url, params, tries=6):
    """One query. The service reports an error inside an HTTP 200 answer, so that is looked for before it counts."""
    for i in range(tries):
        try:
            with urllib.request.urlopen(url + '?' + urllib.parse.urlencode(params), timeout=180) as r:
                d = json.loads(r.read())
            if 'error' in d:
                raise RuntimeError(f'the service answered {json.dumps(d["error"])[:300]}')
            return d
        except (OSError, ValueError, RuntimeError) as e:  # network hiccups and slow spells: back off and retry
            if i == tries - 1:
                raise
            wait = 2 ** (i + 1)
            print(f'  retry in {wait}s after {e}', file=sys.stderr, flush=True)
            time.sleep(wait)


def fetch_layer(layer, box, tries=3, layers=LAYERS):
    """Every feature of one layer that touches box = (W, S, E, N), in OBJECTID order: as many as the service counts."""
    url, where, fields = layers[layer]
    query = {'where': where, 'geometry': ','.join(f'{v:.6f}' for v in box), 'geometryType': 'esriGeometryEnvelope',
             'spatialRel': 'esriSpatialRelIntersects', 'inSR': CRS, 'outSR': CRS}

    def page(start):
        return ask(f'{url}/query', {**query, 'f': 'geojson', 'outFields': f'OBJECTID,{fields}', 'geometryPrecision': 7,
                                    'orderByFields': 'OBJECTID', 'resultOffset': start, 'resultRecordCount': PAGE})['features']

    for i in range(tries):
        want = ask(f'{url}/query', {**query, 'f': 'json', 'returnCountOnly': 'true'})['count']
        with ThreadPoolExecutor(AT_ONCE) as ex:
            feats = {f['properties']['OBJECTID']: f for p in ex.map(page, range(0, want, PAGE)) for f in p}
        if len(feats) == want:
            return [feats[k] for k in sorted(feats)]
        print(f'  {layer}: {len(feats)} of {want} features (try {i + 1})', file=sys.stderr, flush=True)
    raise SystemExit(f'{layer}: only {len(feats)} of {want} features downloaded')


def fetch(bbox, prefix, layers=LAYERS):
    """Download the raw layers of the cell bbox = (W, S, E, N) to <prefix><layer>.geojson: the four of this adapter,
    or those of heights_nswelevation.py."""
    W, S, E, N = bbox
    m = MARGIN_DEG
    for layer in layers:
        feats = fetch_layer(layer, (W - m, S - m, E + m, N + m), layers=layers)
        with open(f'{prefix}{layer}.geojson', 'w') as fh:
            json.dump({'type': 'FeatureCollection', 'features': feats}, fh)
        print(f'{layer}: {len(feats)} features', file=sys.stderr, flush=True)


# ---------------------------------------------------------------- mapping
def read(prefix, layer):
    """(attributes, geometry) of every feature of a raw file that has a geometry."""
    with open(f'{prefix}{layer}.geojson') as fh:
        for f in json.load(fh)['features']:
            if f.get('geometry'):
                yield f['properties'], shape(f['geometry'])


def cut_at_areas(line, areas):
    """A centreline cut at the edges of river areas: [(piece, inside one?), ...], without the scraps of the cut."""
    pieces = split_at_lakes(line, areas)
    if len(pieces) < 2:
        return pieces
    kx, ky = m_per_deg(line.coords[0][1])
    return [(p, inside) for p, inside in pieces if scale(p, kx, ky).length >= CUT_MIN_M]


def dry_swamp(name, g, river_areas):
    """A dry swamp as a mainly dry river area: the one kind of area the app draws in sand and under the creeks, and
    1,400 km of creeks run through these swamps. The app names no river areas, so a swamp with a name (two in the
    state) is a mainly dry lake instead. The river areas it overlaps are cut out: the app draws areas in the order of
    the file's chunks, so the swamp could cover a river area whose middle lies in another chunk."""
    if river_areas:
        g = (g if g.is_valid else g.buffer(0)).difference(unary_union(river_areas))
    return Area(A_LAKE if name else A_RIVER, False, name, g, MAINLY_DRY)


def load(prefix):
    """The cell's NSW water from <prefix><layer>.geojson, mapped into the hydro brick's classes."""
    src = HydroInput(SOURCE, STATE, LINE_TOL_M, AREA_TOL_M, join_sea=True)
    dry, wet, water, river_areas = [], [], [], []
    for p, g in read(prefix, 'dlsarea'):
        name = title_case(p.get('generalname') or '')
        if p['classsubtype'] == FLOOD_FLAT:
            src.flats.append(g)
        elif p['classsubtype'] == SWAMP_WET:
            wet.append(Area(A_WETLAND, False, name, g))
        elif p['classsubtype'] == SWAMP_DRY:
            dry.append((name, g))
    for p, g in read(prefix, 'hydroarea'):
        cls = AREA_CLS.get(p['classsubtype'])
        if cls is None:
            continue
        water.append(Area(cls, False, full_name(p['hydroname'], p['hydronametype']), g,
                          HOLDS_WATER.get(p['perenniality'], '')))
        if cls == A_RIVER:
            river_areas.append(g if g.is_valid else g.buffer(0))
    tree = STRtree(river_areas) if river_areas else None

    def near(g):
        return [river_areas[i] for i in tree.query(g, predicate='intersects')] if tree is not None else []

    # swamps first: where a wet one overlaps a river area, the river is drawn over it
    src.areas = [dry_swamp(name, g, near(g)) for name, g in dry] + wet + water
    for p, g in read(prefix, 'hydroline'):
        kind = p['classsubtype'], p['hydrotype']
        cls = line_class(*kind, is_river(p['hydroname'], p['hydronametype']))
        if cls is None:
            continue
        name, hier = full_name(p['hydroname'], p['hydronametype']), hierarchy(p['relevance'])
        if kind == LINK:
            cls, hier = inside_area(W_RIVER, hier)    # shown from the same zoom as its river
        in_area = inside_area(cls, hier)
        for line in getattr(g, 'geoms', [g]):
            pieces = cut_at_areas(line, near(line)) if kind in NATURAL else [(line, False)]
            for piece, inside in pieces:
                as_drawn = in_area if inside else (cls, hier)
                if as_drawn:
                    src.lines.append((as_drawn[0], name, as_drawn[1], piece))
    for p, g in read(prefix, 'ancillaryhydropoint'):
        cid = POINT_CLS.get(p['ancillaryhydrotype'])
        if cid is not None:
            src.points.append((cid, title_case(p.get('generalname') or ''), g.x, g.y))
    return src
