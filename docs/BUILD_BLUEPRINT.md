# Topo Globe Build Blueprint: the shared core

This is the operating manual of the map build, and it is the same for every Australian state. It covers:

- what the region files are made of;
- the rules every stage keeps;
- how files are built, checked, published and loaded;
- how cells fit together across region and state edges;
- how a new state is added.

This file is the shared core. The other two documents are:

| File | What it holds | Status |
|---|---|---|
| `CLAUDE.md` (repository root) | the short brief every build session reads first | in use |
| `docs/states/VIC.md` | Victoria: catalogue, Vicmap Hydro, border cells, outages, build history, limits | built: 40 cells published |
| `docs/states/NSW.md` | New South Wales: source facts, cells, border cells, session plan, open checks | survey, adapter and catalogue done, 29 Dec 2026; its 83 new cells published, 30 Dec 2026 and 2 Jan 2027 |

**Reading order for a build session:** `CLAUDE.md`, then this file, then `docs/states/<STATE>.md`.

**Provenance.** The content was extracted from the code at commit `9993e26` (23 December 2026). On 29 December 2026
it was split into this core and the state files, a documentation change only (code as at commit `ecfd67a`). On
the same day step 2 of the state sequence (13.1) built the shared code it proposed: the national catalogue, the
hydro adapter interface, the border method, edge matching, the golden test and the publishing rules. Victoria's
files come out identical. Where the documents and the code disagree, the code wins and the documents should be
fixed.

Tags used throughout:

- **[built]**: in place and working today.
- **[VIC]**: Victoria-specific in the code today. Each is a seam a new state plugs into; section 13.3 lists them
  all with file and line.
