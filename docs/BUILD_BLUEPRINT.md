# Topo Globe Build Blueprint

The operating manual of the map build: what the region files are made of, the rules every stage keeps, how the
files are built, checked, published and loaded, and what has to be swapped to build another Australian state the
same way. It is extracted from the code as it stands (23 December 2026, commit `9993e26`); where this document and
the code disagree, the code wins and this document should be fixed.

Tags used throughout:

- **[built]** in place and working today.
- **[VIC]** Victoria-specific today: one of the seams a new state plugs into (section 12 lists them all with file and line).
- **[proposed]** not built yet: a recommendation for the multi-state build, to be decided before it is relied on.

Contents

1. [The bricks](#1-the-bricks)
2. [Principles](#2-principles)
3. [Architecture at a glance](#3-architecture-at-a-glance)
4. [The grid and the region catalogue](#4-the-grid-and-the-region-catalogue)
5. [Assets: sources, licences, downloads, caches](#5-assets-sources-licences-downloads-caches)
6. [The pipeline, stage by stage](#6-the-pipeline-stage-by-stage)
7. [The region file (.topo) contract](#7-the-region-file-topo-contract)
8. [The app contract: what the phone does with a file](#8-the-app-contract-what-the-phone-does-with-a-file)
9. [Region workflows: local, CI, publishing](#9-region-workflows-local-ci-publishing)
10. [Quality gates: what "done" means](#10-quality-gates-what-done-means)
11. [Runbooks](#11-runbooks)
12. [Building another state: the adapter kit](#12-building-another-state-the-adapter-kit)
13. [Known limits and accepted decisions](#13-known-limits-and-accepted-decisions)
- [Appendix A: constants](#appendix-a-constants)
- [Appendix B: commands](#appendix-b-commands)
- [Appendix C: file inventory](#appendix-c-file-inventory)
- [Appendix D: glossary](#appendix-d-glossary)
- [References](#references)

---

## 1. The bricks

The build is a chain of bricks with fixed interfaces between them. Most bricks know nothing about Victoria; a new
state replaces only the state bricks and keeps every core brick and every interface.

```
             STATE BRICKS (swap per state)                 CORE BRICKS (same for every state)
             ─────────────────────────────                 ──────────────────────────────────
 Catalogue   cells, names, outline        ──┐
                                            ├─► Driver (build_region.py) ─► DEM (prepare_dem.py, Copernicus GLO-30)
 Hydro       fetch + class mapping        ──┤                             ─► OSM (prepare_vectors.py: roads, paths, POIs,
             (fetch_vicmap.py +             │                                 coastline → sea, OSM lakes/salt)
              load_vicmap)                  │                             ─► Vectors JSON  ◄── the key interface (6.5)
 Credits     licence + attribution text   ──┤                             ─► Encoder (encode_region.ts, app codecs)
 App strings welcome line, default view,  ──┘                             ─► .topo file (format 1) ─► index ─► release
             globe detail window                                          ─► App (reader, tiles, style) ─► download page
```

| Brick | Interface in | Interface out | State-specific? |
|---|---|---|---|
| Catalogue | – | cell list `{id, name, west, south, <state>Km2}`, outline | yes |
| DEM | cell id | `<ID>.f32`, 3601 × 3601 float32 heights | no |
| OSM | national `.osm.pbf` | roads, POIs, coastline, OSM water (in memory) | no |
| Hydro | cell bbox | water lines, water areas, water points (in memory) | **yes** |
| Vectors | OSM + Hydro | `<ID>_vectors.json` (section 6.5) | no (the merge rules are generic; the Vicmap names in them are the seam) |
| Encoder | `.f32` + vectors JSON + meta JSON | `vic_<ID>.topo` | no |
| Index / release | `.topo` files | `regions-index.json`, release assets | naming only |
| App | `.topo` file picked on the phone | map, routes, profiles | catalogue and strings only |

---

## 2. Principles

These are the rules the code keeps everywhere. A change that breaks one of them needs a decision, not just a
commit.

1. **The app makes no network calls.** **[built]** The APK does not request the INTERNET permission (checked in CI
   with `aapt2 dump permissions`), the web bundle may not contain a remote `fetch(` (CI grep), `index.html` carries
   `default-src 'self'`, and both done-checks count requests leaving the device: the count must be 0. Region files
   reach the phone only through the Android file picker.
2. **Only mapped, authoritative features.** **[built]** Nothing is derived from elevation: no synthetic streams, no
   generated peaks. Waterways are the state hydrography; roads, paths and walker POIs are OpenStreetMap; the sea is the
   OSM coastline; terrain is Copernicus GLO-30.
3. **One 1° cell = one file = one id.** **[built]** Cells align with the Copernicus tiles and are named by their
   south-west corner. The phone stores regions by id: a second file with the same id replaces the first
   (`src/main.ts` 308–314). So a cell is built once, from every source that covers it, whatever states it touches.
4. **Seamless edges by construction.** **[built]** Neighbouring files share their edge DEM posts, the exact vertices
   of every road crossing the edge, sea pieces that meet exactly on the edge line, and lake labels that are worked
   out across the edge. Contours, routes, coast and labels continue across files without stitching at run time.
5. **One codec, two sides.** **[built]** The encoder imports the app's own TypeScript codecs (`src/shared/*`), so
   encoder and decoder cannot drift. Every file is decoded again right after encoding (self-check) before it is
   written to the release.
6. **A damaged file fails loudly and early.** **[built]** Magic, trailer, CRC-32 and total length are checked when a
   file is picked, before anything is stored, with a message a walker understands ("the download was probably cut
   short").
7. **Old apps keep working.** **[built]** The format version is checked (`format: 1`); new facts travel as optional
   header fields that old apps ignore (`ChunkRef.salt`, `vec.sea`). A change to the coded symbols needs a new format
   version and a new app first.
8. **Licences travel with the data.** **[built]** The credit texts (`src/shared/credits.ts`) are embedded in every
   region file, shown in the app menu, the README and the release notes. Region files are a derived database of OSM
   and are released under the ODbL.
9. **Evidence before change.** Every rule change is measured on real data and reported with numbers (features,
   km, ha, bytes, before and after), with screenshots where a person has to judge. Fixes are made when asked for;
   otherwise they are proposed and wait. Pushes carry `[skip ci]` and builds are dispatched by hand (section 9.4).
10. **Inputs are live; the build records them.** OSM is a daily extract and Vicmap is a live service, so a rebuild
    is never byte-identical to the last one. Each file records its sources and dates (`meta.sources`); the toolchain
    is pinned (`pipeline/requirements.txt`, `package-lock.json`, Node 22, Python 3.12).

---

## 3. Architecture at a glance

```
 Copernicus S3 ──► prepare_dem.py ──► work/<ID>/<ID>.f32 ─────────────────────────┐
 OSM Australia ──► osmium extract ──► work/<ID>/<ID>.osm.pbf ──┐                  │
 Vicmap WFS ─────► fetch_vicmap.py ─► work/<ID>/<ID>_hy_*.geojson ─► prepare_vectors.py ─► <ID>_vectors.json ─┤
 regions-vic.ts ─► build_region.py ─► work/<ID>/<ID>_meta.json ─────────────────────────────────────────────┤
                                                                                                            ▼
                                       encode_region.ts (app codecs + self-check) ─► dist-regions/vic_<ID>.topo
                                                                                                            │
     region_index.mjs ─► regions-index.json ─► release regions-v1 (assets overwritten) ◄────────────────────┘
                                                      │
              App workflow pages job ─► download page (lists each file, size, build date) ─► phone: file picker
              ─► verified in a worker ─► stored by id ─► tile workers decode DEM blocks and vector chunks on demand
```

| Stage | Code | Typical time per cell | Notes |
|---|---|---|---|
| DEM | `pipeline/prepare_dem.py` | seconds (tiles cached) | 4 tiles: the cell and its S, E, SE neighbours |
| OSM cut | `osmium extract` | about a minute | from the 1.09 GB Australia extract |
| Hydro | `pipeline/fetch_vicmap.py` | seconds to minutes | live WFS; blocks the build when down |
| Vectors | `pipeline/prepare_vectors.py` | minutes in the cities | link searches and lake geometry dominate |
| Encode | `pipeline/encode_region.ts` | seconds to a minute | includes the decode self-check |
| All 40 cells in CI | `.github/workflows/regions.yml` | 55 min (run 47512525944, 5 Dec 2026) | one job, timeout 300 min |

---

## 4. The grid and the region catalogue

**Cells.** **[built]** A cell is 1° × 1°, named by its south-west corner like the Copernicus tiles: `S38E145` covers
38°S–37°S, 145°E–146°E. Its DEM is the full 1″ grid, 3601 × 3601 posts including the closing row and column shared
with the neighbours to the south and east. A cell is about 88 km × 111 km at Victoria's latitudes; the width grows
towards the equator (about 105 km at 19°S, 109 km at 11°S).

**The catalogue** **[VIC]** is `src/shared/regions-vic.ts`:

```ts
{ id: 'S39E144', name: "Geelong, Surf Coast & Bellarine", west: 144, south: -39, vicKm2: 2417 }
```

- Every cell holding at least 15 km² of the state's land (Natural Earth 1:10m state outline) is listed: 40 cells for
  Victoria, including five "border strips" (`S35E140` … `S39E140`) that hold only 21–333 km² of Victoria each.
- `name` is written by hand from local landmarks (towns, parks, ranges); the longest today is 37 characters.
- `vicKm2` is the state's land area in the cell.
- `SAMPLE_REGION = 'S38E145'` is the cell the done-checks load.
- `VIC_OUTLINE` is the simplified state outline used for the highlight on the globe.

Who reads the catalogue:

| Reader | What for |
|---|---|
| `pipeline/build_region.py` 23 | the region name written into each file |
| `.github/workflows/regions.yml` 59 | the list behind `regions: all` |
| `src/main.ts` 20, 219–232, 340, 379–381 | the cell grid on the globe, the "not loaded yet" sheet, flying to a cell |

---

## 5. Assets: sources, licences, downloads, caches

| Asset | Where from | How | Licence / credit | Failure mode and fallback |
|---|---|---|---|---|
| Copernicus DEM GLO-30 | `https://copernicus-dem-30m.s3.amazonaws.com` (public COGs) | `prepare_dem.py`: tile + S, E, SE neighbours; 5 tries, backoff 2–32 s; cached in `work/cop` | Copernicus WorldDEM-30 credit (verbatim in `credits.ts`); heights on the EGM2008 geoid | 403/404 means no tile (open ocean): a missing neighbour repeats the cell's own edge row or column; a cell without its own tile is refused ("all ocean") |
| OpenStreetMap | Geofabrik `australia-latest.osm.pbf` (about 1.09 GB); mirror `download.openstreetmap.fr/extracts/oceania/australia-latest.osm.pbf` | CI: 3 rounds Geofabrik then mirror, a stall (< 256 kB/s for 3 min) or 40 min ends an attempt; per cell `osmium extract -b W-0.05,S-0.05,E+0.05,N+0.05 --strategy complete_ways` | ODbL 1.0, "© OpenStreetMap contributors"; region files are a derived database under the ODbL | both mirrors down: the build stops with an error; local builds: Geofabrik connections have been reset through some proxies while the mirror worked |
| Vicmap Hydro **[VIC]** | DataVic WFS `https://opendata.maps.vic.gov.au/geoserver/wfs` | `fetch_vicmap.py`: layers `hy_watercourse`, `hy_water_area_polygon`, `hy_water_point`; bbox ±0.005°; pages of 5000 sorted by `ufi`; de-duplicated by `ufi`; fails if fewer than 99.9 % of `numberMatched` arrive; 6 tries, 2–32 s backoff | CC BY 4.0, © State of Victoria (Department of Transport and Planning), with a "Changes:" statement | no cache and no fallback: an outage stops the build (23 Dec 2026: HTTP 504 on every request from 05:15 UTC; DataVic's only notice was a planned outage on 1–2 Dec) |
| Natural Earth | bundled `src/assets/world.json`, built by `scripts/build_world.py` | 110m world; 10m land, state borders and big lakes inside the south-east Australia window `box(136, -44, 154, -31)` | public domain | – |
| WMM2025 | bundled `src/shared/geo/wmm2025.ts` | – | public domain (NOAA NCEI, BGS) | valid to the end of 2029 |

**Dates and provenance** **[built]**: `meta.sources` in every file records the Copernicus product, the Vicmap fetch
date and the OSM replication timestamp (`osmium fileinfo -g header.option.osmosis_replication_timestamp`), and
`meta.created` the build time. `regions-index.json` repeats them per file.

**Caches and scratch** **[built]**: everything under `work/` is scratch and ignored by git (so are `*.topo` and
`*.f32`). CI deletes `work/<ID>` after each cell to stay within the runner's disk; the Copernicus cache lives for
one run only.

**Retention** **[built]**: release assets are uploaded with `--clobber`: a rebuilt file replaces the old one and
nothing keeps the previous version. **[proposed]** Before republishing a cell, keep the current file (download it,
or upload it as `vic_<ID>.<date>.topo` to an archive release), so a bad build can be rolled back without rebuilding
from changed inputs.

**[proposed] Hydro snapshot.** Upload each cell's raw hydro GeoJSON next to the file (or as a CI artifact), and let a
rebuild reuse it when the service is down and the change being shipped does not concern hydro. Today every rebuild
needs the live service.

---

## 6. The pipeline, stage by stage

### 6.1 Driver: `pipeline/build_region.py`

`python pipeline/build_region.py --id S39E144 --osm australia-latest.osm.pbf [--osm-date …] [--work work] [--out dist-regions]`

1. DEM → `work/<ID>/<ID>.f32`.
2. Hydro → `work/<ID>/<ID>_hy_*.geojson` (bbox ±0.005° so features crossing the edge are clipped exactly at it).
3. OSM → `work/<ID>/<ID>.osm.pbf` (bbox ±0.05°, `complete_ways`; without `osmium` on the PATH the whole national
   file is read, which works but is much slower).
4. `prepare_vectors.py` → `work/<ID>/<ID>_vectors.json`.
5. Meta → `work/<ID>/<ID>_meta.json` (id, name from the catalogue, bounds, grid, sources).
6. `encode_region.ts` → `dist-regions/vic_<ID>.topo`, and one JSON line `{id, file, bytes}`.

### 6.2 DEM brick: `pipeline/prepare_dem.py` **[built]**

- Tile name `Copernicus_DSM_COG_10_{S|N}{lat:02d}_00_{E|W}{lon:03d}_00_DEM`.
- Each tile must be 3600 × 3600 with 1/3600° pixels (true below 50° latitude, so for all of Australia).
- Grid = the tile, plus the first row of the tile to the south, the first column of the tile to the east and the
  corner post of the south-east tile. A missing neighbour (ocean) repeats the cell's own last row or column.
- Non-finite samples become 0 m (with a warning).

### 6.3 OSM brick: roads, paths, POIs, coastline, OSM water **[built]**

**Ways kept** (`classify_way`): `highway=*` mapped to 13 classes (motorway … steps). Left off: sidewalks, crossings,
traffic islands, access aisles (`footway=*`), driveways, parking aisles and drive-throughs (`service=*`), areas,
indoor ways, service roads with `access=private` or `access=no` and no foot permission.

**Attributes**: flags bridge, tunnel, ford, unpaved (surface list, or a track without a surface), no-foot (motorway,
`foot=no|private|use_sidepath`, `access=no` without a foot permission), private (`access=private|customers|permit`
without one); SAC scale 1–6 (kept for tracks, paths, footways, cycleways, bridleways and steps); name = `name`,
else `ref`.

**Region edges** (`cut_runs`): each way is cut to the runs of nodes inside the cell plus one outside neighbour on
each side, so a way crossing the edge ends at the same outside node in both files.

**Links** (car-park aisles, driveways, sidewalks, crossings, pedestrian areas), left off the map except:

- `bridge_links`: the shortest pieces that join walking networks which would otherwise be separate, up to 500 m
  from a network (a join is at most 1 km), accepted shortest first while they still join two networks (Kruskal);
- `shortcut_links`: pieces of up to 500 m whose two ends are otherwise more than 1 km further apart on foot,
  driveways never;
- `edge_links`: any link piece that reaches the cell edge is left out on both sides, because the two files could
  judge it differently and leave a stub at the edge.

**Graph** (`build_graph`): ways are cut at junctions into edges, each simplified (Douglas-Peucker 2 m), quantised to
the 2e-5° grid (`COORD_SCALE` 50000) and merged through degree-2 nodes with equal attributes into chains. Topology
is carried by exact coordinate equality: distinct OSM nodes never share a grid point (a collision moves the later
node to the nearest free point), the nodes either side of the cell edge are kept as vertices and claim their grid
points first in node-id order (so both files place them alike), and a node only this file has is never nudged out
of the cell.

**POIs**: nodes, and closed ways at the mean of their nodes, tagged peak, saddle, cave entrance, alpine or wilderness
hut, shelter (not public transport), camp site, drinking water, viewpoint, toilets; `ele` is read from nodes when it
is a number (a trailing "m" is allowed); areas carry none.

**Sea** (`sea_polygon`, `sea_areas`): the cell is cut along the `natural=coastline` ways into faces, and every
coastline segment votes, by its length, "sea" for the face 1 cm to its right and "land" for the face 1 cm to its
left (OSM draws land on the left). The sea faces are simplified (3 m) without moving any vertex on the cell edge,
split along the 8 × 8 chunk grid, quantised, and pieces under 1 m² dropped. No coastline in the cell = all land.
The file is marked `vec.sea: true`: its class-1 areas are the sea and the rest of the cell is land.

**OSM water** (`load_osm_water`):

- salt water: `landuse=salt_pond`, or `salt=yes` on water or a wetland: used to mark hydro lakes salt;
- lakes: `natural=water` that is not a river kind (river, canal, stream, ditch, drain, rapids) and not
  intermittent or seasonal; and salt ponds: both can fill gaps in the state hydrography (6.4).

### 6.4 Hydro brick (Victoria: Vicmap Hydro) **[VIC]**

`load_vicmap(prefix, …)` in `pipeline/prepare_vectors.py` 959 turns the three Vicmap layers into the generic
vectors. Everything below is the Victorian mapping a new state's adapter must reproduce with its own source.

**Water areas** (`hy_water_area_polygon.feature_type_code` → class, `AREA_CLS`):

| Vicmap type | Class | Drawn as |
|---|---|---|
| `wb_lake`, `reservoir`, `pondage`, `pondage_sewerage` | 0 LAKE | blue lake |
| `wb_lake_salt`, `pondage_saltpan` | 0 LAKE + salt | grey salt lake / salt pan |
| `watercourse_area_river`, `…_channel_drain`, `…_drain`, `…_channel` | 2 RIVER | river area |
| `wetland_swamp` | 3 WETLAND | pale blue |
| `flat_sti` (flats subject to inundation) | not drawn | used only to veto OSM lakes |

Pieces are clipped to the cell, dropped under 150 m², simplified 3 m, quantised. Names are title-cased (Vicmap
names are upper case; `Mc` handled).

**Salt**: a lake is salt where the hydro type says so, or where OSM salt water covers at least half of it (Vicmap
types Lake Tyrrell and Lake Corangamite as plain lakes).

**Lakes the hydro leaves out** (`osm_only_lakes`): an OSM lake of 1 ha or more that hydro water covers less than a
fifth of, and hydro flood flats no more than 30 % of, is added as a lake with its OSM name, less what the coastline
makes sea; bigger ones first, each counting as cover for the rest. Salt ponds are added the same way as salt pans
from 150 m² up, whatever flats lie under them (the 129 disused ponds east of Lara, change `9993e26`).

**Watercourses** (`hy_watercourse`): `watercourse_river` → 0 RIVER; `watercourse_stream` and
`connector_structure` → 1 STREAM; `watercourse_channel`, `…_drain`, `…_channel_drain` → 2 CHANNEL;
`connector_river` → 3 CONNECTOR (river centre-lines through mapped river areas, low zooms only); other connectors
dropped. Hierarchy H/M/L → 2/1/0. Lines with the same class, name and hierarchy are merged, clipped, simplified 4 m
(a 1:25 000 product), quantised. A named watercourse loses its name where it runs more than 10 m inside a lake, so no
river name floats on a lake.

**Water points** (`hy_water_point`): waterfall, rapid, spring → POI types 10, 11, 12.

### 6.5 The vectors JSON: the key interface **[built]**

`prepare_vectors.py` writes one compact JSON per cell; the encoder reads nothing else about the map. A new state
adapter is done when it produces this for every cell, with the same meanings:

```json
{
  "bbox": [W, S, E, N], "coordScale": 50000, "sea": true,
  "roads":      [{ "c": 0-12, "f": flags, "n": "name", "s": 0-6, "p": [[x, y], ...] }],
  "waterLines": [{ "c": 0-3, "n": "name", "h": 0-2, "p": [[x, y], ...] }],
  "waterAreas": [{ "c": 0-3, "n": "name", "r": [[[x, y], ...], ...], "s": 1 }],
  "pois":       [{ "t": 1-12, "lon": 0.0, "lat": 0.0, "name": "", "ele": null }]
}
```

- `x, y` are integers on the 2e-5° grid (`round(lon * 50000)`), roads and areas already simplified and quantised.
- `roads[].p` chains share exact coordinates at junctions and at edge crossings (6.3).
- `waterAreas[].r`: outer ring first, then holes; rings not closed (no repeated first point); `"s": 1` marks salt.
- Class 1 in `waterAreas` is the sea and only the sea.

### 6.6 Encoder: `pipeline/encode_region.ts` **[built]**

- DEM: `encodeDem` in 240 × 240 blocks (TGD1, section 7.2), heights in 0.25 m units.
- Vectors: every feature goes to one of 8 × 8 chunks by the centre of its bounding box; the name table is built in
  order of first use, chunk by chunk (good delta coding), deflated (level 9).
- Salt: the indices of salt areas among each chunk's areas go to `ChunkRef.salt` (areas keep their order in a chunk).
- Container: `writeRegion` (section 7.1), credits from `credits.ts`, sources from the meta JSON.
- Self-check: decodes every DEM block (every 7th post compared; fails above 1 m) and every chunk (feature counts
  must match) before the file counts as built.

### 6.7 Index: `pipeline/region_index.mjs` **[built]**

`node pipeline/region_index.mjs <dir>` reads each `.topo` header and writes `{updated, regions: [{id, name, file,
bytes, sha256, created, counts, demMaxErrorM, sources}]}`. `--merge old new` keeps every old entry and replaces
those whose id the new index has; the result is sorted by id. CI merges each run's index into the release's.

---

## 7. The region file (.topo) contract

### 7.1 Container (`src/shared/regionfile.ts`) **[built]**

```
0      "TOPOGLB1"                 magic
8      u32 JSON length (LE)
12     u32 0                      reserved
16     JSON metadata (UTF-8)      ids, bounds, credits, codec parameters, section table (absolute offsets)
…      sections dem, names, vec   8-byte aligned
end-16 "TOPOEND1"  u32 CRC-32 of bytes [0, end-16)  u32 total length
```

`meta`: `format` (1), `id`, `name`, `bounds` [W, S, E, N], `created`, `sources`, `credits[]`, `dem` (north, west,
dLat, dLon, unit, min/max elevation, codec params, block offsets, max error), `vec` (scale, chunksX/Y, `chunks[]`
with offset, length, extent, feature counts and optional `salt[]`, `nameCount`, `counts`, optional `sea`),
`sections`.

### 7.2 Codecs **[built]**

- **TGD1 terrain** (`src/shared/demcodec.ts`): 8-neighbour least-squares predictor fitted per region; residuals
  quantised with a step chosen from the local slope: 0.5 m on ground flatter than 1:6, 1 m to 1:3, 2 m steeper, so a
  contour line moves at most 3 m; closed-loop encoding; adaptive binary range coder; independent 240 × 240 blocks.
  Decoded heights are Int16 in 0.25 m units (±8191 m).
- **TGV1 vectors** (`src/shared/vectorcodec.ts`): integer coordinates on the 2e-5° grid (rounding ≤ 1.1 m), delta
  coding with a half-step prediction and adaptive Exp-Golomb contexts; names move-to-front coded per section; road
  topology implicit in shared coordinates.

### 7.3 Capacities: what a state's data must fit into

| Field | Coded as | Used today | Free |
|---|---|---|---|
| Road class | 4-bit symbol | 13 (0–12) | 3 |
| Road flags | 6 bits | 6 | 0 |
| SAC scale | unsigned int, only for classes 7–12 (track … steps) | 0–6 | – |
| Water line class | 2-bit symbol | 4 (river, stream, channel, connector) | **0** |
| Water line hierarchy | 2-bit symbol | 3 (0–2) | 1 |
| Water area class | 2-bit symbol | 4 (lake, sea, river, wetland) | **0** |
| POI type | 4-bit symbol | 12 (1–12) | 3 (13–15) |
| POI elevation | unsigned int, whole metres + 1 | – | negative or unknown is stored as none |
| Salt | header list per chunk | – | open (header) |

A new state's hydro classes must map into the four line and four area classes. A fifth class means a new format
version and an app that reads it before any file uses it.

### 7.4 Compatibility rules **[built]**

- Apps refuse any `format` other than 1 with "needs a newer version of the app".
- Optional header fields are the way to add facts (precedents: `ChunkRef.salt`; `vec.sea`, which also changed the
  meaning of area class 1 from pondage to sea only in files that set it).
- The app reads `meta.id` from inside the file; the file name is a convention only.

### 7.5 Size profile (release of 5 Dec 2026) **[built]**

40 files, 157.7 MB in all; smallest `S39E140` 136 kB, largest `S38E145` 8.0 MB, median 3.77 MB. Terrain dominates
away from the cities: `S39E144` is 980 kB terrain + 611 kB vectors + 52 kB names of 1.66 MB; the South Australian
border strip `S37E140` is 3.84 MB, 93 % of it terrain.

---

## 8. The app contract: what the phone does with a file

- **Import** **[built]**: Add region opens the Android file picker; the file is verified in a worker (container and
  CRC) before it is stored; it is stored under its `meta.id`, replacing a file with the same id.
- **Reading** (`src/worker/region.ts`) **[built]**: DEM blocks decoded on demand with an LRU of 72 blocks, vector
  chunks with an LRU of 40; 1/4 and 1/8 overviews built in the background for low zooms.
- **Tiles** (`src/worker/tiles.ts`, `src/map/style.ts`) **[built]**:

| Source | Zooms | Notes |
|---|---|---|
| terrain (terrarium) | 5–12 | full grid from 11, 1/4 at 10, 1/8 below; **0 m outside loaded regions** |
| slope | 10–14 | central differences, ellipsoidal spacing, shaded 15° to ≥ 40° |
| contours | 10–15 | marching squares on the phone; 10 m from 14 … 200 m at 10 |
| vectors | 6–14 (enlarged beyond) | roads by class from zoom 6 (motorway) to 13 (service, steps); waterways from 7 to 12 by class and hierarchy; road names from 13, waterway names from 12 |

- **Points** **[built]**: peaks and huts from 11, camps and waterfalls from 12, the rest from 13 (rapids 14).
  Toilets and drinking fountains are thinned where they crowd: one per 256/128/85 px cell at zooms 13/14/15
  (fountains 128/128/85), all from 16; an isolated one always shows from 13. The metres those cells mean scale with
  the cosine of the latitude.
- **Lake labels** **[built]**: named lakes and wetlands from the zoom at which they cover 3000 px² (55 × 55), never
  before 8; one label per water body at its pole of inaccessibility; pieces with the same name within 2 km share
  one label, also across a region edge; salt ones say "(salt)" unless the name already does ("Salt Lake").
- **Sea** **[built]**: from zoom 8, a file with `vec.sea` paints land under its whole cell and its own sea on top;
  below zoom 8 and outside loaded regions the bundled Natural Earth coast is drawn (1:10M in south-east
  Australia, 1:110M elsewhere).
- **Catalogue use** **[VIC]**: the cell grid and outline on the globe, the "not loaded yet" sheet (which names the
  file `vic_<ID>.topo`), the welcome line, and the default view `[140, -40, 150, -33]` when no region is loaded.
- **State-neutral calculations** **[built]**: geodesics (Karney), MGA2020 grid references by the general UTM zone
  rule (zones 49–56 all work), GDA2020 plate motion, WMM2025, Tobler walking times, A* routes across files through
  their shared edge vertices.

---

## 9. Region workflows: local, CI, publishing

### 9.1 Build one cell locally **[built]**

```sh
npm ci
python3.12 -m venv .venv && .venv/bin/pip install -r pipeline/requirements.txt
sudo apt-get install -y osmium-tool           # optional, much faster OSM cut
curl -L -o work/australia-latest.osm.pbf https://download.geofabrik.de/australia-oceania/australia-latest.osm.pbf
#   (or https://download.openstreetmap.fr/extracts/oceania/australia-latest.osm.pbf)
.venv/bin/python pipeline/build_region.py --id S39E144 --osm work/australia-latest.osm.pbf --out dist-regions
.venv/bin/python -m unittest discover -s pipeline -p 'test_*.py' -v
```

### 9.2 The Regions workflow (`.github/workflows/regions.yml`) **[built]**

- **Triggers**: `workflow_dispatch` with `regions` (ids separated by spaces, or `all`), **and every push that touches
  `pipeline/**`, the codecs, `credits.ts` or the workflow**. A push carries no input, so it builds `S38E145`.
- **Steps**: install `osmium-tool`, the pinned Python packages and `npm ci`; run the pipeline unit tests; download
  OSM (Geofabrik, then the mirror, with stall and time limits); build each cell (`work/<ID>` deleted after each);
  write the index; publish to release `regions-v1` (created on first use, its tag on a standalone commit holding only
  the release notes, because the workflow token may not tag a commit containing workflow files); upload the files
  with `--clobber`; merge the run's index into the release's.
- **Concurrency**: one Regions run per branch at a time; a new run waits for the running one rather than cancelling
  it (GitHub keeps one waiting run per group: a third dispatch replaces the waiting one).
- **Timings**: all 40 cells 55 min (5 Dec 2026); the runs of 1–3 Dec 2026, each for its own set of cells, took 2.6
  to 79 minutes.

### 9.3 The App workflow (`.github/workflows/app.yml`) **[built]**

- Runs on every push and by hand; a newer run on the same branch cancels the older.
- `build`: version `0.1.<run number>`, typecheck, unit tests, web build, the no-network checks, APK (debug, signed
  with the committed test key), INTERNET permission check.
- `donecheck-browser` and `donecheck-android` (emulator in airplane mode, real file picker, GPS, reboot) load
  `SAMPLE_REGION` from the release (waiting up to 75 minutes while a Regions run builds it).
- `pages`: rebuilds the download page from the release's `regions-index.json` (each file, its size and build date),
  keeps the newest 8 APKs and 3 done-check reports, pushes `gh-pages`; `deploy-pages` deploys it (Settings → Pages →
  Source must be "GitHub Actions") and waits until `builds.json` shows the new version.

### 9.4 Publishing rules (how this project ships) **[built]**

1. Every push carries `[skip ci]` in the commit subject. Without it a push to `pipeline/**` rebuilds and republishes
   `S38E145`, and any push starts an App run and a new version number.
2. Builds are dispatched by hand, for exactly the cells a change affects:
   `gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/regions.yml/dispatches -f ref=<branch> -f 'inputs[regions]=S39E144'`
3. Watch the run to the end (`gh api repos/…/actions/runs/<id>`); read the build log's per-cell lines (Links, OSM,
   Lakes, Sea, Vicmap, Self-check).
4. Verify what was published (runbook R1, steps 6–8).
5. Refresh the download page: dispatch the App workflow (a new `0.1.N`), or re-run the `pages` and `deploy-pages`
   jobs of the last App run after deleting its `github-pages` artifact (a re-run keeps its version number).

---

## 10. Quality gates: what "done" means

| Gate | Where | Pass |
|---|---|---|
| Pipeline unit tests | `pipeline/test_prepare_vectors.py` (53 tests: edge joins, links, nudging, sea, water classes, salt, lakes, salt ponds) | all pass; CI runs them before any build |
| App unit tests | `tests/unit/*.test.ts` (38 tests: codecs, container, geodesy, MGA2020, WMM2025, contours, Tobler, A*, tiles, style) | all pass |
| Encoder self-check | `encode_region.ts` | DEM error ≤ 1 m, every chunk decodes with its counts |
| Edge joins | `npx tsx tools/checks/edge-joins.mts A.topo B.topo` | `NOT joined 0` in both directions, against every built neighbour |
| Sea | `tools/checks/osm_sea.py <extract>` (the sea rule on the OSM extract, at known places per cell) and `tools/checks/sea-points.mts` (the built file) | every known place on the right side |
| Salt lakes | `tools/checks/salt-lakes.mts` | no BAD; named salt lakes labelled, tiles carry them salt |
| In-app views and routes | `node tools/checks/region-check.mjs <prefix> <spec>` | views draw contours, roads, water, names; routes plan; **0 external requests** |
| Done-checks | App workflow | 18 browser checks and 18 Android checks pass |
| Size | the release itself | reported from the published file, not the local build |

**Reporting standard** (how results are handed over):

- numbers before adjectives: features, km, ha, bytes, before and after, with the file and cell;
- screenshots at device scale 1 for checks a script reads, 2 for screenshots a person looks at; MapLibre zooms use
  512 px tiles (1° of longitude is about 512 × 2^z / 360 px at zoom z), so plan views with that;
- comparison overlays (for example OSM outlines in red) are drawn by the check script only, never by the app;
- what was skipped or could not be checked is said as plainly as what passed.

---

## 11. Runbooks

### R1. Ship a pipeline change to the cells it affects

Worked example: OSM salt ponds drawn as salt pans (change `9993e26`, cell `S39E144`).

1. Measure the problem on the released file (what is drawn at each affected place, with counts and areas).
2. Change the rule; add unit tests that fail without the change; run both test suites.
3. Dry-run the changed functions on today's OSM extract where a full build is not possible.
4. Commit with `[skip ci]`, push.
5. Build the cell locally and compare it with the released file: content per class, sizes, the affected places,
   sea points, salt lakes, edge joins with every built neighbour.
6. Dispatch the Regions workflow for the cell; watch it; download the published file; its sha256 must equal the
   merged index's entry, and every other index entry must be unchanged.
7. Repeat the checks of step 5 on the published file; take the screenshots.
8. Refresh the download page (9.4 step 5); report with numbers, and say that the rebuild used a newer OSM extract,
   so other content in the cell may have shifted slightly.

### R2. Rebuild everything

Dispatch with `regions=all` (55 min for 40 cells). Afterwards run `edge-joins.mts` over every neighbouring pair,
`sea-points.mts` on the coastal cells and `salt-lakes.mts` on the cells with salt lakes, then refresh the download
page.

### R3. A single-cell rebuild broke an edge join

A rebuild with a newer OSM extract can move or add ways near the edge that the neighbour, built from an older
extract, does not have. Run `edge-joins.mts` against each neighbour after every single-cell rebuild; if any chain is
`NOT joined`, rebuild the neighbours in the same run (one dispatch with all the ids, one OSM extract).

### R4. A source is down

- **OSM**: the workflow already falls back to the mirror; locally, use the mirror.
- **Hydro (DataVic)**: no fallback. Test with one tiny request (a `GetFeature` with `count=5` and a small bbox);
  check `https://www.data.vic.gov.au/` (home page news, and `/datavic-planned-outage`); wait, and keep a
  background check that retries every few minutes. A CI run started during an outage fails in the fetch step after
  a minute or two of retries and publishes nothing.
- **Copernicus**: 403/404 are read as ocean; other errors retry 5 times and stop the build.

### R5. Roll back a cell

Re-upload the previous file kept before the rebuild (section 5, Retention) with `gh release upload regions-v1
<file> --clobber`, then put its index entry back (`region_index.mjs` on a folder holding just that file, `--merge`
into the release index) and refresh the download page. Without a kept copy, a rollback is a rebuild from the earlier
commit, with today's inputs.

### R6. Investigate "why is this drawn like that?"

- `find-names.mts`, `roads-near.mts`, `elevation.mts`, `dem-grid.mts` on the built file;
- `tools/checks/osm_near.py <pbf> <lon> <lat> <m>`: every OSM way near a point with its tags (gap in the data, or in
  the pipeline?);
- Overpass for one-off OSM questions, not for builds: `https://maps.mail.ru/osm/tools/overpass/api/interpreter`
  answered when `overpass-api.de` did not; quick repeated queries may come back empty.

---

## 12. Building another state: the adapter kit

### 12.1 What works unchanged **[built]**

Copernicus DEM (all of Australia is below 50°), the OSM brick (roads, paths, links, POIs, coastline, sea, OSM
lakes and salt), the vectors JSON, the encoder and format, the index and release, the app's reader, tiles and style,
MGA zones 49–56, GDA2020, WMM2025, routing and profiles, both CI workflows' structure and all quality gates.

### 12.2 The Victoria seams (every place a state plugs in) **[VIC]**

| File | Line | Victorian today | For a new state |
|---|---|---|---|
| `src/shared/regions-vic.ts` | all | `VIC_REGIONS`, `SAMPLE_REGION`, `VIC_OUTLINE` | a catalogue per state, or one national catalogue (12.5) |
| `pipeline/build_region.py` | 23 | name read from `regions-vic.ts` | read the catalogue that lists the cell |
| `pipeline/build_region.py` | 50, 66 | runs `fetch_vicmap.py`; `sources.vicmap` | run the hydro adapter(s) for the cell; record each source |
| `pipeline/build_region.py` | 73 | output `vic_<ID>.topo` | file prefix decision (12.5) |
| `pipeline/fetch_vicmap.py` | all | DataVic WFS, three layers | the state's fetcher |
| `pipeline/prepare_vectors.py` | 30, 64, 849–881, 959–1102, 1108 | `HYDRO_TOL_M` 4 m for 1:25 000, `VIC_POI`, `title_case`, `HIER`, `AREA_CLS`, `SALT_AREAS`, `flat_sti`, `load_vicmap`, `--vicmap-prefix` | the state's mapping into the same classes; tolerance from the source's scale |
| `src/shared/credits.ts` | 26–31 | Vicmap credit | the state's credit and "Changes:" text |
| `pipeline/RELEASE_NOTES.md` | all | Victoria text and credits | state text |
| `.github/workflows/regions.yml` | 10, 31, 58–59, 111 | default `S38E145`, tag `regions-v1`, `all` from `regions-vic.ts`, title "Victoria regions (v1)" | state input or national list; tag decision |
| `.github/workflows/app.yml` | 19–20 | `RELEASE_TAG`, `SAMPLE_REGION` | sample cell per release |
| `src/main.ts` | 20, 219–232, 340, 379–381, 802 | catalogue import, globe overlay, "not loaded" sheet, welcome line | all catalogues; neutral strings |
| `src/map/style.ts` | 35, 167 | default bounds `[140, -40, 150, -33]`; `vic-fill` highlight | bounds of the catalogue; highlight per state |
| `scripts/build_world.py` | 82 | 10m detail only in `box(136, -44, 154, -31)` | widen the window for WA, NT, Queensland |
| `tools/checks/osm_sea.py` | 22 | `KNOWN` land and sea places for Victorian cells | known places for each coastal cell |
| `src/worker/tiles.ts` | 216–224 | thinning cells described in metres for 34–39°S | nothing to change; cells are in pixels (bigger in metres further north) |

### 12.3 The hydro adapter interface **[proposed]**

Today the Victorian mapping lives inside `prepare_vectors.py`. Before a second state, split it so that the generic
rules (clip, simplify, quantise, salt share, OSM lakes, names off inside lakes) work on a normalised input:

- `fetch_<source>.py --bbox W,S,E,N --out <prefix>` writes normalised GeoJSON:
  - lines with `cls` (0 river, 1 stream, 2 channel, 3 connector), `hier` (0–2), `name` (proper case);
  - areas with `cls` (0 lake, 2 river area, 3 wetland), `salt` (bool), `name`; and flats (not drawn);
  - points with `poi` (10 waterfall, 11 rapid, 12 spring), `name`;
  - and its source credit and fetch date.
- `load_hydro(prefix, …)` replaces `load_vicmap`, with the source's simplification tolerance as a parameter.
- Victoria's adapter becomes `fetch_vicmap.py` + its mapping table; the acceptance test for the split is that
  `<ID>_vectors.json` for a few Victorian cells is identical before and after it, from the same inputs.
- Each adapter gets unit tests for its mapping table, like `WaterAreaClassTest`.

**Survey a source before writing its adapter** (record the answers in the adapter's docstring):

1. Licence and attribution text, and whether derived data may be redistributed under the ODbL alongside OSM.
2. Access: service type (WFS, ArcGIS REST), page size limit, total count, axis order, CRS (GDA94 or GDA2020).
3. Scale and accuracy (sets the simplification tolerance; Vicmap is 1:25 000 → 4 m).
4. Classes and attributes, and their mapping into section 7.3's four line and four area classes; salt, flood-flat
   and intermittent types.
5. Coverage at the state border: does it stop at the border, or overlap the neighbour's data?
6. Update cadence and outage history.

### 12.4 Candidate sources (surveyed 23 Dec 2026; verify every row before use)

| State | Candidate | Access seen | Licence seen | Notes |
|---|---|---|---|---|
| New South Wales | NSW Hydrography (Spatial Services): Hydro Line, Hydro Area | ArcGIS REST (`portal.spatial.nsw.gov.au` NSW_Water_Theme), WMS | CC BY 4.0 on the NSW Water theme page; some listings say CC BY 3.0 AU | separate GDA94 and GDA2020 services; one record suggests asking Spatial Services about access |
| Tasmania | LIST Hydrographic Lines, Areas, Points | ArcGIS REST `services.thelist.tas.gov.au/…/Public/OpenDataWFS/MapServer` (layers 22, 23); 2000 records per request | CC BY 3.0 AU (© State of Tasmania) | areas include estuaries, mudflats, coastal flats: map them carefully |
| Queensland | Hydrographic features – Queensland series (watercourse lines, waterbody areas) | ArcGIS `spatial-gis.information.qld.gov.au/…/InlandWaters/WaterCoursesAndBodies/MapServer`; downloads | CC BY 4.0 on Queensland pages; some mirrors "not specified" | waterbodies generally over 625 m² |
| South Australia | Watercourses in SA; Waterbodies in SA (Department for Environment and Water) | WaterConnect downloads (Shapefile, KMZ, GeoJSON) | CC BY 3.0 AU | updated 2020–2022; mixed capture scales; matters for the five Victorian border strips too |
| Western Australia | Hydrography, Linear (Hierarchy) DWER-031 | SLIP ArcGIS services, file geodatabase | DWER licence agreement; SLIP metadata says "not open" | major streamlines only; probably not a 1:25 000 equivalent |
| All (fallback) | Geoscience Australia Surface Hydrology Lines and Polygons (National) | data.gov.au, GA WFS | CC BY 4.0 | 1:250 000: far coarser than Vicmap |
| NT, ACT | not surveyed | – | – | ACT lies inside NSW cells |

### 12.5 Cells shared by two states **[proposed]**

Principle 3 means a border cell must be one file built from every source that covers it. Today the build uses
Vicmap alone in every cell, and Vicmap reaches well past the border in places: the waterways drawn in South
Australia's part of the border strips, such as Ral Ral Creek and the River Murray at Renmark, come from it. A second
state's source will overlap Vicmap there, so each source must be clipped to its own state (or each feature given one
owner) before they are merged, or the same river is drawn twice.

Decisions to take before the second state:

1. **One national catalogue** keyed by cell id, each cell listing the states it touches (and their land area), so
   no cell is built twice.
2. **Hydro union**: run each touching state's adapter, clip each to its state polygon, merge; for rivers on the
   border (the Murray), pick one owner per river and say which in the adapter docs.
3. **File names**: keep `vic_<ID>.topo` for Victorian-only cells and use a neutral prefix (for example `au_<ID>`)
   for the rest, or rename all; the app does not care, people and the download page do.
4. **Release and index**: one release and one index keyed by id works for any number of states; rename the release
   title.
5. **Border strips**: decide whether a cell holding only a sliver of the state is built in full for that sliver
   (today the five E140 cells hold 21–333 km² of Victoria each, 94–97 % of each file's roads, water and places are in
   South Australia, and they are 14 MB in all, 93 % of each file terrain).

### 12.6 New-state checklist

1. **Decide**: state code, release and file naming, cells (catalogue with names and land areas), border policy,
   hydro source (12.3 survey), sample cell for the done-checks.
2. **Catalogue**: cells with at least 15 km² of the state's land; hand-written names; outline for the globe.
3. **Hydro adapter**: fetcher with paging, count check, retries, User-Agent; mapping table into the fixed classes;
   tolerance from the source scale; credit text; unit tests.
4. **Pilot cell**: build one inland and one coastal cell locally; run every gate in section 10; compare file size
   with a similar Victorian cell; look at it in the app.
5. **CI**: let the Regions workflow take the state (or national list); keep `[skip ci]` pushes and manual
   dispatch; publish.
6. **App**: import the catalogue and outline; neutral welcome and "not loaded" text; default bounds; globe detail
   window; sample cell.
7. **Full build**, then edge joins on every neighbouring pair including those across state lines; sea checks with
   known places for each coastal cell; salt-lake check where there are salt lakes.
8. **Document**: README, release notes, credits, and this blueprint's seam table.

---

## 13. Known limits and accepted decisions

As re-checked on app 0.1.24 and the region files of 5 December 2026 (decided 23 December 2026: not to be fixed):

| Item | Measured |
|---|---|
| The Murray has no name on the map below the upper river: it is mapped there as river areas, and the app does not label river areas | about 195 km² over 11 cells, including the River Murray in South Australia; named Murray lines only in the upper Murray (about 54 km); the Snowy at Orbost and the Edward River likewise |
| Border strips | five cells with 21–333 km² of Victoria each; 94–97 % of each file's roads, water and places in South Australia; 14 MB in all; terrain 93 % of each file (S37E140: 3.58 of 3.84 MB) |
| Toilets with restricted access are drawn | 293 drawn as WC |
| Terrain walls at the outer edge of the loaded area (0 m outside) | up to 1,716 m (S37E148 north edge); seams between loaded files match to 1 m from zoom 11, mean 6–19 m (worst 75.5 m) at zoom 10 and below in the mountains |
| Toilets are the text "WC", not an icon | – |
| Cell labels repeat 2–4 times at zooms 8–9.5 | – |

Other limits of the build as it stands:

- No hydro snapshot and no previous-file archive (section 5).
- A rebuild always takes today's OSM: content drifts between cells built on different days (R3).
- OSM salt wetlands are not added where Vicmap leaves them out (for example 34 ha at 146.468, −38.694), and an OSM
  salt lake that Vicmap covers by a fifth or more is drawn only where Vicmap has it (way 143488975, 56 ha, 21 %
  drawn).

---

## Appendix A: constants

| Constant | Value | Where |
|---|---|---|
| `COORD_SCALE` | 50000 per degree (2e-5°, rounding ≤ 1.1 m) | `prepare_vectors.py` 28, `vectorcodec.ts` 15 |
| `OSM_TOL_M` | 2.0 m (roads, paths) | `prepare_vectors.py` 29 |
| `HYDRO_TOL_M` **[VIC]** | 4.0 m (1:25 000 watercourses) | `prepare_vectors.py` 30 |
| `AREA_TOL_M` | 3.0 m (water areas) | `prepare_vectors.py` 31 |
| `MIN_WATER_AREA_M2` | 150 m² (also the salt-pond minimum) | `prepare_vectors.py` 32 |
| `LINK_MAX_M` / `SHORTCUT_MAX_M` / `SHORTCUT_SAVE_M` | 500 / 500 / 1000 m | `prepare_vectors.py` 91–93 |
| `SEA_TOL_M` / `SEA_PIECES` | 3.0 m / 8 × 8 | `prepare_vectors.py` 578–579 |
| `OSM_SALT_SHARE` | 0.5 | `prepare_vectors.py` 890 |
| `LAKE_INSET_M` | 10 m | `prepare_vectors.py` 891 |
| `OSM_LAKE_MIN_M2` / `OSM_LAKE_VICMAP_SHARE` / `OSM_LAKE_FLAT_SHARE` | 10 000 m² / 0.2 / 0.3 | `prepare_vectors.py` 918–920 |
| Hydro bbox margin / OSM extract margin | 0.005° / 0.05° | `build_region.py` 50, 54 |
| DEM grid | 3601 × 3601, 1/3600° | `build_region.py` 62–63 |
| DEM unit / steps / contour shift / block | 0.25 m / 0.5, 1, 2 m / 3 m / 240 | `demcodec.ts` 27–30, `encode_region.ts` |
| Vector chunks | 8 × 8 | `encode_region.ts` |
| WFS page | 5000 features | `fetch_vicmap.py` |
| App DEM / chunk caches | 72 blocks / 40 chunks | `region.ts` 11–12 |
| Road minimum zooms | 6, 6, 7, 8, 9, 11, 13, 10, 12, 12, 12, 12, 13 (classes 0–12) | `tiles.ts` 211 |
| Thinning | toilets 256/128/85 px, fountains 128/128/85 px at 13/14/15; all from 16 | `tiles.ts` 215, 226–229 |
| Lake labels | from zoom 8, ≥ 3000 px², pieces within 2000 m share one | `tiles.ts` 275–279, 390 |
| Region coastline from zoom | 8 | `style.ts` 32 |

## Appendix B: commands

```sh
# tests
python -m unittest discover -s pipeline -p 'test_*.py' -v
npm test

# one cell
python pipeline/build_region.py --id S39E144 --osm work/australia-latest.osm.pbf --out dist-regions

# index
node pipeline/region_index.mjs dist-regions > dist-regions/regions-index.json
node pipeline/region_index.mjs --merge old-index.json dist-regions/regions-index.json > merged-index.json

# dispatch (push with [skip ci] first)
gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/regions.yml/dispatches -f ref=<branch> -f 'inputs[regions]=S39E144'
gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/app.yml/dispatches -f ref=<branch>
gh api "repos/SamPlatypus/Topo-Globe/actions/runs?branch=<branch>&per_page=5"

# published file
gh release download regions-v1 -p vic_S39E144.topo -p regions-index.json -D work/check
sha256sum work/check/vic_S39E144.topo

# checks on built files
npx tsx tools/checks/edge-joins.mts work/regions/vic_S39E144.topo work/regions/vic_S38E144.topo
npx tsx tools/checks/sea-points.mts work/regions/vic_S39E144.topo 144.36,-38.13,sea,Corio-Bay 144.25,-38.35,land,Geelong-west
npx tsx tools/checks/salt-lakes.mts work/regions/vic_S39E144.topo
npx vite build && node tests/e2e/serve.mjs dist 4173 &    # then region-check.mjs; stop the server afterwards
node tools/checks/region-check.mjs work/checks/geelong spec.json
```

## Appendix C: file inventory

| Path | Role |
|---|---|
| `pipeline/build_region.py` | driver for one cell |
| `pipeline/prepare_dem.py` | Copernicus tiles → 3601² grid |
| `pipeline/fetch_vicmap.py` **[VIC]** | Vicmap Hydro WFS → GeoJSON |
| `pipeline/prepare_vectors.py` | OSM and hydro → vectors JSON (the Vicmap mapping is inside) |
| `pipeline/encode_region.ts` | vectors + DEM → `.topo`, self-check |
| `pipeline/region_index.mjs` | index and merge |
| `pipeline/test_prepare_vectors.py` | pipeline unit tests |
| `pipeline/requirements.txt` | numpy 2.5.4, rasterio 1.5.2, shapely 2.2.0, osmium 4.3.2 |
| `pipeline/RELEASE_NOTES.md` **[VIC]** | release text |
| `src/shared/regionfile.ts`, `demcodec.ts`, `vectorcodec.ts`, `rangecoder.ts`, `intcoder.ts`, `crc32.ts` | format and codecs (shared by encoder and app) |
| `src/shared/credits.ts` | credit texts (embedded in every file) |
| `src/shared/regions-vic.ts` **[VIC]** | the catalogue |
| `src/worker/region.ts`, `tiles.ts` | reading files and making tiles on the phone |
| `src/map/style.ts` | map style |
| `src/main.ts`, `src/app/platform.ts`, `android/…/TopoNativePlugin.java` | app, file picker import, storage |
| `scripts/build_world.py` | globe base map |
| `scripts/build-pages.mjs` | download page |
| `.github/workflows/regions.yml`, `app.yml` | CI |
| `tests/e2e/*` | done-checks, release download helper, static server |
| `tools/checks/*` | region checks (see its README) |

## Appendix D: glossary

- **Cell / region**: a 1° × 1° square named by its south-west corner; one `.topo` file.
- **Chunk**: one of the 8 × 8 pieces of a file's vector data, decoded independently.
- **Chain**: a road or path line between junctions, merged through simple nodes with equal attributes.
- **Edge node**: a node either side of a cell edge, kept in both neighbouring files so routes join.
- **Link**: a car-park aisle, driveway, sidewalk, crossing or pedestrian area: off the map unless it joins networks
  or is a short cut.
- **Hydro**: the state's authoritative hydrography (Vicmap Hydro in Victoria).
- **Flats**: flood-prone flats (`flat_sti`), never drawn; they stop OSM water being added as a lake.
- **Salt pan**: a salt lake or salt pond, drawn grey, listed per chunk in `ChunkRef.salt`.
- **Done-check**: the automated end-to-end check of the app in CI (browser and Android emulator).

## References

Data sources and notices used above:

- [Copernicus DEM GLO-30 on AWS](https://copernicus-dem-30m.s3.amazonaws.com) ·
  [Geofabrik Australia](https://download.geofabrik.de/australia-oceania/australia-latest.osm.pbf) ·
  [OpenStreetMap France mirror](https://download.openstreetmap.fr/extracts/oceania/australia-latest.osm.pbf)
- [DataVic](https://www.data.vic.gov.au/) · [DataVic planned outage (1–2 Dec 2026)](https://www.data.vic.gov.au/datavic-planned-outage)
- [NSW Hydrography](https://data.nsw.gov.au/data/dataset/nsw-hydrography) ·
  [NSW Water theme](https://www.nsw.gov.au/environment-land-and-water/spatial-data-and-mapping/foundation-spatial-data-framework/water)
- [LIST Hydrographic Lines](https://data.gov.au/data/dataset/list-hydrographic-lines) ·
  [LIST Hydrographic Areas](https://data.gov.au/data/dataset/list-hydrographic-areas) ·
  [LIST OpenDataWFS layer 23](https://services.thelist.tas.gov.au/arcgis/rest/services/Public/OpenDataWFS/MapServer/23)
- [Hydrographic features – Queensland series](https://www.data.qld.gov.au/dataset/hydrographic-features-queensland-series) ·
  [Queensland WaterCoursesAndBodies service](https://spatial-gis.information.qld.gov.au/arcgis/rest/services/InlandWaters/WaterCoursesAndBodies/MapServer/layers)
- [Watercourses in South Australia](https://data.gov.au/data/dataset/watercourses-in-south-australia) ·
  [Waterbodies in South Australia](https://data.gov.au/data/dataset/waterbodies-in-south-australia)
- [Hydrography, Linear (Hierarchy) DWER-031](https://catalogue.data.wa.gov.au/dataset/hydrography-linear-hierarchy)
- [Surface Hydrology Lines (National)](https://data.gov.au/data/dataset/surface-hydrology-lines-national) ·
  [Surface Hydrology Polygons (National)](https://data.gov.au/data/dataset/831ba94a-8433-44f9-8243-8df16df36967)
