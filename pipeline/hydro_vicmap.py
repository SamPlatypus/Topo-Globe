"""Victoria's hydro adapter: Vicmap Hydro, mapped into the classes of the hydro brick (hydro.py).

fetch() downloads the raw layers of a cell from the DataVic open-data WFS (fetch_vicmap.py);
load() maps them. The survey answers (core 13.4) are in docs/states/VIC.md section 3:

1. Licence: CC BY 4.0, (c) State of Victoria (Department of Transport and Planning).
2. Access: WFS 2.0, 5000 features per page, lat,lon axis order with the EPSG::4326 urn.
3. Scale: 1:25 000, so lines are simplified within 4 m and areas within 3 m.
4. Classes: the tables below. Flood flats (flat_sti) are not drawn.
5. Coverage: Vicmap maps water well into New South Wales and South Australia (VIC.md section 4).
6. Recovery after an outage: feature counts per cell (VIC.md section 6).
"""
import json
import os
import subprocess
import sys

from shapely.geometry import shape

from hydro import (HydroInput, title_case, W_RIVER, W_STREAM, W_CHANNEL, W_CONNECTOR, A_LAKE, A_RIVER, A_WETLAND,
                   P_WATERFALL, P_RAPID, P_SPRING)

SOURCE = 'vicmap'       # meta.sources key and credit id (src/shared/credits.ts)
STATE = 'VIC'
LINE_TOL_M = 4.0        # 1:25,000 product, ~12 m accuracy
AREA_TOL_M = 3.0
MARGIN_DEG = 0.005      # fetched around the cell, so features crossing the edge are clipped exactly at it

# Watercourse types -> water-line class. connector_river is the river centre-line through mapped river
# areas (drawn at low zooms only); the other connectors run through lakes and swamps (network links).
LINE_CLS = {
    'watercourse_river': W_RIVER,
    'watercourse_stream': W_STREAM, 'connector_structure': W_STREAM,
    'watercourse_channel': W_CHANNEL, 'watercourse_drain': W_CHANNEL, 'watercourse_channel_drain': W_CHANNEL,
    'connector_river': W_CONNECTOR,
}
HIER = {'H': 2, 'M': 1, 'L': 0, None: 0}

# Water-area types -> water-area class; pondages are drawn like lakes. Salt lakes and salt pans are lakes
# that are also marked salt.
AREA_CLS = {'wb_lake': A_LAKE, 'wb_lake_salt': A_LAKE, 'reservoir': A_LAKE, 'pondage': A_LAKE,
            'pondage_sewerage': A_LAKE, 'pondage_saltpan': A_LAKE,
            'watercourse_area_river': A_RIVER, 'watercourse_area_channel_drain': A_RIVER, 'watercourse_area_drain': A_RIVER,
            'watercourse_area_channel': A_RIVER, 'wetland_swamp': A_WETLAND}
SALT_AREAS = {'wb_lake_salt', 'pondage_saltpan'}
FLAT = 'flat_sti'       # flats subject to inundation: not drawn, but an OSM lake on them is not added

POINT_CLS = {'waterfall': P_WATERFALL, 'rapid': P_RAPID, 'spring': P_SPRING}


def line_class(feature_type_code):
    """Water-line class of a Vicmap watercourse type, or None for a type left off the map."""
    return LINE_CLS.get(feature_type_code)


def area_class(feature_type_code):
    """(water-area class, salt?) for a Vicmap water-area type, or None for a type left off the map."""
    cls = AREA_CLS.get(feature_type_code)
    return None if cls is None else (cls, feature_type_code in SALT_AREAS)


def point_class(feature_type_code):
    """Point class of a Vicmap water-point type, or None for a type left off the map."""
    return POINT_CLS.get(feature_type_code)


def source_note(date):
    """The meta.sources text of a file built with this source."""
    return f'Vicmap Hydro via DataVic open data WFS, fetched {date}'


def fetch(bbox, prefix):
    """Download the three Vicmap Hydro layers of the cell bbox = (W, S, E, N) to <prefix><layer>.geojson."""
    W, S, E, N = bbox
    m = MARGIN_DEG
    cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fetch_vicmap.py'),
           '--bbox', f'{W - m},{S - m},{E + m},{N + m}', '--out', prefix]
    print('+', ' '.join(cmd), file=sys.stderr, flush=True)
    subprocess.run(cmd, check=True)


def load(prefix):
    """The cell's Vicmap water from <prefix><layer>.geojson, mapped into the hydro brick's classes."""
    src = HydroInput(SOURCE, STATE, LINE_TOL_M, AREA_TOL_M)
    with open(prefix + 'hy_water_area_polygon.geojson') as fh:
        for f in json.load(fh)['features']:
            p = f['properties']
            code = p.get('feature_type_code')
            if code == FLAT:
                src.flats.append(shape(f['geometry']))
                continue
            ac = area_class(code)
            if ac is None:
                continue
            src.areas.append((ac[0], ac[1], title_case(p.get('name') or ''), shape(f['geometry'])))
    with open(prefix + 'hy_watercourse.geojson') as fh:
        for f in json.load(fh)['features']:
            p = f['properties']
            cls = line_class(p.get('feature_type_code') or '')
            if cls is None:
                continue
            src.lines.append((cls, title_case(p.get('name') or ''), HIER.get(p.get('hierarchy'), 0), shape(f['geometry'])))
    with open(prefix + 'hy_water_point.geojson') as fh:
        for f in json.load(fh)['features']:
            p = f['properties']
            cid = point_class(p.get('feature_type_code'))
            if cid is None:
                continue
            x, y = f['geometry']['coordinates'][:2]
            src.points.append((cid, title_case(p.get('name') or ''), x, y))
    return src