- **[proposed]**: not built yet.
- **[by hand]**: kept by hand, as `CLAUDE.md` says.
- **[step 2]**: built in step 2 of the state sequence (13.1), on 29 December 2026.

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
11. [Stitching: how cells fit together like Lego bricks](#11-stitching-how-cells-fit-together-like-lego-bricks)
12. [Cells shared by two states: the border method](#12-cells-shared-by-two-states-the-border-method)
13. [Building another state: sequence, sessions, adapter kit](#13-building-another-state-sequence-sessions-adapter-kit)
14. [Runbooks](#14-runbooks)
15. [Known limits](#15-known-limits)
- [Appendix A: constants](#appendix-a-constants)
- [Appendix B: commands](#appendix-b-commands)
- [Appendix C: file inventory](#appendix-c-file-inventory)
- [Appendix D: glossary](#appendix-d-glossary)
- [References](#references)

---

## 1. The bricks

The build is a chain of bricks with fixed interfaces between them.

- Most bricks know nothing about Victoria. A new state replaces only the state bricks, and keeps every core brick
  and every interface.
- A state's bricks are described in its state file: its catalogue, its hydro source and mapping, its credit, and
  its border cells.

```
             STATE BRICKS (swap per state)                 CORE BRICKS (same for every state)
             ─────────────────────────────                 ──────────────────────────────────
 Catalogue   cells, names, outline        ──┐
                                            ├─► Driver (build_region.py) ─► DEM (prepare_dem.py, Copernicus GLO-30)
 Hydro       fetch + class mapping        ──┤                             ─► OSM (prepare_vectors.py: roads, paths, POIs,
             (hydro_vicmap.py +             │                                 coastline → sea, OSM lakes/salt)
              fetch_vicmap.py)              │                             ─► Hydro (hydro.py: the rules of 6.4, zones)
                                            │                             ─► Vectors JSON  ◄── the key interface (6.5)
                                            │                             ─► Edge matching (edge_match.ts, 11.3)
 Credits     licence + attribution text   ──┤                             ─► Encoder (encode_region.ts, app codecs)
 App strings welcome line, default view,  ──┘                             ─► .topo file (format 1) ─► index ─► release
             globe detail window                                          ─► App (reader, tiles, style) ─► download page
```

| Brick | Interface in | Interface out | State-specific? |
|---|---|---|---|
| Catalogue | – | `src/shared/catalogue.json`: states, cells `{id, name, file, builtBy, land}`; outlines in `outlines.ts` | one entry per state and cell |
| DEM | cell id | `<ID>.f32`, 3601 × 3601 float32 heights | no |
| OSM | national `.osm.pbf` | roads, POIs, coastline, OSM water (in memory) | no |
| Hydro | cell bbox | raw source files; the adapter maps them to a `HydroInput` (13.4) | **yes**: the adapter `hydro_<source>.py` |
| Vectors | OSM + Hydro | `<ID>_vectors.json` (section 6.5) | no |
| Edge matching | vectors JSON + DEM + published neighbours | the vectors JSON fitted to them, and a report (11.3) | no |
| Encoder | `.f32` + vectors JSON + meta JSON | the file the catalogue names, e.g. `vic_<ID>.topo` | no |
| Index / release | `.topo` files | `regions-index.json`, release assets | naming only |
| App | `.topo` file picked on the phone | map, routes, profiles | catalogue and strings only |

---

## 2. Principles

These are the rules the code keeps everywhere. A change that breaks one of them needs a decision, not just a
commit.

1. **The app makes no network calls.** **[built]** This is checked in several places:
   - The APK does not request the INTERNET permission. CI checks this with `aapt2 dump permissions`.
   - The web bundle may not contain a remote `fetch(`. CI checks this with grep.
   - `index.html` carries `default-src 'self'`.
   - Both done-checks count the requests leaving the device, and the count must be 0.

   Region files reach the phone only through the Android file picker.
2. **Only mapped, authoritative features.** **[built]** Nothing is derived from elevation: no synthetic streams,
   and no generated peaks.
   - Waterways come from the state hydrography.
   - Roads, paths and walker POIs come from OpenStreetMap.
   - The sea comes from the OSM coastline.
   - Terrain comes from Copernicus GLO-30. Only Lord Howe Island has its state's own heights, because Copernicus is
     wrong there (6.2).
3. **One 1° cell = one file = one id.** **[built]** Cells align with the Copernicus tiles and are named by their
   south-west corner. The phone stores regions by id, so a second file with the same id replaces the first
   (`src/main.ts` 308–314). So a cell is built once, from every source that covers it, whatever states it touches
   (section 12).
4. **Seamless edges by construction.** **[built]** Neighbouring files share:
   - their edge DEM posts;
   - the exact vertices of every road crossing the edge;
   - sea pieces that meet exactly on the edge line;
   - lake labels, which are worked out across the edge.

   Contours, routes, coast and labels continue across files without stitching at run time (section 11).
5. **One codec, two sides.** **[built]** The encoder imports the app's own TypeScript codecs (`src/shared/*`), so
   the encoder and decoder cannot drift. Every file is decoded again straight after encoding (the self-check) before
   it is written to the release.
6. **A damaged file fails loudly and early.** **[built]** The magic, trailer, CRC-32 and total length are checked
   when a file is picked, before anything is stored. The message is one a walker understands ("the download was
   probably cut short").
7. **Old apps keep working.** **[built]** The format version is checked (`format: 1`).
   - New facts travel as optional header fields that old apps ignore (`ChunkRef.salt`, `ChunkRef.dry`, `vec.sea`).
   - A change to the coded symbols needs a new format version, and a new app first.
8. **Licences travel with the data.** **[built]** The credit texts (`src/shared/credits.ts`) are embedded in the
   region files: the national ones in every file, and a state source's in each file built from it. They are also
   shown in the app menu, the README and the release notes. Region files are a derived
   database of OSM and are released under the ODbL.
9. **Evidence before change.** Every rule change is measured on real data and reported with numbers (features, km,
   ha, bytes, before and after). Screenshots are added where a person has to judge.
   - Fixes are made when the owner asks for them; otherwise they are proposed and wait.
   - Pushes carry `[skip ci]`, and builds are dispatched by hand (section 9.4).
10. **Inputs are live; the build records them.** OSM is a daily extract and the state hydrography is a live
    service, so a rebuild is never byte-identical to the last one.
    - Each file records its sources and dates (`meta.sources`).
    - The toolchain is pinned (`pipeline/requirements.txt`, `package-lock.json`, Node 22, Python 3.12).

Building many states adds three more sets of rules. The publishing rules for a shared release are in section 9.4.
The rules that let cells fit without rebuilding their neighbours are in section 11. The method for cells that two
states share is in section 12.

---

## 3. Architecture at a glance

```
 Copernicus S3 ──► prepare_dem.py ──► work/<ID>/<ID>.f32 ─────────────────────────┐
 OSM Australia ──► osmium extract ──► work/<ID>/<ID>.osm.pbf ──┐                  │
 Vicmap WFS ─────► fetch_vicmap.py ─► work/<ID>/<ID>_vicmap_hy_*.geojson ─► prepare_vectors.py ─► <ID>_vectors.json
 catalogue.json ─► build_region.py ─► work/<ID>/<ID>_meta.json          published neighbours ─► edge_match.ts ─┤
                                                                                                            ▼
                                       encode_region.ts (app codecs + self-check) ─► dist-regions/<file>.topo
                                                                                                            │
     region_index.mjs ─► regions-index.json ─► release regions-v1 (assets overwritten) ◄────────────────────┘
                                                      │
              App workflow pages job ─► download page (lists each file, size, build date) ─► phone: file picker
              ─► verified in a worker ─► stored by id ─► tile workers decode DEM blocks and vector chunks on demand
```

| Stage | Code | Typical time per cell | Notes |
|---|---|---|---|
| DEM | `pipeline/prepare_dem.py` | seconds (tiles cached) | 4 tiles: the cell and its S, E, SE neighbours |
| OSM cut | `osmium extract` | about a minute | from the 1 GB Australia extract |
| Hydro | `pipeline/hydro_vicmap.py` (`fetch_vicmap.py`) **[VIC]** | seconds to minutes | live WFS; blocks the build when down |
| Vectors | `pipeline/prepare_vectors.py` | minutes in the cities | link searches and lake geometry dominate |
| Edge matching | `pipeline/edge_match.ts` **[step 2]** | 4 s (`S39E144`, 3 neighbours, 29 Dec 2026) | only with `--neighbours` |
| Encode | `pipeline/encode_region.ts` | seconds to a minute | includes the decode self-check |
| One cell, locally | `pipeline/build_region.py` | 1 min 26 s (`S39E144`, 23 Dec 2026, extract already on disk) | – |
| One cell in CI | `.github/workflows/regions.yml` | 5 min 40 s end to end (run 51309319125, `S39E144`, 23 Dec 2026) | tests, OSM download, build, publish |
| All 40 cells in CI | `.github/workflows/regions.yml` | 55 min (run 47512525944, 5 Dec 2026) | one job, timeout 300 min |

---

## 4. The grid and the region catalogue

**Cells.** **[built]** A cell is 1° × 1°, named by its south-west corner like the Copernicus tiles.

- For example, `S38E145` covers 38°S–37°S and 145°E–146°E.
- Its DEM is the full 1″ grid: 3601 × 3601 posts, including the closing row and column shared with the
  neighbours to the south and east.
- A cell is about 88 km × 111 km at Victoria's latitudes. The width grows towards the equator: about 105 km at
  19°S and 109 km at 11°S.

**The catalogue.** **[step 2]** One national file, `src/shared/catalogue.json`, keyed by cell id (12.4):

```json
"states": [{ "code": "VIC", "name": "Victoria", "prefix": "vic", "hydro": "vicmap", "built": true, "credit": "…" }, …],
"cells":  [{ "id": "S39E144", "name": "Geelong, Surf Coast & Bellarine", "file": "vic_S39E144.topo",
             "builtBy": "VIC", "land": { "VIC": 2417 } }, …]
```

- **The rule:** every cell holding at least `shareMinKm2` (15 km²) of a state's land is listed. A state with less
  than that in a cell does not share it (the sliver rule, 12.2). The land is measured on the official boundary (12.2)
  in every cell with New South Wales land, and still on the Natural Earth 1:10m state outlines in Victoria's other 25
  cells (`landSource`). The catalogue has 123 cells: Victoria's 40, all built, and 83 of New South Wales, listed on
  29 Dec 2026, 73 of them built on 30 Dec 2026 and the last 10 on 2 Jan 2027. New South Wales has 97 in all, because it
  shares 14 of Victoria's.
- `name` is written by hand from local landmarks: towns, parks, ranges. The longest today is 37 characters.
- `land` is each state's land area in the cell, in km². The 40 Victorian cells list the other state's land too
  (`docs/states/VIC.md` section 5), for example `S36E146`: VIC 52, NSW 10,014.
- `file` is the file name; `builtBy` is the state session that built the cell (`null` until it is built).
- `include` (optional) names states that share the cell whatever their land: the owner's exceptions to the rule.
  The only one is Lord Howe Island (`S32E159`, 16 km² of NSW), by the owner's decision of 29 Dec 2026.
- `heights` (optional) names the source of the cell's terrain where that is not Copernicus. The script is
  `pipeline/heights_<source>.py` (6.2). Only Lord Howe Island has it, by the owner's decision of 30 Dec 2026.
- A state or territory with land in a listed cell needs a state entry, even if it has no water source yet (`hydro: null`):
  South Australia, Queensland, the ACT and Jervis Bay Territory today.
- `states[].hydro` names the state's hydro adapter (13.4); `built` makes the app and the page show the state.
- `sample: "S38E145"` is the cell the done-checks load.
- The state outlines for the highlight on the globe are in `src/shared/outlines.ts`, one per state code (13.3).
- `python pipeline/catalogue.py check` (also a unit test) checks it: ids, file names, prefixes, land, adapters.

Who reads the catalogue:

| Reader | What for |
|---|---|
| `pipeline/catalogue.py` | the Python reader: `ids`, `neighbours`, `file`, `check`; the sliver rule (`states_in`) and the sources of a cell (`hydro_sources`) |
| `pipeline/build_region.py` | the cell's name, file name and water sources, whether it needs a zones file, and where its terrain comes from |
| `.github/workflows/regions.yml` | the cells behind `regions: all` or a state code, and their published neighbours |
| `src/shared/catalogue.ts` → `src/main.ts` | the cell grid and the state outlines on the globe, the "not loaded yet" sheet, flying to a cell, the welcome line |
| `pipeline/encode_region.ts` | which state credits a file carries (12.2, rule 6) |
| `scripts/build-pages.mjs` | the download page's title, its sample file and the state credits |

---

## 5. Assets: sources, licences, downloads, caches

| Asset | Where from | How | Licence / credit | Failure mode and fallback |
|---|---|---|---|---|
| Copernicus DEM GLO-30 | `https://copernicus-dem-30m.s3.amazonaws.com` (public COGs) | `prepare_dem.py`: the tile plus its S, E and SE neighbours; 5 tries, backoff 2–32 s; cached in `work/cop` | Copernicus WorldDEM-30 credit (verbatim in `credits.ts`); heights on the EGM2008 geoid | 403/404 means no tile (open ocean): a missing neighbour repeats the cell's own edge row or column; a cell without its own tile is refused ("all ocean") |
| OpenStreetMap | Geofabrik `australia-latest.osm.pbf`; mirror `download.openstreetmap.fr/extracts/oceania/australia-latest.osm.pbf` | CI: 3 rounds of Geofabrik then the mirror; a stall (< 256 kB/s for 3 min) or 40 min ends an attempt. Per cell: `osmium extract -b W-0.05,S-0.05,E+0.05,N+0.05 --strategy complete_ways` | ODbL 1.0, "© OpenStreetMap contributors"; region files are a derived database under the ODbL | both mirrors down: the build stops with an error. On 23 Dec 2026 Geofabrik served 984,478,734 bytes (data of 22 Dec, 21:21 UTC) and the mirror 1,086,195,370 bytes (23 Dec, 01:11 UTC); `S39E144` built from either had identical sections |
| State hydrography **[VIC]** | one source per state, described in its state file. Victoria: Vicmap Hydro from the DataVic WFS | the state's adapter (`hydro_vicmap.py`, which runs `fetch_vicmap.py`) | the state's credit, with a "Changes:" statement | no cache and no fallback: an outage stops the build (R4) |
| State heights **[NSW]**, for Lord Howe Island alone | NSW Elevation and Depth theme (`portal.spatial.nsw.gov.au`, `NSW_Elevation_and_Depth_Theme_multiCRS/FeatureServer`): layer 0, spot heights, and layer 2, 10 m contours | `heights_nswelevation.py`, with the download code of NSW's water adapter (`hydro_nswhydro.py`) | CC BY 4.0, named in New South Wales's credit | no cache and no fallback: an outage stops the build (R4) |
| Natural Earth | bundled `src/assets/world.json`, built by `scripts/build_world.py` | 110m world; 10m land, state borders and big lakes inside the south-east Australia window `box(136, -44, 154, -31)` | public domain | – |
| WMM2025 | bundled `src/shared/geo/wmm2025.ts` | – | public domain (NOAA NCEI, BGS) | valid to the end of 2029 |

**Dates and provenance.** **[built]**

- `meta.sources` in every file records the Copernicus product (Lord Howe Island: the state's heights, under
  `nswelevation`), the hydro fetch date and the OSM replication timestamp. The timestamp is read with
  `osmium fileinfo -g header.option.osmosis_replication_timestamp`.
- `meta.created` records the build time.
- `regions-index.json` repeats these for each file.
- So two builds from the same data still differ in their header bytes. Compare their sections, not their file
  hashes (section 9.4).

**Caches and scratch.** **[built]** Everything under `work/` is scratch and ignored by git, and so are `*.topo` and
`*.f32`. CI deletes `work/<ID>` after each cell to stay within the runner's disk. The Copernicus cache lives for one
run only.

**Retention.**
- **[built]** Release assets are uploaded with `--clobber`: a rebuilt file replaces the old one.
- **[step 2]** Before it does, the Regions workflow keeps the current file on the archive release
  `regions-archive` (a prerelease, created on 30 Dec 2026; run #59 put its first 35 files there), as
  `<file stem>.<YYYY-MM-DD>.topo` with the date the file was published, for example
  `vic_S39E144.2026-12-23.topo`. A second copy from the same day gets the time as well
  (`vic_S39E144.2026-12-23-103301.topo`). A bad build can be rolled back without rebuilding from changed inputs (R5).
- **[step 2]** The golden test's saved inputs are a release asset too: `golden-inputs-v1.tar.xz` on the prerelease
  `golden-v1`, named with its SHA-256 in `pipeline/golden.json` (section 10).

**Hydro snapshot.** **[proposed]** Upload each cell's raw hydro GeoJSON next to the file, or as a CI artifact.
A rebuild could then reuse it when the service is down and the change being shipped does not concern hydro. Today
every rebuild needs the live service.

**DEM version.** **[proposed]** `meta.sources.copernicus` names the product ("Copernicus DEM GLO-30 (public COG
tiles, AWS open data)") but no version.
- Edge posts come from the neighbouring tiles. If the bucket's product changes between two builds, two neighbours
  could hold different edge posts.
- So record each tile's ETag or checksum in `meta.sources`.
- Then, when a cell is built next to published ones, compare the shared edge posts (section 11.3).

---

## 6. The pipeline, stage by stage

### 6.1 Driver: `pipeline/build_region.py`

`python pipeline/build_region.py --id S39E144 --osm australia-latest.osm.pbf [--osm-date …] [--work work] [--out dist-regions] [--neighbours DIR]`

0. **Plan** **[step 2]**: the cell's name, file name and water sources come from the catalogue. The sources are
   the states that share the cell (≥ 15 km²) and have a hydro adapter. With two or more, the zones file
   `pipeline/zones/<ID>.geojson` must exist, or the build stops (12.2).
1. DEM → `work/<ID>/<ID>.f32`. A cell with `heights` in the catalogue gets it after step 4 instead, because the sea in
   its vectors is the coast of its terrain (6.2).
2. Hydro → `work/<ID>/<ID>_<source>_*` through each source's adapter (13.4). Vicmap's bbox is ±0.005°, so
   features crossing the edge are clipped exactly at it.
3. OSM → `work/<ID>/<ID>.osm.pbf`, with a bbox of ±0.05° and `complete_ways`. Without `osmium` on the PATH the whole
   national file is read; that works but is much slower.
4. `prepare_vectors.py --hydro <source>=<prefix> … [--zones FILE]` → `work/<ID>/<ID>_vectors.json`.
5. **Edge matching** **[step 2]**, with `--neighbours`: `edge_match.ts` fits the vectors to the published
   neighbours in that folder → `<ID>_matched.json` and the report `<ID>_edges.json` (11.3). It stops the build when
   the terrain disagrees.
6. Meta → `work/<ID>/<ID>_meta.json`: id, name from the catalogue, bounds, grid, sources (one entry per water
   source, from its adapter's `source_note`).
7. `encode_region.ts` → `dist-regions/<file>` (the catalogue's name, e.g. `vic_<ID>.topo`), and one JSON line
   `{id, file, bytes}`.

### 6.2 DEM brick: `pipeline/prepare_dem.py` **[built]**

- Tile name: `Copernicus_DSM_COG_10_{S|N}{lat:02d}_00_{E|W}{lon:03d}_00_DEM`.
- Each tile must be 3600 × 3600 with 1/3600° pixels. That holds below 50° latitude, so for all of Australia.
- The grid is the tile plus three things from its neighbours: the first row of the tile to the south, the first
  column of the tile to the east, and the corner post of the south-east tile.
- A missing neighbour (ocean) repeats the cell's own last row or column.
- Non-finite samples become 0 m, with a warning.

**A state's own heights instead: `pipeline/heights_nswelevation.py`** **[NSW]**. The owner agreed to this on 30 Dec
2026, for Lord Howe Island (`S32E159`) alone. Copernicus has its highest mountain, Mount Gower (875 m), at 113 m.

- **What it reads:** the state's 10 m contours and spot heights, and the coast that the map draws (0 m).
- **What it makes:** the same 3601 × 3601 grid. The points are joined into triangles, and each post on land gets the
  height of its triangle. The post nearest to a summit gets the summit's spot height. The sea is 0 m, and no land is
  below it.
- **When a cell may use it:** only with sea along all four edges. Where two cells meet on land, both must read the same
  Copernicus tiles (11.1). The script stops the build if land touches an edge.
- The checks and the numbers are in `docs/states/NSW.md` section 4.13.

### 6.3 OSM brick: roads, paths, POIs, coastline, OSM water **[built]**

**Ways kept** (`classify_way`): `highway=*`, mapped to 13 classes (motorway … steps). These are left off:

- sidewalks, crossings, traffic islands and access aisles (`footway=*`);
- driveways, parking aisles and drive-throughs (`service=*`);
- areas and indoor ways;
- service roads with `access=private` or `access=no` and no foot permission.

**Attributes:**

- **Flags:**
  - bridge, tunnel, ford;
  - unpaved: from the surface list, or a track without a surface;
  - no-foot: a motorway, `foot=no|private|use_sidepath`, or `access=no` without a foot permission;
  - private: `access=private|customers|permit` without a foot permission.
- **SAC scale** 1–6, kept for tracks, paths, footways, cycleways, bridleways and steps.
- **Name:** `name`, else `ref`.

**Region edges** (`cut_runs`): each way is cut to the runs of nodes inside the cell, plus one outside neighbour on
each side. So a way crossing the edge ends at the same outside node in both files.

**Links** are car-park aisles, driveways, sidewalks, crossings and pedestrian areas. They are left off the map,
except:

- **`bridge_links`:** the shortest pieces that join walking networks which would otherwise be separate.
  - A piece may be up to 500 m from a network, so a join is at most 1 km.
  - Pieces are accepted shortest first, while they still join two networks (Kruskal).
- **`shortcut_links`:** pieces of up to 500 m whose two ends are otherwise more than 1 km further apart on foot.
  Driveways never count.
- **`edge_links`:** any link piece that reaches the cell edge is left out on both sides. The two files could
  judge it differently and leave a stub at the edge.

**Graph** (`build_graph`):

1. Ways are cut at junctions into edges.
2. Each edge is simplified (Douglas-Peucker 2 m) and quantised to the 2e-5° grid (`COORD_SCALE` 50000).
3. Edges are merged through degree-2 nodes with equal attributes into chains.

Topology is carried by exact coordinate equality:

- Distinct OSM nodes never share a grid point. On a collision, the later node moves to the nearest free point.
- The nodes either side of the cell edge are kept as vertices. They claim their grid points first, in node-id
  order, so both files place them alike.
- A node only this file has is never nudged out of the cell.

**POIs:**

- **Types:** peak, saddle, cave entrance, alpine or wilderness hut, shelter (not public transport), camp site,
  drinking water, viewpoint, toilets.
- **Sources:** nodes, and closed ways placed at the mean of their nodes.
- **Elevation:** `ele` is read from nodes when it is a number (a trailing "m" is allowed). Areas carry none.
- **Which file:** a point is kept when it lies inside the cell (W ≤ lon ≤ E, S ≤ lat ≤ N). A point exactly on an
  edge line goes to both files.

**Sea** (`sea_polygon`, `sea_areas`):

1. The cell is cut along the `natural=coastline` ways into faces.
2. Every coastline segment votes, by its length: "sea" for the face 1 cm to its right, and "land" for the face
   1 cm to its left (OSM draws land on the left).
3. The sea faces are simplified (3 m) without moving any vertex on the cell edge, split along the 8 × 8 chunk grid
   and quantised. Pieces under 1 m² are dropped.

A cell with no coastline is all land. The file is marked `vec.sea: true`: its class-1 areas are the sea, and the
rest of the cell is land.

**OSM water** (`load_osm_water`):

- **Salt water:** `landuse=salt_pond`, or `salt=yes` on water or a wetland. It is used to mark hydro lakes salt.
- **Lakes:** `natural=water` that is not a river kind (river, canal, stream, ditch, drain, rapids), and is not
  intermittent or seasonal.
- **Salt ponds.** Both lakes and salt ponds can fill gaps in the state hydrography (6.4).
- **Rivers and canals:** the other `natural=water` that is there all year. They are used only to close strips at the
  sea (6.4).

### 6.4 Hydro brick: adapters and the generic rules **[step 2]**

The hydro brick turns a state's water lines, water areas and water points into the generic vectors. It is split
in two (13.4):

- **the adapter**, one per source: `pipeline/hydro_<source>.py`. It fetches the source's raw files for a cell and
  maps them into the fixed classes (Victoria: `hydro_vicmap.py`, `docs/states/VIC.md` section 3);
- **the generic rules** below, in `pipeline/hydro.py` (`load_hydro`), which every state keeps. In a cell shared by
  two built states, each source is first cut to its state's zone (12.2).

With one source and no zones, `load_hydro` gives the same result, byte for byte, as Victoria's loader before the
split (the golden test, section 10).

| Rule | What it does |
|---|---|
| Classes | Four water line classes (0 river, 1 stream, 2 channel, 3 connector), hierarchy 0–2, and four water area classes (0 lake, 1 sea, 2 river area, 3 wetland). Area class 1 is the sea and only the sea (7.3). |
| Areas | Clipped to the cell rectangle (`intersection(rect)`), or to the source's zone in a shared cell; pieces under 150 m² dropped; simplified with the source's `AREA_TOL_M`, 3 m for Vicmap (Douglas-Peucker, which drops vertices and never moves them); quantised. |
| Salt | A lake is salt where the source types it so, or where OSM salt water covers at least half of it. OSM does not turn a lake salt that its own source calls perennial (since 29 Dec 2026, for New South Wales's coastal lakes; Vicmap's adapter gives no such fact, so Victoria is unchanged). |
| Dry | A lake or a river area its source calls mainly dry is marked dry (since 29 Dec 2026). It is drawn sand, and a lake has "(dry)" after its name. A lake that is also salt carries both marks and looks salt. Wetlands are not marked: New South Wales's dry swamps come as mainly dry river areas, because those lie under the creeks (`docs/states/NSW.md` 4.9). |
| Lakes the hydro leaves out (`osm_only_lakes`) | An OSM lake of 1 ha or more is added, with its OSM name, when hydro water covers less than a fifth of it and hydro flood flats no more than 30 %. What the coastline makes sea is cut off. Bigger lakes go first, and each counts as cover for the rest. Salt ponds are added the same way, as salt pans, from 150 m² up, whatever flats lie under them. |
| Strips at the sea (`stretch_to_sea`) | The sea ends where OSM draws its coastline across a harbour or a river mouth, and a state's water can end short of that line. Where OSM has water between the two, the state's lake or river area is stretched to the sea. A strip is closed when it is at least 6 m wide and 150 m², lies within 1 km of the sea, and touches both waters (within 3 m). It joins the water it lies against the most, or else the nearest. In a shared cell only what lies in the source's zone counts. It is used only for a source whose adapter asks for it (`join_sea`, 13.4): New South Wales, since 30 Dec 2026. Vicmap's adapter does not, so Victoria is unchanged. |
| Lines | Merged by class, name and hierarchy, per source; clipped to the cell rectangle (or the source's zone); simplified with the source's tolerance (`LINE_TOL_M`: 4 m for a 1:25 000 source); quantised. A named line loses its name where it runs more than 10 m inside a lake, so no river name floats on a lake. |
| Points | Waterfalls, rapids and springs become POI types 10, 11 and 12 when they lie in the cell (and, in a shared cell, in the source's zone). |

### 6.5 The vectors JSON: the key interface **[built]**

`prepare_vectors.py` writes one compact JSON per cell, and the encoder reads nothing else about the map. A new state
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

- `x, y` are integers on the 2e-5° grid (`round(lon * 50000)`). Roads and areas are already simplified and
  quantised.
- `roads[].p` chains share exact coordinates at junctions and at edge crossings (6.3).
- `waterAreas[].r`: the outer ring first, then the holes. Rings are not closed (the first point is not repeated).
  `"s": 1` marks salt, `"d": 1` a mainly dry lake or river area.
- Class 1 in `waterAreas` is the sea, and only the sea.

The vectors JSON holds no build time, so two builds from the same inputs can be compared byte for byte. This is the
basis of the proposed golden test (section 10).

### 6.6 Encoder: `pipeline/encode_region.ts` **[built]**

- **DEM:** `encodeDem` in 240 × 240 blocks (TGD1, section 7.2), heights in 0.25 m units.
- **Vectors:**
  - every feature goes to one of 8 × 8 chunks, by the centre of its bounding box;
  - the name table is built in order of first use, chunk by chunk (good delta coding);
  - the result is deflated at level 9.
- **Salt and dry areas:** the indices of the salt areas among each chunk's areas go to `ChunkRef.salt`, and those of
  the mainly dry lakes and river areas to `ChunkRef.dry`. Areas keep their order within a chunk.
- **Container:** `writeRegion` (section 7.1), with credits from `credits.ts` and sources from the meta JSON. A
  state source's credit (an `id` that is some state's `hydro` in the catalogue) goes only into the files whose
  `meta.sources` name it; the others go into every file.
- **Self-check:** before the file counts as built, every DEM block and every chunk is decoded.
  - DEM: every 7th post is compared, and the check fails above 1 m.
  - Chunks: the feature counts must match.

### 6.7 Index: `pipeline/region_index.mjs` **[built]**

`node pipeline/region_index.mjs <dir>` reads each `.topo` header and writes:

```
{updated, regions: [{id, name, file, bytes, sha256, created, counts, demMaxErrorM, sources}]}
```

`--merge old new` keeps every old entry and replaces those whose id the new index has. The result is sorted by id.
CI merges each run's index into the release's.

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

The `meta` object holds:

- `format` (1), `id`, `name`, `bounds` [W, S, E, N], `created`, `sources`, `credits[]`;
- `dem`: north, west, dLat, dLon, unit, min/max elevation, codec params, block offsets, max error;
- `vec`: scale, chunksX/Y, `chunks[]` (offset, length, extent, feature counts and optional `salt[]` and `dry[]`),
  `nameCount`, `counts`, and optional `sea`;
- `sections`.

### 7.2 Codecs **[built]**

**TGD1 terrain** (`src/shared/demcodec.ts`):

- an 8-neighbour least-squares predictor, fitted per region;
- residuals quantised with a step chosen from the local slope: 0.5 m on ground flatter than 1:6, 1 m up to 1:3,
  and 2 m steeper, so a contour line moves at most 3 m;
- closed-loop encoding, an adaptive binary range coder, and independent 240 × 240 blocks;
- decoded heights are Int16 in 0.25 m units (±8191 m).

**TGV1 vectors** (`src/shared/vectorcodec.ts`):

- integer coordinates on the 2e-5° grid (rounding ≤ 1.1 m);
- delta coding with a half-step prediction and adaptive Exp-Golomb contexts;
- names move-to-front coded per section;
- road topology implicit in shared coordinates.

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
| Salt, mainly dry | header lists per chunk | – | open (header) |

A new state's hydro classes must map into the four line classes and the four area classes. A fifth class means a
new format version, and an app that reads it, before any file uses it.

### 7.4 Compatibility rules **[built]**

- Apps refuse any `format` other than 1, with "needs a newer version of the app".
- Optional header fields are the way to add facts. There are three precedents:
  - `ChunkRef.salt`;
  - `ChunkRef.dry` (an app older than 29 Dec 2026 draws those areas as blue water);
  - `vec.sea`, which also changed the meaning of area class 1 from pondage to sea only, in files that set it.
- The app reads `meta.id` from inside the file. The file name is only a convention.

### 7.5 Size profile (release as of 23 Dec 2026) **[built]**

- 40 files, 157.7 MB in all (157,703,360 bytes).
- The smallest is `S39E140` (136 kB) and the largest `S38E145` (8.0 MB); the median is 3.77 MB.
- Terrain dominates away from the cities:
  - `S39E144` is 980 kB of terrain, 613 kB of vectors and 52 kB of names, 1.66 MB in all.
  - The South Australian border strip `S37E140` is 3.84 MB, 93 % of it terrain.

---

## 8. The app contract: what the phone does with a file

- **Import** **[built]:**
  - Add region opens the Android file picker.
  - The file is verified in a worker (container and CRC) before it is stored.
  - It is stored under its `meta.id`, replacing any file with the same id.
- **Reading** (`src/worker/region.ts`) **[built]:**
  - DEM blocks are decoded on demand, with an LRU of 72 blocks.
  - Vector chunks are decoded on demand, with an LRU of 40.
  - 1/4 and 1/8 overviews are built in the background for low zooms.
- **Tiles** (`src/worker/tiles.ts`, `src/map/style.ts`) **[built]:**

| Source | Zooms | Notes |
|---|---|---|
| terrain (terrarium) | 5–12 | full grid from 11, 1/4 at 10, 1/8 below; **0 m outside loaded regions** |
| slope | 10–14 | central differences, ellipsoidal spacing, shaded 15° to ≥ 40° |
| contours | 10–15 | marching squares on the phone; 10 m from 14 … 200 m at 10 |
| vectors | 6–14 (enlarged beyond) | roads by class from zoom 6 (motorway) to 13 (service, steps); waterways from 7 to 12 by class and hierarchy; road names from 13, waterway names from 12 |

- **Points** **[built]:**
  - Peaks and huts show from zoom 11, camps and waterfalls from 12, and the rest from 13 (rapids from 14).
  - Toilets and drinking fountains are thinned where they crowd: one per 256/128/85 px cell at zooms 13/14/15
    (fountains 128/128/85), and all from 16. An isolated one always shows from 13.
  - The metres those cells mean scale with the cosine of the latitude.
- **Lake labels** **[built]:**
  - Named lakes and wetlands are labelled from the zoom at which they cover 3000 px² (55 × 55), never before 8.
  - There is one label per water body, at its pole of inaccessibility.
  - Pieces with the same name within 2 km share one label, also across a region edge.
  - Salt ones say "(salt)", unless the name already does ("Salt Lake"). Mainly dry ones say "(dry)", unless the name
    has the word "dry" ("Dry Lake").
- **Sea** **[built]:**
  - From zoom 8, a file with `vec.sea` paints land under its whole cell and its own sea on top.
  - Below zoom 8, and outside loaded regions, the bundled Natural Earth coast is drawn: 1:10M in south-east
    Australia, 1:110M elsewhere.
- **Catalogue use** **[step 2]** (`src/shared/catalogue.ts`):
  - the grid of built cells and the outlines of built states on the globe (`src/main.ts` 219–224);
  - the "not loaded yet" sheet, which names the cell's file from the catalogue (379);
  - the welcome line, which names the built states (802);
  - flying to a cell (`flyToRegion`, 338–341).
- **Files outside the catalogue** **[built]:** a valid file whose id is not a built cell still loads. It is drawn,
  outlined on the globe from its own bounds and name (`src/main.ts` 231–235), and flown to from its own bounds.
- **The default view** `[140, -40, 150, -33]` (`src/map/style.ts` 37) applies only before any region is loaded.
- **State-neutral calculations** **[built]:**
  - geodesics (Karney);
  - MGA2020 grid references, by the general UTM zone rule (zones 49–56 all work);
  - GDA2020 plate motion and WMM2025;
  - Tobler walking times;
  - A* routes across files, through their shared edge vertices.

---

## 9. Region workflows: local, CI, publishing

### 9.1 Build one cell locally **[built]**

```sh
npm ci
python3.12 -m venv .venv && .venv/bin/pip install -r pipeline/requirements.txt
sudo apt-get install -y osmium-tool           # optional, much faster OSM cut
curl -L --create-dirs -o work/australia-latest.osm.pbf https://download.openstreetmap.fr/extracts/oceania/australia-latest.osm.pbf
#   (or https://download.geofabrik.de/australia-oceania/australia-latest.osm.pbf; Geofabrik connections have been
#    reset through some proxies while the mirror worked)
.venv/bin/python pipeline/build_region.py --id S39E144 --osm work/australia-latest.osm.pbf --out dist-regions
.venv/bin/python -m unittest discover -s pipeline -p 'test_*.py' -v
```

### 9.2 The Regions workflow (`.github/workflows/regions.yml`) **[built]**

**Trigger** **[step 2]**: only `workflow_dispatch`, with two inputs:
- `regions`: cell ids separated by spaces; or a state code (`VIC`: every cell that state built) or `all` (every
  built cell), which also need
- `confirm_many` ticked. Without it the run stops before it builds anything.

There is no push trigger any more (rule 1 of 9.4). Pushes still carry `[skip ci]`, because a push starts an App run.

**Steps:**
1. Install `osmium-tool`, the pinned Python packages and `npm ci`.
2. Run the pipeline unit tests.
3. Which regions: `python pipeline/catalogue.py ids …`, and their published neighbours outside the run
   (`catalogue.py neighbours`).
4. **The golden test** **[step 2]** (section 10). A change to shared code that changes Victoria's files stops here.
5. Download OSM: Geofabrik, then the mirror, with stall and time limits.
6. Download the published neighbours.
7. Build each cell with `--neighbours`: each is fitted to the published neighbours, and to the cells built before
   it in the same run (11.3). `work/<ID>` is deleted after each one; the edge reports are kept.
8. Write the index.
9. **Keep the files this run replaces** **[step 2]** on the archive release (section 5, Retention).
10. Publish to release `regions-v1`, titled "Australia regions" (12.4). On first use a release is created, with its
    tag on a standalone commit that holds only the release notes, because the workflow token may not tag a commit
    containing workflow files.
11. Upload the files with `--clobber`; download the release's index, merge the run's index into it, upload it again.
12. **Publish check** **[step 2]** (9.4 step 5): each file downloaded back equals the file built and its index
    entry; every other index entry is unchanged.
13. Upload the run's index and edge reports as the artifact `regions`.

**Concurrency** **[step 2]**: one group for the repository, `regions-publish`.
- A run waits while another publishes, whatever its branch. So two runs can no longer publish at once and undo
  each other's index entries (rule 2 of 9.4).
- GitHub keeps one waiting run per group: a third dispatch replaces the waiting one, which is cancelled before it
  builds or publishes anything.

**Timings:**
- all 40 cells: 55 min (5 Dec 2026);
- one cell: 5 min 40 s (23 Dec 2026); two cells: 4 min 35 s (30 Dec 2026);
- the 55 runs of 9 Nov to 23 Dec 2026 took from 2.4 to 79.0 minutes each, 13.3 hours in all.

### 9.3 The App workflow (`.github/workflows/app.yml`) **[built]**

- It runs on every push and by hand. A newer run on the same branch cancels the older one.
- **`build`:**
  - version `0.1.<run number>`;
  - typecheck, unit tests, web build and the no-network checks;
  - the APK (debug, signed with the committed test key) and the INTERNET permission check.
- **`donecheck-browser` and `donecheck-android`:** the Android check runs an emulator in airplane mode, with the
  real file picker, GPS and a reboot. Both load `SAMPLE_REGION` from the release, waiting up to 75 minutes while a
  Regions run builds it.
- **`pages`:** rebuilds the download page from the release's `regions-index.json` (each file, its size and its
  build date). It keeps the newest 8 APKs and 3 done-check reports, and pushes `gh-pages`.
- **`deploy-pages`:** deploys the page (Settings → Pages → Source must be "GitHub Actions"), then waits until
  `builds.json` shows the new version.
- **The page dates each APK with the time the pages job runs.** `scripts/build-pages.mjs` writes
  `date: new Date()` and replaces any entry of the same version. Re-running an old run's pages job would therefore
  list the old APK with a new date. To refresh the page, dispatch the App workflow.
- **The APK and the page come from the branch the run is dispatched on.** Dispatch it from the default branch, or
  from a state branch only after merging the default branch into it.

### 9.4 Publishing rules (how this project ships)

Every state session publishes to the same release. So publishing follows four rules. Step 2 of the state sequence
(13.1) built them into the Regions workflow **[step 2]**. What a workflow cannot know, the owner's agreement, is
still kept by hand **[by hand]**, as `CLAUDE.md` says.

| # | Rule | Kept by the workflow **[step 2]** | Kept by hand |
|---|---|---|---|
| 1 | A published file is replaced only when a run names it on purpose, after the owner agreed, and the file it replaces is kept first. | no push trigger; a state code or `all` only with `confirm_many` ticked; each file it replaces is kept on the archive release `regions-archive` before the overwrite | dispatching only the ids the owner agreed for those exact cells (`all` only on the owner's word) |
| 2 | One publish at a time, across all branches. | one concurrency group for the repository, `regions-publish` | – |
| 3 | A state session changes only its own parts (13.2). A change to shared code needs proof that Victoria comes out identical, plus the owner's approval. | the golden test, before anything is built | the golden test on every pull request that touches `pipeline/**` (workflow Golden, started by hand, see below); the owner's review of the pull request |
| 4 | One national release, one index, one download page. | release `regions-v1`, titled "Australia regions" since 30 Dec 2026; one `regions-index.json`; the page and the app's grid read the national catalogue (12.4) | – |

The golden test reads its saved inputs from the prerelease `golden-v1` (section 10). If that release or its asset
is missing, the golden step fails, and with it every Regions run.

**On a pull request the golden test has to be started by hand.** GitHub starts no workflow for a pull request whose
newest commit says `[skip ci]`, and all our commits do (seen on pull request #1, 30 Dec 2026). So dispatch the Golden
workflow on its branch, after the last push. It publishes nothing.

How to ship a change to published cells:

1. Every push carries `[skip ci]` in the commit subject. A push no longer builds anything, but any push without it
   starts an App run and a new version number.
2. Agree the cells with the owner. Find them by measuring the released files (rule 3 of 11.2).
3. Dispatch the Regions workflow for exactly those cells, in one run so they share one OSM extract:
   `gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/regions.yml/dispatches -f ref=<branch> -f 'inputs[regions]=S39E144'`
   (a state code or `all` also needs `-F 'inputs[confirm_many]=true'`). A run dispatched while another publishes
   waits for it.
4. Watch the run to the end (`gh api repos/…/actions/runs/<id>`). Read each cell's lines in the build log: Links,
   OSM, Lakes, Sea, hydro counts, Edge, Self-check, and the "kept as" line of each replaced file.
5. The publish check runs in the workflow: each file downloaded back equals the file built and its index entry,
   and every other index entry is unchanged. By hand, compare its sections with the local build's. They are equal
   when both builds read the same data. On 23 Dec 2026 they were equal, although the two OSM extracts came from
   different mirrors. Otherwise compare the content per class. The file hashes always differ, because
   `meta.created` and the source dates differ in every build.
6. Read the edge reports (the run's artifact `regions`): every crossing joined, or listed with its position.
7. Refresh the download page by dispatching the App workflow from the default branch. Do not re-run an old pages
   job (9.3).
8. Report with numbers (section 10).

---

## 10. Quality gates: what "done" means

| Gate | Where | Pass |
|---|---|---|
| Pipeline unit tests | `pipeline/test_*.py` (118 tests). `test_prepare_vectors.py` (54): edge joins, links, nudging, sea, water classes, salt, lakes, salt ponds. `test_hydro.py` (23): the adapter interface, Vicmap's mapping, the salt and dry marks, shared cells, strips at the sea. `test_hydro_nswhydro.py` (17): NSW's mapping, download and cells. `test_heights_nswelevation.py` (11): Lord Howe Island's terrain. `test_zones.py` (13): zones, the catalogue, the sliver rule and its exceptions, the zones-file rule | all pass; CI runs them before any build and on pull requests |
| App unit tests | `tests/unit/*.test.ts` (47 tests: codecs, container, geodesy, MGA2020, WMM2025, contours, Tobler, A*, tiles, style, edge matching) | all pass |
| Encoder self-check | `encode_region.ts` | DEM error ≤ 1 m; every chunk decodes with its counts |
| Edge joins | `npx tsx tools/checks/edge-joins.mts A.topo B.topo` | `NOT joined 0` in both directions, against every built neighbour |
| Sea | `tools/checks/osm_sea.py <extract>` (the sea rule on the OSM extract, at known places per cell) and `tools/checks/sea-points.mts` (the built file) | every known place on the right side |
| Salt and dry lakes | `tools/checks/salt-lakes.mts` | no BAD; named salt lakes labelled; tiles carry them salt; the same for the mainly dry lakes and river areas |
| In-app views and routes | `node tools/checks/region-check.mjs <prefix> <spec>` | views draw contours, roads, water and names; routes plan; **0 external requests** |
| Done-checks | the App workflow | 18 browser checks and 18 Android checks pass |
| Publish check | in every Regions run **[step 2]**, plus the section compare by hand (9.4 step 5) | the downloaded file equals the one built, and its SHA-256 its index entry; the other entries are unchanged; the sections equal the local build's when both read the same data |
| Size | the release itself | reported from the published file, not the local build |
| Content compare **[proposed]** | today a scratch script; to become `tools/checks/compare-regions.mts` | the old and new file compared per class (features, km, ha, bytes), and the changes explained |
| Golden test **[step 2]** | `python pipeline/golden.py`: in every Regions run before the build, and in the Golden workflow, started by hand for a pull request (9.4). Five Victorian cells (`S39E144`, `S36E142`, `S36E146`, `S39E140`, `S37E143`) rebuilt from saved inputs: the OSM cut and the raw Vicmap layers, 47.4 MB as `golden-inputs-v1.tar.xz` on the prerelease `golden-v1` | each `<ID>_vectors.json` has the SHA-256 in `pipeline/golden.json`. `--update` rewrites them, only after the owner agreed to the change in Victoria's files |
| Edge-match report **[step 2]** | `<ID>_edges.json` from every build with `--neighbours` (11.3); in the Regions run's artifact | terrain within each neighbour's DEM error; every crossing joined, or listed with its position |

**Reporting standard** (how results are handed over):

- Numbers come before adjectives: features, km, ha and bytes, before and after, with the file and cell.
- Screenshots are taken at device scale 1 for checks a script reads, and 2 for screenshots a person looks at.
- MapLibre zooms use 512 px tiles: 1° of longitude is about 512 × 2^z / 360 px at zoom z. Plan views with that.
- Comparison overlays (for example OSM outlines in red) are drawn only by the check script, never by the app.
- What was skipped, or could not be checked, is said as plainly as what passed.

---

## 11. Stitching: how cells fit together like Lego bricks

Victoria's 40 cells were built 227 times in 55 Regions runs, 13.3 hours of CI between 9 November and 23 December
2026 (`docs/states/VIC.md` section 7). Two things drove that:

- Most rebuilds came from rules that changed under cells that were already published.
- When a rule at the edge changed, the neighbours had to be rebuilt as well.

The rules below make a cell a brick: built once, it fits its neighbours, whoever builds them and whenever.

### 11.1 What already fits by construction **[built]**

| Content | How the two sides meet | Holds when | What can still differ |
|---|---|---|---|
| Terrain | Each grid carries the closing row and column from the neighbour tiles (6.2), so both files hold the same edge posts. | Both cells read the same Copernicus product. A cell with its state's own heights has sea along all its edges (6.2). | A new product version between two builds (section 5, DEM version). |
| Roads, tracks, paths | A way crossing the edge is kept to its first node outside. The nodes either side are never simplified away, claim their grid points first in node-id order, and are never nudged out of their cell (6.3). So both files hold the same two vertices. | Both OSM extracts have the same nodes there. | OSM edits near the edge between the two builds (R3). |
| Link pieces | A link piece that reaches the edge is left out on both sides (`edge_links`). | always | – |
| Water lines | Clipped exactly at the edge. The cut point is an end point, and the simplification keeps end points. | Both sides use the same source. | Source edits between builds; different sources on either side of a state border (section 12). |
| Water areas | Clipped exactly at the edge, then simplified 3 m without pinning the vertices on the edge. | Both sides use the same source. | Outlines can differ by up to 3 m along the edge (not measured). |
| Sea | The cell is cut along its own edge, and the edge vertices are pinned when simplified (`_dp_ring`). | Both extracts have the same coastline there. | Coastline edits near the edge. |
| Lake labels | The app gives pieces with the same name within 2 km one label, across files. | always (at run time) | – |
| OSM lakes | Each side judges only the part inside its own cell (`osm_only_lakes`). | – | A lake crossing the edge can be added on one side only (not measured). |
| Strips at the sea (6.4) | Each side judges only the part inside its own cell (`stretch_to_sea`). | No strip crosses the edge. On the New South Wales coast none does: the nearest is 91 m away (`S36E150`). | A strip crossing the edge could be closed on one side only. |
| Points | Each point goes to the cell it lies in. | always | A point exactly on an edge line is in both files. |

**Evidence.** `S39E144` was rebuilt on 23 December 2026 from an OSM extract about 18 days newer than its
neighbours' (5 December). `edge-joins.mts` found 0 crossings not joined in 365 checks:

| Neighbour | Crossings joined |
|---|---|
| `S38E144` | 69/69 and 68/68 |
| `S39E143` | 51/51 and 50/50 |
| `S39E145` | 63/63 and 64/64 |

### 11.2 The three Lego rules

1. **Edge rules are frozen.** **[by hand]** The rules in 11.1 are the shape of the studs.
   - Changing one changes every file's edge, so every published cell must be rebuilt.
   - That is the owner's decision.
   - The edge rules live in `cut_runs`, the boundary-node handling in `build_graph`, `edge_links`, `_dp_ring`
     and `prepare_dem.py`, and the clipping in the hydro brick.
2. **New bricks fit old ones, never the reverse ("edge matching").** A new cell is built against its published
   neighbours, and lines its crossings up with theirs.
   - A published cell is never rebuilt to suit a newcomer.
   - A crossing that cannot be matched is reported, not fixed by rebuilding.
   - **[step 2]**: section 11.3. Every Regions run fits its cells to their published neighbours.
   - **[by hand]**: read the edge reports, and report each crossing that is not joined (R7).
3. **A content change rebuilds only the cells that have that content.** **[by hand]**
   - A new rule for salt ponds rebuilds the cells that have salt ponds (`S39E144` in December 2026), not the
     state.
   - Find those cells by measuring the released files, agree the list with the owner, and rebuild them in one run
     from one OSM extract.

### 11.3 Edge matching **[step 2]**

`pipeline/edge_match.ts` (the rules in `pipeline/edgematch.ts`, tests in `tests/unit/edgematch.test.ts`):

```sh
npx tsx pipeline/edge_match.ts --vectors <ID>_vectors.json --dem <ID>.f32 --neighbours <folder of published files> \
    --out <ID>_matched.json --report <ID>_edges.json [--water-tol-m 4] [--road-tol-m 25]
```

- **Input:** the new cell's vectors before encoding and its DEM, plus the published files of its neighbours
  (those in the folder that share an edge with the cell; the others are ignored). `build_region.py --neighbours`
  runs it; the Regions workflow downloads the neighbours outside the run, and adds each cell it builds for the
  cells after it.
- **Terrain:** the new cell's edge posts (raw) are compared with each neighbour's posts (decoded). Both come from
  the same Copernicus tiles, so they must agree within the neighbour's DEM error (`meta.dem.maxErrorM`, at most
  1 m). If they do not, the tiles have changed: the build stops (exit 2) and the report says where.
- **Roads:**
  - A chain that runs out of the cell into a neighbour and shares a vertex with it is joined as built.
  - If it shares none, the neighbour's crossing nearest along the edge, within 25 m (`ROAD_TOL_M`), is found,
    and the new chain's end outside the cell is replaced by the neighbour's two vertices at that crossing, so the
    router joins them.
  - A crossing with no counterpart (a way the neighbour does not have) stays as it is, and is reported; so is a
    neighbour's crossing that nothing in the new cell joins.
- **Water lines:** an end on the shared edge whose next vertex is inside the cell is a crossing. It is joined as
  built when the neighbour's lines touch the edge at the same point, or at a point that pieces of line lying along
  the edge (in either cell) connect it to. Those pieces, a metre or two long, are left where a line runs within a
  grid step of the edge, and are never moved. Otherwise the end moves to the neighbour's nearest crossing when it
  is within the coarsest tolerance of the cell's sources (`LINE_TOL_M`, 4 m for Vicmap), and is reported if not.
- **Report** (`<ID>_edges.json`, and one line per neighbour in the build log): for each neighbour, the terrain's
  largest difference, and the road crossings and water ends joined as built, joined by matching, and not matched,
  with positions. With nothing to change, the output is the input, byte for byte.
- **Acceptance** (29 Dec 2026):
  - On the published Victorian cells (each cell's decoded file against each of its published neighbours, all 64
    shared edges, both directions): **roads: 7,485 of 7,485 crossings joined as built, none changed. Water: 10,189
    of 10,207 ends joined as built; 1 would move 3.6 m** (an unnamed stream in `S37E148` that meets the edge two
    grid steps from the Buchan River's crossing into `S38E148`); **17 have no counterpart within 4 m** and are
    reported, as are 17 of the neighbours'. `S39E144`'s vectors JSON from its 23 Dec build, against its three
    published neighbours: 0 changes, the output identical to the input.
  - A test cell built from an edited extract (`S39E140`, with two OSM nodes of one crossing into `S39E141` moved
    8 m, one way crossing into `S38E140` deleted, and two watercourses moved 2.6 m and 26 m): the road crossing was
    joined by matching (`edge-joins.mts`: NOT joined 1 before, 0 after), the deleted way reported from
    `S38E140`'s side, the water end moved 3.5 m, and the one 26 m off reported.

### 11.4 Checking a join **[built]**

| What | How |
|---|---|
| Roads | `edge-joins.mts` against every built neighbour after every build: the crossings, and any not joined, from both sides |
| Terrain | `dem-grid.mts` on both files at points on the shared edge: each file is within its DEM error (≤ 1 m) of the same raw post, so the two may differ by up to that much. On the 64 published edges 108,470 of 230,464 shared posts differ, by at most 1.00 m. `edge_match.ts` compares the raw posts of a new cell with the neighbour's |
| Sea | `sea-points.mts` on both files at known places near the edge |
| Seen in the app | `region-check.mjs`, with views and routes that cross the edge |

---

## 12. Cells shared by two states: the border method

Principle 3 means a cell is one file, built from every source that covers it. Only the water comes from the
states; terrain (Copernicus) and roads, paths, points and sea (OSM) are national. So a state border matters only
for the water.

### 12.1 Where the borders run

A cell is shared when it holds land of two states or territories. Where a border runs along a whole degree it is
a cell edge, no cell is shared, and the neighbours only meet, as in section 11.

New South Wales's borders were measured on the official boundary (12.2) on 29 December 2026. The other rows were measured
on the Natural Earth 1:10m state outlines on 23 December 2026, with km² on an equal-area projection.

| Border | Where it runs | Shared cells |
|---|---|---|
| Victoria / South Australia | a surveyed line about 3 km west of 141°E, from the coast to the Murray | the five Victorian "border strips" `S35E140`–`S39E140`, 91–97 % South Australian land |
| Victoria / New South Wales | the Murray (the border is the top of its southern bank, so the river is in NSW), then a straight line from the river's source to Cape Howe | 15 Victorian cells hold NSW land, 14 of them at least 15 km². Six are mostly NSW. |
| New South Wales / South Australia | close to 141°E, a cell edge: 62 m west of it near Cameron Corner, 268 m east of it at the Murray | two, by a strip of South Australia 129–268 m wide: `S33E141` (18 km²) and `S34E141` (26 km²). `S30E141`–`S32E141` hold less than 15 km² of it. |
| New South Wales / Queensland | 100–130 m north of 29°S (a cell edge) west of Mungindi, then rivers and ranges to Point Danger | seven: `S29E148`–`S29E153` and `S30E151` |
| New South Wales / ACT | inside NSW | `S36E148` (ACT 1,177 km²) and `S36E149` (ACT 1,181 km²). NSW Hydrography also covers the ACT (`docs/states/NSW.md`). |
| New South Wales / Jervis Bay Territory | inside NSW | `S36E150` (67 km²) |
| Victoria / Tasmania | across Bass Strait | none in Natural Earth. Small Tasmanian islands south of Wilsons Promontory (`S40E146`) are to be checked against an official boundary. |
| Whole-degree borders elsewhere | WA at 129°E, NT / SA at 26°S, Queensland / NT at 138°E | not measured. The surveyed line can lie a few hundred metres off the degree, as at 141°E, so measure them on the official boundary |

The details for each state are in its state file:

- Victoria's 20 shared cells, with their land and file sizes: `docs/states/VIC.md` section 5.
- New South Wales's 97 cells: `docs/states/NSW.md` section 2.

### 12.2 The method **[step 2]**

This is the best practice the owner asked for. Step 2 built it; the New South Wales session is the first to use it.

**How it is built:**

- **Zones.** A cell shared by two or more *built* states (each with at least 15 km² there and a hydro adapter) has
  a zones file, `pipeline/zones/<ID>.geojson`: one polygon per state (`properties.state`), which together cover
  the cell with no gap and no overlap. `python pipeline/make_zones.py --id <ID> --boundaries <official.geojson>`
  makes it from an official boundary dataset (rule 1): each state's land is its zone; the rest of the cell (the
  sea, the land of states not built, gaps in the dataset) goes to the nearest built state's land, by Voronoi cells
  of points every 0.001° (about 100 m) along each state's coast and other outer borders. The line between two
  built states is not sampled, so the sea between their coasts is split by distance from the coasts alone.
- **The cut.** `build_region.py` passes the zones file to `prepare_vectors.py --zones`; `load_hydro` cuts each
  source's areas, flats, lines and points to its state's zone (and the cell), and then applies the rules of 6.4 to
  the union. A shared cell without its zones file does not build.
- **One built state.** Without a zones file nothing is cut: the built state's source covers the whole cell, as
  today (rule 2).
- **The sliver rule** is in the catalogue: a state with less than `shareMinKm2` (15 km²) in a cell does not share it,
  unless the cell's `include` list names it (the owner's exceptions: Lord Howe Island).
- **Tried on four real cells** with the Natural Earth outlines (not accurate enough for real zones; only to
  exercise the code): `S38E149` Cape Howe, Victoria 6,674.6 km² (3,784.3 of land and 2,890.3 of sea) and NSW
  3,139.5 km² (2,939.4 and 200.1); `S36E146` 26.3 / 10,040.1; `S37E145` 9,938.1 / 3.6; `S35E141` 8,956.7 / 1,231.3.
  Overlap and gap 0.000000 km² in each.
- **The official boundary dataset** (chosen 29 Dec 2026): Geoscape Administrative Boundaries, State Boundaries, from the
  Digital Atlas of Australia. CC BY 4.0, GDA2020, edition of February 2026, updated every quarter. It covers every state,
  and New South Wales and its neighbours fit each other with no overlap. Where to get it, its credit, and how far it lies
  from other official lines: `docs/states/NSW.md` section 2.1. For Victoria's side, Vicmap Admin (`ad_lga_area_polygon` on the DataVic WFS) is
  another official line to compare with when the first zones are made.

1. **Each state's water is used only inside that state.**
   - Each adapter's output is cut along one accurate state boundary, and the pieces are merged.
   - The boundary must come from an official dataset: the one chosen above.
   - Natural Earth is not accurate enough: it draws the South Australian border on 141°E (10 m east of it), which is up
     to about 260 m off.
2. **Until the neighbour state is built, its side keeps the current coverage.**
   - Whatever the built state's source maps beyond its border stays. For example, the five strips keep Vicmap on
     the South Australian side until South Australia is built.
   - Where no built source maps that side, only OSM lakes are drawn there, and no waterway lines (the pipeline
     takes waterway lines from state hydrography only).
3. **A shared cell is rebuilt once,** by the session of the second state to be built:
   - after its adapter is proven on its pilot cells;
   - with the owner's approval;
   - with the old file kept (rule 1 of 9.4).
4. **A river on the border belongs to the state the boundary gives it to.** The Murray is in NSW, so in shared
   cells the Murray comes from NSW data. Expect thin slivers where the two sources' bank lines differ, and measure
   them on the first shared cell.
5. **OSM lakes are added where the union of the clipped state sources maps no water.** It is the same rule as 6.4,
   over the union.
6. **A shared cell carries every source it uses:** each state's credit in `meta.credits`, the app menu and the
   release notes, and each source's fetch date in `meta.sources`.

Rejected alternatives:

- **Feature-by-feature de-duplication** (matching the same river in two datasets): fragile, because each state
  captures the same river differently.
- **One national hydrography** (Geoscience Australia Surface Hydrology, 1:250 000): consistent across borders, but
  far coarser than the state sources (Vicmap is 1:25 000).

Decided by the owner on 29 Dec 2026, as recommended (`catalogue.states_in` keeps them):

- **Slivers.** A border that runs a few hundred metres off a whole degree leaves a thin strip of one state in its
  neighbour's cells. Cutting it leaves that strip without waterway lines until the neighbour is rebuilt.
  Decided: a cell with less than 15 km² of a state (the catalogue rule) takes its main state's source uncut over
  the whole cell.
- **Cells the second state hardly touches.** For example, `S37E145` holds 4.3 km² of NSW. Decided: such a cell is
  not shared, by the sliver rule, so it is not rebuilt.

### 12.3 What a sliver costs

Building a cell for a sliver of a state costs a whole cell. The five Victorian strips hold 21–333 km² of Victoria
each, and are 14 MB in all. Terrain is 93–97 % of each of the four large strips, and 78 % of the small `S39E140`
(`docs/states/VIC.md` section 5). The rule "≥ 15 km² of
the state's land" keeps them. A national catalogue lists each cell once, so a strip is built once for both
states, not once for each.

### 12.4 Catalogue, file names and release **[step 2]**

1. **One national catalogue keyed by cell id:** `src/shared/catalogue.json` (section 4). Each cell lists:
   - the states it touches, with their land area (`land`, km²; section 4 says on which boundary);
   - its name;
   - its file name;
   - the state session that built it (`builtBy`).

   `regions: all` (or a state code), the app's grid, the "not loaded yet" sheet and the download page all read it.
   A state session adds its cells there, with its state entry (`prefix`, `hydro`, `built`, `credit`).
2. **File names.**
   - Keep `vic_<ID>.topo` for the 40 published Victorian cells, including the shared ones after they are rebuilt,
     so existing links and phones keep working.
   - A new cell takes the prefix of the state that first builds it (`nsw_<ID>.topo`).
   - The app reads `meta.id`, not the file name (7.4).
3. **One release:** `regions-v1`, titled "Australia regions" (the Regions workflow sets the title at each publish).
   One index keyed by id, and one download page.
4. **The app** draws the grid of the built cells and the outlines of the built states (`outlines.ts`) from the
   catalogue. Its welcome line and the page's title name the built states: "Victoria and New South Wales" since
   app 0.1.27 (30 Dec 2026). The default view (the whole globe) names no state.

---

## 13. Building another state: sequence, sessions, adapter kit

### 13.1 The sequence

| Step | Where | What | Status |
|---|---|---|---|
| 1 | this repository | Docs: this core, `docs/states/VIC.md`, the New South Wales starter, `CLAUDE.md` | done, 29 Dec 2026 |
| 2 | this repository, when the owner asks | Code: the publishing rules (9.4), the national catalogue (12.4), the hydro adapter interface with Vicmap as the first adapter (13.4), the border method (12.2), edge matching (11.3) and the golden test (section 10). **Proof:** sample Victorian cells built before and after, from the same saved inputs, give byte-identical vectors JSON. | built, 29 Dec 2026: the 5 golden cells byte-identical. The owner created the release `golden-v1` with the saved inputs the same day; the golden test passes from it (5 of 5 identical, 17 s with the download) |
| 3 | the owner | Starts the New South Wales session, with this repository attached. | done, 29 Dec 2026 |
| 4 | the New South Wales session | Survey → adapter → two pilot cells (one inland, one coastal) → the NSW-only cells → the 14 cells shared with Victoria, once → pull request. Plan: `docs/states/NSW.md` section 6. | survey, adapter and catalogue done, 29 Dec 2026; the two pilot cells published and merged (pull request #1), 30 Dec 2026; the first 20 inland cells published and merged the same day (pull request #2), the next 24 published and merged the same day (pull request #3), 13 more published and merged the same day (pull request #5), 13 on the coast published and merged the same day (pull request #6), and Lord Howe Island, with the state's own heights, published the same day and merged on 2 Jan 2027 (pull request #7); the last 10 cells, with the Queensland border, the ACT and Jervis Bay, published and merged on 2 Jan 2027 (pull request #8). Left: the 14 cells shared with Victoria |
| 5 | one session per state | The same steps, one state at a time. | – |

A state session that finds step 2 not built stops, and asks the owner before it builds any cell (`CLAUDE.md`). Step 2
is built when `pipeline/hydro.py`, `src/shared/catalogue.json` and `pipeline/golden.py` exist on the default branch
and the release `golden-v1` exists.

### 13.2 Sessions, branches and pull requests

- **One repository.** It is attached to every state session.
- **Own branch.** A session works on its own branch, the one its environment assigns. It hands its work back
  through a pull request when the owner asks for one, and the owner approves it.
- **Start from the default branch.** New sessions start from the default branch (today `ccr-b4fed5af-s3mplh`). So
  the default branch must hold the latest docs and code.
- **Region files are not in git.** They live on the release, and every state publishes to the same one (rule 4 of
  9.4).
- **A state session changes only its own parts:**
  - its adapter (`pipeline/hydro_<source>.py` and its fetcher, registered in `pipeline/hydro.py` `ADAPTERS`, with
    unit tests);
  - its state entry and its cells in `src/shared/catalogue.json`, and its outline in `src/shared/outlines.ts`;
  - the zones files of the cells it shares with a built state (`pipeline/zones/<ID>.geojson`);
  - its state file;
  - its credit (`src/shared/credits.ts`, and the short line in the catalogue);
  - its known land and sea places in `tools/checks/osm_sea.py`.

  Everything else is shared code: the core pipeline, the format, the app and the workflows. A change to it needs
  the golden test to pass (Victoria identical) and the owner's approval (rule 3 of 9.4).
- **Merge before building an APK.** Before dispatching the App workflow from a state branch, merge the default
  branch into it (9.3).

### 13.3 Where a state plugs in (the seams) **[step 2]**

Before step 2 Victoria was wired into a dozen files (the list as at commit `ecfd67a` is in the git history of this
file). Now a state plugs in here:

| File | What a state adds |
|---|---|
| `src/shared/catalogue.json` | its state entry (`code`, `name`, `prefix`, `hydro`, `built`, `credit`) and its cells (`id`, `name`, `file`, `builtBy`, `land`) |
| `src/shared/outlines.ts` | its outline for the highlight on the globe: Natural Earth 1:10m, simplified to 0.01°, with the neighbour's own points along a border they share, so the two meet without a gap |
| `pipeline/hydro_<source>.py` | its adapter (13.4), and the fetcher it runs; one line in `pipeline/hydro.py` `ADAPTERS` |
| `src/shared/credits.ts` | its source's credit, with `id` equal to the adapter's `SOURCE`: the encoder embeds a state source's credit only in the files built from it (12.2, rule 6) |
| `pipeline/zones/<ID>.geojson` | one per cell it shares with a built state, made with `make_zones.py` (12.2) |
| `tools/checks/osm_sea.py` | `KNOWN` land and sea places for each of its coastal cells |

Victorian still, in shared code, and to be changed (with the owner's approval) when a state needs it:

| File | Victorian today | For a new state |
|---|---|---|
| `pipeline/RELEASE_NOTES.md` | names Victoria and New South Wales, with both credits (30 Dec 2026). It is used only when the release is created, so the text on GitHub is changed by hand, by the owner | its name and its credit |
| `scripts/build_world.py` 82 | 10m detail only in `box(136, -44, 154, -31)` | widen the window (New South Wales reaches 28.2°S, and Lord Howe Island 159°E) |
| `src/map/style.ts` 37 | default bounds `[140, -40, 150, -33]`, used only before any region is loaded and tiles are off | nothing |
| `.github/workflows/app.yml` 19–20 | `SAMPLE_REGION: S38E145` (a unit test checks it equals the catalogue's `sample`) | nothing |
| `src/worker/tiles.ts` 216–224 | thinning cells described in metres for 34–39°S | nothing to change; the cells are in pixels (bigger in metres further north) |

### 13.4 The hydro adapter interface **[step 2]**

The generic rules of 6.4 (`pipeline/hydro.py`) work on a normalised input that each source's adapter makes.

**The adapter** is one module, `pipeline/hydro_<source>.py`, registered in `hydro.ADAPTERS`
(`vicmap` and `nswhydro` today). It provides:

| Name | What it is |
|---|---|
| `SOURCE` | the source id, e.g. `'vicmap'`: the key in `meta.sources`, the catalogue's `states[].hydro`, and the `id` of its credit in `src/shared/credits.ts` |
| `STATE` | the state whose water it is, e.g. `'VIC'` (12.2) |
| `LINE_TOL_M`, `AREA_TOL_M` | the simplification tolerances from the source's scale: 4 m and 3 m for Vicmap's 1:25 000 |
| `fetch(bbox, prefix)` | downloads the raw files for the cell into files starting with `prefix` (Vicmap: `fetch_vicmap.py`, three GeoJSON layers) |
| `load(prefix)` | maps them into a `HydroInput` |
| `source_note(date)` | the text for `meta.sources[SOURCE]`, e.g. "Vicmap Hydro via DataVic open data WFS, fetched 2026-12-29" |

`HydroInput` holds the source's water for one cell, mapped into the fixed classes:

- `lines`: `(cls, name, hier, line)` with `cls` 0 river, 1 stream, 2 channel, 3 connector, and `hier` 0–2;
- `areas`: `Area(cls, salt, name, polygon, water)` with `cls` 0 lake, 2 river area, 3 wetland, and `water` how long it
  holds water: `PERENNIAL`, `MAINLY_DRY`, or `''` where the source does not say. `water` can be left out;
- `flats`: flood flats, not drawn; an OSM lake on one is not added (6.4);
- `points`: `(poi, name, lon, lat)` with `poi` 10 waterfall, 11 rapid, 12 spring;
- `join_sea`: true for a source whose harbours and river mouths can end short of the sea (6.4). Left out, it is false.

Names are proper case (`hydro.title_case` for a source that names in capitals). Area class 1, the sea, never
comes from a source (7.3).

**The loader.** `load_hydro(sources, W, S, E, N, …, zones=None)` applies the rules of 6.4 to one or more
`HydroInput`s. In a shared cell each source is first cut to its state's zone (12.2).

**Victoria first.** `hydro_vicmap.py` is the first adapter. The acceptance test of the split was the golden test:
the five Victorian cells' `<ID>_vectors.json` are identical before and after, from the same saved inputs.

**Tests.** Each adapter gets unit tests for its mapping table, like `VicmapMappingTest` in
`pipeline/test_hydro.py`, and `AdapterRegistryTest` checks that every registered adapter has the interface.

**Survey a source before writing its adapter.** Record the answers in the state file and in the adapter's
docstring:

1. Licence and attribution text, and whether derived data may be redistributed under the ODbL alongside OSM.
2. Access: service type (WFS, ArcGIS REST), page size limit, total count, axis order, CRS (GDA94 or GDA2020).
3. Scale and accuracy. This sets the simplification tolerance (Vicmap is 1:25 000, so 4 m).
4. Classes and attributes, and how they map into the four line classes and four area classes of 7.3. Include the
   salt, flood-flat and intermittent types.
5. Coverage at the state border: does it stop at the border, or overlap the neighbour's data? Measure it with
   feature counts in strips either side.
6. Update cadence, outage history, and how recovery can be checked (feature counts per cell, as in R4).
7. At the coast: do its harbours and river mouths reach OSM's coastline, or end short of it (`join_sea`, 6.4)?

### 13.5 Candidate sources (surveyed 23 Dec 2026; verify every row before use)

| State | Candidate | Access seen | Licence seen | Notes |
|---|---|---|---|---|
| New South Wales | NSW Hydrography (Spatial Services): Hydro Line, Hydro Area | ArcGIS REST (`portal.spatial.nsw.gov.au` NSW_Water_Theme_multiCRS; NSW_Water_Theme is being retired) | CC BY 4.0 | surveyed 29 Dec 2026, adapter written: `docs/states/NSW.md` sections 3 and 4 |
| Tasmania | LIST Hydrographic Lines, Areas, Points | ArcGIS REST `services.thelist.tas.gov.au/…/Public/OpenDataWFS/MapServer` (layers 22, 23); 2000 records per request | CC BY 3.0 AU (© State of Tasmania) | the areas include estuaries, mudflats and coastal flats: map them carefully |
| Queensland | Hydrographic features – Queensland series (watercourse lines, waterbody areas) | ArcGIS `spatial-gis.information.qld.gov.au/…/InlandWaters/WaterCoursesAndBodies/MapServer`; downloads | CC BY 4.0 on Queensland pages; some mirrors "not specified" | waterbodies generally over 625 m² |
| South Australia | Watercourses in SA; Waterbodies in SA (Department for Environment and Water) | WaterConnect downloads (Shapefile, KMZ, GeoJSON) | CC BY 3.0 AU | updated 2020–2022; mixed capture scales; matters for the five Victorian border strips too |
| Western Australia | Hydrography, Linear (Hierarchy) DWER-031 | SLIP ArcGIS services, file geodatabase | DWER licence agreement; SLIP metadata says "not open" | major streamlines only; probably not a 1:25 000 equivalent |
| All (fallback) | Geoscience Australia Surface Hydrology Lines and Polygons (National) | data.gov.au, GA WFS | CC BY 4.0 | 1:250 000: far coarser than Vicmap |
| NT, ACT | not surveyed | – | – | NSW Hydrography covers the ACT (measured 23 Dec 2026) |

### 13.6 New-state checklist

1. **Read:** `CLAUDE.md`, this core, and the state's file. If there is no state file, start one with the layout of
   `docs/states/NSW.md`.
2. **Check step 2 is built** (13.1). If it is not, stop and ask the owner.
3. **Survey the source** (13.4, six questions). Record the answers in the state file, with dates and counts.
4. **Catalogue** (`src/shared/catalogue.json`):
   - the state entry: `code`, `name`, `prefix`, `hydro` (the adapter's `SOURCE`), `built: false` until its first
     cells are published, and a one-line `credit`;
   - cells with at least 15 km² of the state's land, measured on the official boundary, with `land` for every
     state in the cell (each needs a state entry), the file name `<prefix>_<ID>.topo` and `builtBy: null`;
   - hand-written names, and the outline in `src/shared/outlines.ts`;
   - mark the cells shared with states already built, because they come last;
   - for each decision on the catalogue (for example a small island), ask the owner;
   - `python pipeline/catalogue.py check` passes.
5. **Adapter** (13.4): `pipeline/hydro_<source>.py`, one line in `hydro.ADAPTERS`, and:
   - a fetcher with paging, a count check, retries and a User-Agent;
   - a mapping table into the fixed classes;
   - tolerances from the source scale;
   - a credit in `src/shared/credits.ts` with `id` equal to `SOURCE`;
   - unit tests.
6. **Pilot cells.** Build one inland and one coastal cell locally. Then:
   - run every gate in section 10, plus edge matching against the published neighbours;
   - compare the file size with a similar Victorian cell;
   - look at the cells in the app;
   - report, and agree the next step with the owner.
7. **The state's own cells, in batches.** Use one Regions run per batch, so a batch shares one OSM extract. After
   each run:
   - the publish check;
   - edge joins against every built neighbour;
   - `builtBy` on its cells in the catalogue, before the next run: a run fits its cells only to neighbours that
     carry it.
8. **The cells shared with states already built,** once (12.2): a zones file for each
   (`make_zones.py --id <ID> --boundaries <official>`), then one run with the owner's approval. The workflow keeps
   the old files.
9. **Mark the state built** (`built: true`, `builtBy` on its cells) in the change that publishes its first cells:
   the app's grid, its welcome line and the download page follow. Other app changes (strings, globe window, sample
   cell) are made only as shared-code changes (rule 3 of 9.4).
10. **Document:**
    - the state file: facts, build history, limits;
    - the README, the release notes and the credits.
11. **Pull request** when the owner asks for one:
    - put `[skip ci]` in its title. GitHub copies the title into the merge commit, so the merge starts no App run;
    - start the golden test by hand (9.4);
    - after the merge, start one App run by hand from the default branch: it makes the app and refreshes the page.

---

## 14. Runbooks

### R1. Ship a pipeline change to the cells it affects

Worked example: OSM salt ponds drawn as salt pans (change `9993e26`, cell `S39E144`, published 23 Dec 2026).

1. Measure the problem on the released file: what is drawn at each affected place, with counts and areas. List
   the cells that have that content (rule 3 of 11.2).
2. Change the rule. Add unit tests that fail without the change, and run both test suites.
3. Dry-run the changed functions on today's OSM extract where a full build is not possible.
4. Commit with `[skip ci]` and push.
5. Build the cell locally and compare it with the released file:
   - content per class, and sizes;
   - the affected places;
   - sea points and salt lakes;
   - edge joins with every built neighbour.
6. Get the owner's agreement. Then follow 9.4 steps 3–7:
   - dispatch, and watch the run (it waits while another publishes, keeps the old files, and runs the publish
     check);
   - read the edge reports;
   - refresh the page.
7. Repeat the checks of step 5 on the published file, and take the screenshots.
8. Report with numbers. Say that the rebuild used a newer OSM extract, so other content in the cell may have
   shifted slightly.

   In the example, the content changes were:
   - lake salt: 1 → 132 pieces, 0.27 → 2.20 km²;
   - roads: 71,730 → 71,885;
   - POIs: 1,054 → 1,056;
   - file: 1,659,280 → 1,661,744 bytes;
   - DEM: byte-identical.

### R2. Rebuild everything

This happens only when an edge rule changes, and that is the owner's decision (rule 1 of 11.2).

1. Dispatch with `regions=all` and `confirm_many` ticked (55 min for 40 cells in December 2026). The run keeps every
   current file on the archive release first.
2. Read the edge reports. The cells of one run fit to each other as they are built.
3. Afterwards run:
   - `edge-joins.mts` over every neighbouring pair;
   - `sea-points.mts` on the coastal cells;
   - `salt-lakes.mts` on the cells with salt lakes.
4. Refresh the download page.

### R3. A rebuild broke an edge join

A rebuild with a newer OSM extract can move or add ways near the edge. The neighbour, built from an older extract,
does not have them.

1. Edge matching (11.3) fits the rebuilt cell to its neighbours: a way both have, moved a little, is joined; a way
   only one has is reported in the edge report.
2. Run `edge-joins.mts` against each neighbour after every rebuild. If any chain is `NOT joined`, report the
   crossings, with their positions, to the owner.
3. To join a way the neighbour does not have, the neighbour must be rebuilt (in the same run, one dispatch with
   all the ids, one OSM extract). That replaces a published file, so it needs the owner's approval.

### R4. A source is down

- **OSM:** the workflow already falls back to the mirror. Locally, use the mirror.
- **Hydro:** there is no fallback, and a run started during an outage fails in the fetch step and publishes
  nothing. (For Vicmap, the 6 tries wait 62 s in all between them, plus up to 180 s for each request.)
  - **A tiny probe cannot prove recovery.** An empty box also returns HTTP 200 with 0 features. On 23 Dec 2026 the
    probe near Lara correctly returned 0, because Vicmap does not map those ponds.
  - **To prove recovery,** count the cell's features per layer (WFS `resultType=hits`, ArcGIS
    `returnCountOnly=true`) and compare them with the counts in the cell's last build log. Equal counts, or a few
    features apart, mean the service is back.
  - On 23 Dec 2026, `S39E144` counted 8,343 / 5,158 / 6,796 against 8,343 / 5,158 / 6,795 on 5 Dec.
  - Keep a background check that repeats the counts every few minutes.
  - The state's notice pages and its outage history are in its state file (`docs/states/VIC.md` section 6).
- **Copernicus:** 403/404 are read as ocean. Other errors are retried 5 times, then stop the build.
- **NSW's heights** (Lord Howe Island): 6 tries for each query, as for NSW's water, then the build stops. An empty
  answer stops it too.

### R5. Roll back a cell

1. Download the copy kept before the rebuild from the archive release (section 5, Retention), rename it to the
   cell's file name, and re-upload it: `gh release upload regions-v1 <file> --clobber`. The run's log names the
   copy ("kept as …").
2. Put its index entry back: run `region_index.mjs` on a folder holding just that file, then `--merge` the result
   into the release index.
3. Refresh the download page.

Without a kept copy, a rollback is a rebuild from the earlier commit, with today's inputs.

### R6. Investigate "why is this drawn like that?"

- On the built file: `find-names.mts`, `roads-near.mts`, `elevation.mts`, `dem-grid.mts`.
- `tools/checks/osm_near.py <pbf> <lon> <lat> <m>` lists every OSM way near a point, with its tags. It tells a gap
  in the data from a gap in the pipeline.
- Use Overpass for one-off OSM questions, not for builds.
  - `https://maps.mail.ru/osm/tools/overpass/api/interpreter` answered when `overpass-api.de` did not.
  - Quick repeated queries may come back empty.

### R7. Build a new cell next to published ones **[step 2]**

1. Locally: download every published neighbour into a folder, and build with
   `build_region.py --id <ID> --osm <extract> --neighbours <folder>`. In CI the Regions workflow does this.
2. Read `<ID>_edges.json` (in CI, the run's artifact `regions`): the terrain within the neighbours' DEM error, and
   each crossing joined as built, joined by matching, or not matched.
3. Run `edge-joins.mts` against each neighbour.
4. Report each crossing that is not joined: where it is, the class, and whether the neighbour has the way at all.
   Do not rebuild the neighbour (rule 2 of 11.2). The owner decides.

### R8. Replace a published cell on purpose (for example, a shared border cell)

1. Get the owner's approval for the exact cells.
2. For a cell shared by two built states, make its zones file first (12.2).
3. Build locally and compare each one with the published file, per class: features, km, ha, bytes, and the places
   that change.
4. Run edge joins with every built neighbour.
5. Publish (9.4 steps 3–7). The run keeps the current files.
6. Report, including the credits the file now carries.

---

## 15. Known limits

These are the limits that apply to any state. Victoria's own are in `docs/states/VIC.md` section 8.

As re-checked on app 0.1.24 and the region files of 5 December 2026 (decided 23 December 2026: not to be fixed):

| Item | Measured |
|---|---|
| Toilets with restricted access are drawn | 293 drawn as WC in the Victorian files |
| Terrain walls at the outer edge of the loaded area (0 m outside) | up to 1,716 m (`S37E148` north edge). Seams between loaded files match to 1 m from zoom 11; at zoom 10 and below, in the mountains, they differ by a mean of 6–19 m (worst 75.5 m) |
| Toilets are the text "WC", not an icon | – |
| Cell labels repeat 2–4 times at zooms 8–9.5 | – |

Other limits of the build as it stands:

- There is no hydro snapshot and no DEM version record (section 5).
- A rebuild always takes today's OSM, so content drifts between cells built on different days. Edge matching joins
  what both cells have; a way only one has stays unjoined (R3).
- Three edge effects follow from the code and have not been measured (11.1):
  - an OSM lake crossing an edge can be drawn on one side only;
  - water area outlines can differ by up to 3 m along an edge;
  - a point exactly on an edge line is in both files.
- The owner's agreement to replace a published cell is kept by hand (9.4).
- The golden test covers the vectors JSON of five Victorian cells, not the terrain or the encoder; the encoder is
  checked by its own decode self-check.

---

## Appendix A: constants

| Constant | Value | Where |
|---|---|---|
| `COORD_SCALE` | 50000 per degree (2e-5°, rounding ≤ 1.1 m) | `vecgeom.py` 7, `vectorcodec.ts` 15 |
| `OSM_TOL_M` | 2.0 m (roads, paths) | `prepare_vectors.py` 32 |
| `LINE_TOL_M` / `AREA_TOL_M` **[VIC]** | 4.0 m / 3.0 m (Vicmap's 1:25 000) | `hydro_vicmap.py` 25–26 |
| `MIN_WATER_AREA_M2` | 150 m² (also the salt-pond minimum) | `hydro.py` 43 |
| `LINK_MAX_M` / `SHORTCUT_MAX_M` / `SHORTCUT_SAVE_M` | 500 / 500 / 1000 m | `prepare_vectors.py` 90–92 |
| `SEA_TOL_M` / `SEA_PIECES` | 3.0 m / 8 × 8 | `prepare_vectors.py` 536–537 |
| `OSM_SALT_SHARE` | 0.5 | `hydro.py` 45 |
| `LAKE_INSET_M` | 10 m | `hydro.py` 46 |
| `OSM_LAKE_MIN_M2` / `OSM_LAKE_COVER_SHARE` / `OSM_LAKE_FLAT_SHARE` | 10 000 m² / 0.2 / 0.3 | `hydro.py` 47–49 |
| `SEA_GAP_M` / `SEA_GAP_REACH_M` | 6 m / 1000 m | `hydro.py` 50–51 |
| Hydro bbox margin **[VIC]** / OSM extract margin | 0.005° / 0.05° | `hydro_vicmap.py` 27, `build_region.py` 22 |
| `ROAD_TOL_M` / water tolerance (edge matching) | 25 m / the largest `LINE_TOL_M` of the cell's sources | `edgematch.ts` 26, `build_region.py` |
| Terrain tolerance (edge matching) | the neighbour's `meta.dem.maxErrorM` + 0.001 m | `edge_match.ts` |
| Zones window / boundary sampling | 0.25° around the cell / every 0.001° | `make_zones.py` |
| DEM grid | 3601 × 3601, 1/3600° | `build_region.py` 110 |
| DEM unit / steps / contour shift / block | 0.25 m / 0.5, 1, 2 m / 3 m / 240 | `demcodec.ts` 27–30, `encode_region.ts` |
| Vector chunks | 8 × 8 | `encode_region.ts` |
| WFS page **[VIC]** | 5000 features | `fetch_vicmap.py` 17 |
| App DEM / chunk caches | 72 blocks / 40 chunks | `region.ts` 11–12 |
| Road minimum zooms | 6, 6, 7, 8, 9, 11, 13, 10, 12, 12, 12, 12, 13 (classes 0–12) | `tiles.ts` 211 |
| Thinning | toilets 256/128/85 px, fountains 128/128/85 px at 13/14/15; all from 16 | `tiles.ts` 215, 226–229 |
| Lake labels | from zoom 8, ≥ 3000 px², pieces within 2000 m share one | `tiles.ts` 275–279, 390 |
| Region coastline from zoom | 8 | `style.ts` 32 |
| Catalogue rule (`shareMinKm2`) | ≥ 15 km² of the state's land in the cell, unless the cell's `include` names the state | `src/shared/catalogue.json`, `catalogue.py` `states_in` |

## Appendix B: commands

```sh
# tests
python -m unittest discover -s pipeline -p 'test_*.py' -v
npm test

# the golden test (fetches the saved inputs from the release golden-v1; --inputs <folder> uses a local copy)
python pipeline/golden.py --work work/golden

# the catalogue: check it; cells of a spec; their published neighbours; a cell's file name
python pipeline/catalogue.py check
python pipeline/catalogue.py ids VIC
python pipeline/catalogue.py neighbours S39E140
python pipeline/catalogue.py file S39E144

# one cell, fitted to its published neighbours (downloaded into work/neighbours)
python pipeline/build_region.py --id S39E144 --osm work/australia-latest.osm.pbf --out dist-regions --neighbours work/neighbours

# edge matching on its own
npx tsx pipeline/edge_match.ts --vectors work/S39E144/S39E144_vectors.json --dem work/S39E144/S39E144.f32 \
    --neighbours work/neighbours --out work/S39E144/S39E144_matched.json --report work/S39E144/S39E144_edges.json

# a zones file for a cell shared by two built states (from an official boundary GeoJSON with a state property)
python pipeline/make_zones.py --id S36E146 --boundaries work/boundaries/states.geojson

# index
node pipeline/region_index.mjs dist-regions > dist-regions/regions-index.json
node pipeline/region_index.mjs --merge old-index.json dist-regions/regions-index.json > merged-index.json

# is a Regions run busy? (a new run waits for it anyway)
gh api "repos/SamPlatypus/Topo-Globe/actions/workflows/regions.yml/runs?status=in_progress" --jq .total_count
gh api "repos/SamPlatypus/Topo-Globe/actions/workflows/regions.yml/runs?status=queued" --jq .total_count

# the copies the workflow kept before replacing files
gh api repos/SamPlatypus/Topo-Globe/releases/tags/regions-archive --jq '.assets[].name'

# dispatch (push with [skip ci] first); a state code or all also needs -F 'inputs[confirm_many]=true'
gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/regions.yml/dispatches -f ref=<branch> -f 'inputs[regions]=S39E144'
gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/app.yml/dispatches -f ref=<default branch>
# the golden test for a pull request, after the last push to its branch
gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/golden.yml/dispatches -f ref=<branch>
gh api "repos/SamPlatypus/Topo-Globe/actions/runs?branch=<branch>&per_page=5"

# publish check by hand (the Regions workflow runs it too): the file and the index as published
curl -L --create-dirs -o work/check/vic_S39E144.topo https://github.com/SamPlatypus/Topo-Globe/releases/download/regions-v1/vic_S39E144.topo
curl -L --create-dirs -o work/check/regions-index.json https://github.com/SamPlatypus/Topo-Globe/releases/download/regions-v1/regions-index.json
sha256sum work/check/vic_S39E144.topo        # must equal the index entry's sha256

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
| `CLAUDE.md` | the brief every build session reads first |
| `docs/BUILD_BLUEPRINT.md` | this shared core |
| `docs/states/VIC.md`, `docs/states/NSW.md` | one file per state |
| `pipeline/build_region.py` | driver for one cell |
| `pipeline/catalogue.py` | the catalogue's Python reader and checker; `ids`, `neighbours`, `file`, `check` |
| `pipeline/prepare_dem.py` | Copernicus tiles → 3601² grid |
| `pipeline/hydro.py` | the generic water rules (6.4), the zones cut (12.2) and the adapter registry |
| `pipeline/hydro_vicmap.py` **[VIC]** | Victoria's adapter: Vicmap's classes and names into the fixed classes |
| `pipeline/fetch_vicmap.py` **[VIC]** | Vicmap Hydro WFS → raw GeoJSON |
| `pipeline/hydro_nswhydro.py` **[NSW]** | New South Wales's adapter: downloads NSW Hydrography and maps it into the fixed classes |
| `pipeline/heights_nswelevation.py` **[NSW]** | the state's contours and spot heights → 3601² grid, for Lord Howe Island alone (6.2) |
| `pipeline/prepare_vectors.py` | OSM and hydro → vectors JSON |
| `pipeline/vecgeom.py` | shared geometry: the coordinate grid, metres per degree, simplification |
| `pipeline/edgematch.ts`, `pipeline/edge_match.ts` | edge matching: the rules, and the command (11.3) |
| `pipeline/make_zones.py`, `pipeline/zones/` | zones files for cells shared by built states (12.2) |
| `pipeline/golden.py`, `pipeline/golden.json` | the golden test and its expected hashes (section 10) |
| `pipeline/encode_region.ts` | vectors + DEM → `.topo`, self-check |
| `pipeline/region_index.mjs` | index and merge |
| `pipeline/test_prepare_vectors.py`, `test_hydro.py`, `test_hydro_nswhydro.py`, `test_heights_nswelevation.py`, `test_zones.py` | pipeline unit tests |
| `pipeline/requirements.txt` | numpy 2.5.4, rasterio 1.5.2, shapely 2.2.0, osmium 4.3.2 |
| `pipeline/RELEASE_NOTES.md` | release text |
| `src/shared/regionfile.ts`, `demcodec.ts`, `vectorcodec.ts`, `rangecoder.ts`, `intcoder.ts`, `crc32.ts` | format and codecs (shared by encoder and app) |
| `src/shared/credits.ts` | credit texts (embedded in the files; a state source's only in the files built from it) |
| `src/shared/catalogue.json`, `catalogue.ts` | the national catalogue, and its reader for the app and the encoder |
| `src/shared/outlines.ts` | the state outlines for the globe |
| `src/worker/region.ts`, `tiles.ts` | reading files and making tiles on the phone |
| `src/map/style.ts` | map style |
| `src/main.ts`, `src/app/platform.ts`, `android/…/TopoNativePlugin.java` | app, file picker import, storage |
| `scripts/build_world.py` | globe base map |
| `scripts/build-pages.mjs` | download page |
| `.github/workflows/regions.yml`, `app.yml`, `golden.yml` | CI: publishing, the app, the golden test for pull requests |
| `tests/e2e/*` | done-checks, release download helper, static server |
| `tests/unit/*.test.ts` | app unit tests, and the edge-matching rules |
| `tools/checks/*` | region checks (see its README) |

## Appendix D: glossary

- **Brick:** a cell file that fits its neighbours by construction (section 11).
- **Cell / region:** a 1° × 1° square named by its south-west corner; one `.topo` file.
- **Chain:** a road or path line between junctions, merged through simple nodes with equal attributes.
- **Chunk:** one of the 8 × 8 pieces of a file's vector data, decoded independently.
- **Default branch:** the branch new sessions start from; today `ccr-b4fed5af-s3mplh`.
- **Done-check:** the automated end-to-end check of the app in CI, in a browser and on an Android emulator.
- **Edge matching:** building a new cell so that its crossings line up with its published neighbours' (11.3).
- **Edge node:** a node either side of a cell edge, kept in both neighbouring files so routes join.
- **Flats:** flood-prone flats (`flat_sti` in Vicmap), never drawn. They stop OSM water being added as a lake.
- **Golden test:** saved inputs for five Victorian cells, whose vectors JSON must stay byte-identical across
  shared-code changes (`pipeline/golden.py`).
- **Adapter:** a state source's module, `pipeline/hydro_<source>.py`: fetches the raw files and maps them into the
  fixed classes (13.4).
- **Archive release:** `regions-archive`, where the Regions workflow keeps each file before it replaces it.
- **Dry lake, dry river area:** one that its source calls mainly dry, drawn sand, and listed per chunk in
  `ChunkRef.dry`.
- **Hydro:** a state's authoritative hydrography (Vicmap Hydro in Victoria).
- **Link:** a car-park aisle, driveway, sidewalk, crossing or pedestrian area. It is off the map unless it joins
  networks or is a short cut.
- **Publish check:** downloading a published file back and checking it against the index and the local build
  (9.4).
- **Salt pan:** a salt lake or salt pond, drawn grey, and listed per chunk in `ChunkRef.salt`.
- **Shared cell:** a cell holding land of two states or territories (section 12).
- **Zones file:** `pipeline/zones/<ID>.geojson`, one polygon per built state; each state's water is cut to its
  zone in a shared cell (12.2).
- **Sliver:** a thin strip of one state in a neighbour's cell, left by a border that runs just off a whole degree.
- **State session:** a build session for one state, on its own branch, handing back through a pull request.

## References

Data sources and notices used above:

- [Copernicus DEM GLO-30 on AWS](https://copernicus-dem-30m.s3.amazonaws.com) ·
  [Geofabrik Australia](https://download.geofabrik.de/australia-oceania/australia-latest.osm.pbf) ·
  [OpenStreetMap France mirror](https://download.openstreetmap.fr/extracts/oceania/australia-latest.osm.pbf)
- [DataVic](https://www.data.vic.gov.au/) · [DataVic planned outage (1–2 Dec 2026)](https://www.data.vic.gov.au/datavic-planned-outage)
- [NSW Hydrography](https://data.nsw.gov.au/data/dataset/nsw-hydrography) ·
  [NSW Water theme](https://www.nsw.gov.au/environment-land-and-water/spatial-data-and-mapping/foundation-spatial-data-framework/water) ·
  [NSW_Water_Theme FeatureServer](https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Water_Theme/FeatureServer)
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
