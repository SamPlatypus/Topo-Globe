#!/usr/bin/env python3
"""Build one region file end to end.

  python pipeline/build_region.py --id S38E145 --osm work/australia-latest.osm.pbf --out dist-regions

Steps: Copernicus GLO-30 DEM (stitched with neighbour edges) -> the hydrography of every state built in the
cell, through its adapter (hydro_<source>.py; Victoria: Vicmap Hydro from the DataVic WFS) -> OpenStreetMap
roads/tracks/paths/POIs (osmium extract of the region + margin) -> edge matching against the published
neighbours in --neighbours (edge_match.ts, core 11.3) -> encode_region.ts (same codecs as the app) -> the file
the catalogue names (src/shared/catalogue.json), e.g. vic_S38E145.topo

A cell with "heights" in the catalogue takes its terrain from that source of its state instead of Copernicus
(heights_<source>.py, core 6.2): Lord Howe Island alone.
"""
import argparse, datetime, importlib, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import catalogue  # noqa: E402
import hydro  # noqa: E402

ZONES_DIR = os.path.join(HERE, 'zones')
OSM_MARGIN_DEG = 0.05  # keeps ways that cross the boundary whole up to their first outside node


def run(cmd, **kw):
    print('+', ' '.join(cmd), file=sys.stderr, flush=True)
    return subprocess.run(cmd, check=True, **kw)


def zones_path(rid):
    return os.path.join(ZONES_DIR, f'{rid}.geojson')


def plan(rid, cat=None):
    """What the cell is built from: (cell, bounds, [(state, source id)], zones file or None)."""
    cat = cat or catalogue.load()
    cell = catalogue.cell(rid, cat)
    sources = catalogue.hydro_sources(cell, cat)
    if not sources:
        raise SystemExit(f'{rid}: no built state with a hydro adapter shares this cell')
    zones = None
    if len(sources) > 1:
        zones = zones_path(rid)
        if not os.path.exists(zones):
            raise SystemExit(f'{rid} is shared by {" and ".join(s for s, _ in sources)}, which are both built: '
                             f'its zones file {os.path.relpath(zones, ROOT)} is needed first (core 12.2)')
    return cell, catalogue.bounds(rid), sources, zones


def vectors_cmd(osm, hydro_prefixes, bbox, out, zones=None):
    """The prepare_vectors.py command. hydro_prefixes: [(source id, prefix of its raw files)]."""
    W, S, E, N = bbox
    cmd = [sys.executable, os.path.join(HERE, 'prepare_vectors.py'), '--osm', osm]
    for source_id, prefix in hydro_prefixes:
        cmd += ['--hydro', f'{source_id}={prefix}']
    if zones:
        cmd += ['--zones', zones]
    return cmd + ['--bbox', f'{W},{S},{E},{N}', '--out', out]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True)
    ap.add_argument('--osm', required=True, help='OSM .osm.pbf covering the region (Australia extract)')
    ap.add_argument('--osm-date', default='')
    ap.add_argument('--work', default='work')
    ap.add_argument('--out', default='dist-regions')
    ap.add_argument('--neighbours', help='folder of published neighbour files to fit the cell to (core 11.3)')
    a = ap.parse_args()
    rid = a.id
    cat = catalogue.load()
    cell, (W, S, E, N), sources, zones = plan(rid, cat)
    work = os.path.join(a.work, rid)
    os.makedirs(work, exist_ok=True)
    os.makedirs(a.out, exist_ok=True)
    py = sys.executable
    # 1. DEM: Copernicus, or in step 3 the state's own heights where the catalogue says so
    dem = os.path.join(work, f'{rid}.f32')
    own = cell.get('heights')
    if not own:
        run([py, os.path.join(HERE, 'prepare_dem.py'), '--id', rid, '--cache', os.path.join(a.work, 'cop'), '--out', dem])
    # 2. state hydrography, one adapter per built state in the cell
    prefixes = []
    for _, source_id in sources:
        prefix = os.path.join(work, f'{rid}_{source_id}_')
        hydro.adapter(source_id).fetch((W, S, E, N), prefix)
        prefixes.append((source_id, prefix))
    # 3. OSM extract
    osm_small = os.path.join(work, f'{rid}.osm.pbf')
    m = OSM_MARGIN_DEG
    if shutil.which('osmium'):
        run(['osmium', 'extract', '-b', f'{W - m},{S - m},{E + m},{N + m}', '--strategy', 'complete_ways', '-O', '-o', osm_small, a.osm])
    else:
        osm_small = a.osm
    vec = os.path.join(work, f'{rid}_vectors.json')
    run(vectors_cmd(osm_small, prefixes, (W, S, E, N), vec, zones))
    if own:  # after the vectors: the sea in them is the coast of these heights
        run([py, os.path.join(HERE, f'heights_{own}.py'), '--id', rid, '--vectors', vec,
             '--prefix', os.path.join(work, f'{rid}_{own}_'), '--out', dem])
    if a.neighbours:
        # fit to the published neighbours: within the coarsest tolerance of the cell's water sources
        tol = max(hydro.adapter(source_id).LINE_TOL_M for _, source_id in sources)
        matched = os.path.join(work, f'{rid}_matched.json')
        run(['npx', 'tsx', os.path.join(ROOT, 'pipeline/edge_match.ts'), '--vectors', vec, '--dem', dem,
             '--neighbours', a.neighbours, '--out', matched, '--report', os.path.join(work, f'{rid}_edges.json'),
             '--water-tol-m', str(tol)], cwd=ROOT)
        vec = matched
    # 4. encode
    today = datetime.date.today().isoformat()
    srcs = {'copernicus': 'Copernicus DEM GLO-30 (public COG tiles, AWS open data)'}
    if own:
        srcs = {own: importlib.import_module(f'heights_{own}').source_note(today)}
    for source_id, _ in prefixes:
        srcs[source_id] = hydro.adapter(source_id).source_note(today)
    srcs['osm'] = f'OpenStreetMap Australia extract{(" of " + a.osm_date) if a.osm_date else ""}'
    meta = {
        'id': rid, 'name': cell['name'], 'bounds': [W, S, E, N], 'rows': 3601, 'cols': 3601,
        'north': N, 'west': W, 'dLat': 1 / 3600, 'dLon': 1 / 3600,
        'sources': srcs,
    }
    meta_path = os.path.join(work, f'{rid}_meta.json')
    with open(meta_path, 'w') as fh:
        json.dump(meta, fh)
    out = os.path.join(a.out, cell['file'])
    run(['npx', 'tsx', os.path.join(ROOT, 'pipeline/encode_region.ts'), '--dem', dem, '--vectors', vec, '--meta', meta_path, '--out', out], cwd=ROOT)
    print(json.dumps({'id': rid, 'file': out, 'bytes': os.path.getsize(out)}))


if __name__ == '__main__':
    main()
