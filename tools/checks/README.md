# Region checks

The scripts used to check each region file before its size is reported. They show that it loads in the real
app, draws terrain, contours, roads, water and names, plans walking routes, joins its neighbours at the edges,
and makes no network calls. They are developer tools: none of this is part of the app or the CI done-check.

## Setup

```sh
npm ci
mkdir -p work/regions                      # work/ is ignored by git
# one file per region; the list is regions-index.json on the same release
curl -L -o work/regions/vic_S39E142.topo \
  https://github.com/SamPlatypus/Topo-Globe/releases/download/regions-v1/vic_S39E142.topo
```

The in-app checks need the built app served locally (stop the server afterwards):

```sh
npx vite build
node tests/e2e/serve.mjs dist 4173 &
```

Playwright needs the Chromium that matches its own version: run `npx playwright install chromium`, or point
`PLAYWRIGHT_REQUIRE_FROM` at another Playwright install whose browser is already there, e.g.
`PLAYWRIGHT_REQUIRE_FROM=/opt/node22/lib/node_modules/` where a global Playwright and its browser are
pre-installed.

The OSM checks need the pipeline's Python packages and an OSM extract:

```sh
python3 -m venv .venv && .venv/bin/pip install -r pipeline/requirements.txt
curl -L -o work/victoria-latest.osm.pbf \
  https://download.openstreetmap.fr/extracts/oceania/australia/victoria-latest.osm.pbf
```

Every script opens region files with the CRC check on, so a damaged file fails straight away.

## The checks

| Script | What it shows |
|---|---|
| **In the app** (Chromium, phone-sized; requests leaving the machine are blocked and counted) | |
| `node region-check.mjs <out-prefix> <spec>` | Each view: a screenshot and what is drawn (contours, roads, waterways, named places, 3D terrain). Each route: tapped on the map as a person would, with length, time, ascent/descent and main legs. Ends with the external request count, which must be 0. `DSF=2` for sharp screenshots. |
| `node poi-check.mjs <out-prefix\|-> <spec>` | Toilets and drinking fountains in the data against the number drawn, and street names drawn, per view. |
| **Region files** (`npx tsx`, no browser) | |
| `edge-joins.mts <A.topo> <B.topo>` | Roads, tracks and paths crossing the shared edge, and any that share no vertex with the neighbour (the router joins files by shared vertices). |
| `routes.mts <spec>` | Plans the spec's routes with the app's own router over all its files: length (WGS84), Tobler time, how far each end was moved onto the connected network, named legs. Fast; use it to choose routes. |
| `sea-points.mts <file> lon,lat,land\|sea[,label] ...` | Land or sea at each point in the file as built, and how much of the cell is sea. Checks what ships, whatever OSM extract is at hand. Exits 1 on a BAD. |
| `salt-lakes.mts <file> ...` | The salt lakes and salt pans each file's header lists, the named ones with the zoom they are labelled from and where; checks that the tile at each label carries it, marked salt, and draws the lake marked salt. The same for the lakes and river areas listed as mainly dry. Exits 1 on a BAD. |
| `find-names.mts <file> <regex>` | Where named places, roads, tracks and waterways are (`DUMP=1` for every piece). |
| `roads-near.mts <file> <lon> <lat> <metres>` | Every road/track/path chain near a point, with its vertices. |
| `elevation.mts <file> lon,lat[,label] ...` | Height as the app computes it (bilinear, 30 m grid) and the highest value within ±1″. |
| `dem-grid.mts <file> <lon> <lat> <half-width ″>` | The grid-post heights around a point. |
| `highest.mts <file> <W> <S> <E> <N>` | The six highest separate high points in a box. |
| `peak-max.mts <file> <radius ″> lon,lat,label ...` | DEM height at a mapped summit, and the highest post near it. |
| **OSM extract** (`.venv/bin/python3 -I`, using the pipeline's own functions) | |
| `osm_edge_joins.py <pbf> CELL CELL ... [--old]` | Edge joins built straight from OSM for neighbouring cells (`--old`: the rule before the fix too). |
| `osm_links.py <pbf> CELL ...` | Separate walkable networks before and after link bridging. |
| `osm_sea.py <pbf> [CELL ...]` | Sea built from the coastline, tested against known land and sea places (add places to `KNOWN`). |
| `osm_near.py <pbf> <lon> <lat> <metres>` | Every OSM way near a point, with all its tags: is a gap in the data or in the pipeline? |

Cells are named by their south-west corner: `S38E142` is 38°S–37°S, 142°E–143°E.

## Checking a new region

1. `edge-joins.mts` against each neighbour that is already built.
2. `find-names.mts` for towns, summits and tracks to look at; try routes with `routes.mts`, including one
   that crosses into a neighbour.
3. `region-check.mjs` with those views and routes (the neighbours loaded too): the external request count
   must be 0.
4. Coastal regions: `osm_sea.py` with known land and sea places, and `sea-points.mts` with the same places on the built file.
   Regions with salt lakes: `salt-lakes.mts`, and a `region-check.mjs` view of one (its report lists the lake
   names drawn and the salt areas on screen).
5. Report the file's real size from the release.

A spec, inline or as a `.json` file:

```json
{
  "files": ["work/regions/vic_S39E142.topo"],
  "views": [
    { "name": "portfairy", "lon": 142.2380, "lat": -38.3850, "z": 14 },
    { "name": "towerhill3d", "lon": 142.3597, "lat": -38.3213, "z": 13.5, "pitch": 60, "bearing": 30 }
  ],
  "routes": [{ "name": "griffiths", "from": [142.25388, -38.39090], "to": [142.2416, -38.3848] }]
}
```

```sh
PLAYWRIGHT_REQUIRE_FROM=/opt/node22/lib/node_modules/ node tools/checks/region-check.mjs work/checks/wb spec.json
npx tsx tools/checks/routes.mts spec.json
npx tsx tools/checks/edge-joins.mts work/regions/vic_S38E142.topo work/regions/vic_S39E142.topo
```
