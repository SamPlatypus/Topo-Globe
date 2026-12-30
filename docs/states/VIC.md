# Victoria (VIC): state file

This is the Victoria part of the build docs. Read `CLAUDE.md` and the shared core (`docs/BUILD_BLUEPRINT.md`)
first. This file holds what is particular to Victoria:

- its catalogue;
- Vicmap Hydro and how it maps into the generic classes;
- what Vicmap covers beyond the border;
- the border cells;
- DataVic's outages;
- the build history and its lessons;
- the limits that are Victoria's own.

Facts are dated. Numbers were measured on the published files, the build logs and the services.

## 1. Status

| | |
|---|---|
| Status | built: 40 cells published on release `regions-v1` |
| Built | all 40 on 5 Dec 2026 (run 47512525944, 55 min); `S39E144` rebuilt on 23 Dec 2026 for the salt ponds (run 51309319125, 5 min 40 s) |
| Files | 40 files, 157.7 MB (157,703,360 bytes), named `vic_<ID>.topo` |
| Hydro source | Vicmap Hydro (Department of Transport and Planning), from the DataVic WFS |
| Sample cell | `S38E145` (Melbourne East & Yarra Ranges): the file the done-checks load |
| App | 0.1.26, built 29 Dec 2026 10:30 UTC from `3287239`: browser done-check 18 passed, 0 failed; Android 18 passed, 0 failed |
| Build history | 55 Regions runs, 227 cell builds, 13.3 hours of CI (section 7) |

## 2. The catalogue

The national catalogue, `src/shared/catalogue.json` (core section 4), lists every cell holding at least 15 km² of
Victorian land, measured on the Natural Earth 1:10m state outline. Until 29 December 2026 the list was
`src/shared/regions-vic.ts`; its 40 cells, names and areas moved over unchanged. There are 40 cells:

| Kind | Cells |
|---|---|
| Wholly Victorian (plus sea): 20 | `S36E141`, `S36E142`, `S37E141`, `S37E142`, `S37E143`, `S38E141`–`S38E147`, `S39E141`–`S39E147`, `S40E146` |
| Holding New South Wales land: 15 | section 5 |
| Holding South Australian land: 5 | the "border strips" `S35E140`–`S39E140`, section 5 |

The catalogue's Victorian land (`land.VIC`, formerly `vicKm2`) was recomputed on 23 December 2026, on an
equal-area projection. It agrees within about
1 %, except in the five strips: there the recomputed areas are 286–306 km², against the catalogue's 315–333 km².
On 29 December 2026 the 15 cells with New South Wales land got new figures, from the official boundary (section 5).
The same 40 cells pass the rule on that boundary. The other 25 keep their figures until someone needs better ones.

The files are named `vic_<ID>.topo`, and keep their names in the national catalogue (core 12.4). Each Victorian
cell also lists the other state's land in it (`land.NSW`, `land.SA`), from section 5.

## 3. The hydro source: Vicmap Hydro

### 3.1 Access (`pipeline/fetch_vicmap.py`) **[built]**

- **Service:** WFS 2.0 at `https://opendata.maps.vic.gov.au/geoserver/wfs`, `typeNames=open-data-platform:<layer>`,
  with JSON output and `srsName=EPSG:4326`.
- **Layers, and the attributes kept:**
  - `hy_watercourse`: `ufi`, `feature_type_code`, `name`, `hierarchy`, `construction`, `usage`;
  - `hy_water_area_polygon`: `ufi`, `feature_type_code`, `name`;
  - `hy_water_point`: `ufi`, `feature_type_code`, `name`.
- **Bbox:** the cell ± 0.005°, in lat,lon order with the `urn:ogc:def:crs:EPSG::4326` suffix (WFS 2.0 axis order).
- **Paging:**
  - 5000 features per page, sorted by `ufi`, paged with `startIndex`;
  - de-duplicated by `ufi`;
  - the fetch fails if fewer than 99.9 % of `numberMatched` arrive.
- **Retries:** 6 tries, waiting 2, 4, 8, 16 and 32 s between them, with a 180 s timeout per request.
- **User-Agent:** `topo-globe-region-builder`.
- **Size (23 Dec 2026):**

  | Layer | Features in all of Victoria |
  |---|---|
  | `hy_watercourse` | 1,832,709 |
  | `hy_water_area_polygon` | 303,604 |
  | `hy_water_point` | 427,764 |

- **Recorded in each file:** `meta.sources.vicmap` = "Vicmap Hydro via DataVic open data WFS, fetched
  <date>".

### 3.2 Licence and credit

The licence is CC BY 4.0, © State of Victoria (Department of Transport and Planning). The credit text, verbatim
from `src/shared/credits.ts` 26–31, is embedded in every file and shown in the app menu:

> Waterways and water bodies: Vicmap Hydro © State of Victoria (Department of Transport and Planning), licensed
> under Creative Commons Attribution 4.0 International (CC BY 4.0). Changes: clipped to 1° regions, simplified
> (≤ 4 m) and re-encoded.

### 3.3 Mapping into the generic classes **[built]**

This is Victoria's adapter, `pipeline/hydro_vicmap.py` (core 13.4). Until 29 December 2026 it was `load_vicmap` in
`pipeline/prepare_vectors.py`; the split changed no file (the golden test, core section 10). The generic rules it
feeds are in core 6.4 (`pipeline/hydro.py`). The table below is the Victorian part, which a new state's adapter
reproduces with its own source.

**Water areas** (`hy_water_area_polygon.feature_type_code` → class, `AREA_CLS`):

| Vicmap type | Class | Drawn as |
|---|---|---|
| `wb_lake`, `reservoir`, `pondage`, `pondage_sewerage` | 0 LAKE | blue lake |
| `wb_lake_salt`, `pondage_saltpan` | 0 LAKE + salt | grey salt lake / salt pan |
| `watercourse_area_river`, `…_channel_drain`, `…_drain`, `…_channel` | 2 RIVER | river area |
| `wetland_swamp` | 3 WETLAND | pale blue |
| `flat_sti` (flats subject to inundation) | not drawn | used only to veto OSM lakes |

- **Names:** Vicmap names are upper case, so they are title-cased (`title_case`, with `Mc` handled).
- **Salt from OSM:** Vicmap types Lake Tyrrell and Lake Corangamite as plain lakes. OSM salt water covering at
  least half of a lake marks it salt (core 6.4).
- **Lakes Vicmap leaves out:**
  - coastal lagoons such as Mallacoota Inlet and Sydenham Inlet come from OSM;
  - a lake that Vicmap's flood flats cover by more than 30 % is not added (Lake Buloke).
- **Salt ponds (change `9993e26`):** the 129 disused ponds of the old saltworks east of Lara, and two ponds in use
  beside them (194 ha, all in `S39E144`), are now added as salt pans. Ponds Vicmap already maps (Cheetham Salt
  Works, East Geelong) are not added again.

**Watercourses** (`hy_watercourse`):

| Vicmap type | Class |
|---|---|
| `watercourse_river` | 0 RIVER |
| `watercourse_stream`, `connector_structure` | 1 STREAM |
| `watercourse_channel`, `…_drain`, `…_channel_drain` | 2 CHANNEL |
| `connector_river` | 3 CONNECTOR: river centre-lines through mapped river areas, low zooms only |
| other connectors | dropped |

- **Hierarchy:** H/M/L → 2/1/0 (`HIER`).
- **Tolerance:** 4 m (`HYDRO_TOL_M`), for a 1:25 000 product (the code notes about 12 m accuracy).

**Water points** (`hy_water_point`): waterfall, rapid and spring become POI types 10, 11 and 12 (`VIC_POI`).

## 4. What Vicmap covers beyond the border

Vicmap reaches well past the state border, and every Victorian file uses Vicmap alone. So today the water on the
other state's side of every border cell is Vicmap's.

| Where | Measured | Result |
|---|---|---|
| New South Wales, near Corowa (146.0–146.5°E), 23 Dec 2026 | **NSW side, 35.70–35.90°S:** Vicmap 268 watercourses and 1,365 water areas; NSW Hydrography 121 lines and 1,338 areas. **Victorian side, 36.10–36.30°S:** Vicmap 2,628 watercourses and 1,724 areas; NSW Hydrography 0 and 0. | Vicmap maps water well into NSW; NSW Hydrography stops at the border |
| South Australia, the border strips | the waterways drawn in South Australia's part of the strips, such as Ral Ral Creek and the River Murray at Renmark, come from Vicmap | Vicmap reaches into South Australia too |

When New South Wales is built, the border method (core 12.2) replaces Vicmap's water with NSW's on the NSW side
of the 14 shared cells, and keeps Vicmap on the Victorian side. The five strips keep Vicmap on the South
Australian side until South Australia is built.

## 5. Border cells

20 of the 40 cells hold another state's land. The 15 with New South Wales land were measured on the official boundary on
29 December 2026 (`docs/states/NSW.md` section 2.1), and the five strips on Natural Earth 1:10m on 23 December 2026. The
Victorian areas are the catalogue's, and the file sizes are those published on 23 December 2026.

| Cell | Name | Victoria km² | Other land in the cell (km²) | Not Victorian | File (MB) |
|---|---|---|---|---|---|
| `S35E141` | Murray-Sunset & Lindsay | 9,003 | NSW 1,184, SA 0.6 | 11.6% | 3.29 |
| `S35E142` | Mildura & Hattah-Kulkyne | 5,143 | NSW 5,045 | 49.5% | 3.76 |
| `S35E143` | Boundary Bend & Murray | 933 | NSW 9,255 | 90.8% | 3.22 |
| `S36E143` | Swan Hill & Kerang | 7,750 | NSW 2,317 | 23.0% | 3.37 |
| `S36E144` | Gunbower & Murray | 1,415 | NSW 8,651 | 85.9% | 3.77 |
| `S36E145` | Cobram & Murray | 1,167 | NSW 8,900 | 88.4% | 3.20 |
| `S36E146` | Corowa border | 52 | NSW 10,014 | 99.5% | 3.28 |
| `S36E147` | Upper Murray (Jingellic) | 192 | NSW 9,875 | 98.1% | 5.45 |
| `S37E144` | Bendigo & Echuca | 9,620 | NSW 321 | 3.2% | 4.82 |
| `S37E145` | Shepparton & Goulburn Valley | 9,937 | NSW 4.3 | 0.0% | 5.07 |
| `S37E146` | Mt Buffalo, Bright & Wangaratta | 9,611 | NSW 330 | 3.3% | 6.11 |
| `S37E147` | Bogong High Plains & Falls Creek | 9,719 | NSW 222 | 2.2% | 6.06 |
| `S37E148` | Snowy River & Suggan Buggan | 1,569 | NSW 8,372 | 84.2% | 5.28 |
| `S38E148` | Buchan, Orbost & Snowy River | 7,773 | NSW 182 | 2.3% | 5.17 |
| `S38E149` | Errinundra & Coopracambra | 3,666 | NSW 2,945 | 44.5% | 4.62 |
| `S35E140` | Pinnaroo border strip | 333 | SA 9,886 | 97.0% | 3.31 |
| `S36E140` | Murrayville border strip | 328 | SA 9,767 | 97.0% | 3.29 |
| `S37E140` | Bordertown border strip | 322 | SA 9,646 | 97.1% | 3.84 |
| `S38E140` | Penola border strip | 315 | SA 8,075 | 96.6% | 3.43 |
| `S39E140` | Nelson border strip | 21 | SA 223 | 91.4% | 0.14 |

- **With New South Wales:** 15 cells. 14 hold at least 15 km² of NSW land. `S37E145` holds 4.3 km², a sliver
  (core 12.2).
- **Mostly NSW:** six cells are mostly NSW land: `S35E143`, `S36E144`, `S36E145`, `S36E146`, `S36E147` and
  `S37E148`.
- **With South Australia:** the five strips. The Victoria / South Australia border runs about 3 km west of 141°E,
  so each E140 cell holds a strip of Victoria.
- **With Tasmania:** Natural Earth shows no Tasmanian land in a Victorian cell. The small Tasmanian islands south
  of Wilsons Promontory are in `S40E146`; check them against an official boundary when Tasmania is built. Today's
  `S40E146` (161,824 bytes) holds no named place on them.
- **What happens next** (core 12.2):
  - the New South Wales session rebuilds the 14 NSW-shared cells once;
  - `S37E145` is left as it is (the sliver rule, decided by the owner on 29 Dec 2026);
  - the South Australia session rebuilds the five strips once.

## 6. DataVic: outages and recovery checks

- **Planned outage, 1–2 December 2026.** It was announced on DataVic's planned-outage page
  (`https://www.data.vic.gov.au/datavic-planned-outage`).
- **Unannounced outage, 23 December 2026.** Every request returned HTTP 504 from about 05:15 to 08:22 UTC. The
  planned-outage page still listed only the outage of 1–2 December.
- **The tiny probe could not prove recovery.** The background check asked for a small box near Lara
  (`-38.06,144.42,-38.03,144.46`, lat,lon). It was answered with HTTP 200 and 0 features. That was correct: Vicmap
  does not map those ponds. The bbox filter itself worked (6 features near 140.97°E, 34.00°S).
- **Recovery is proven by counts.** For the cell to be built, count each layer with `resultType=hits`, and compare
  the counts with the cell's last build log (the `hy_…: N features` lines).

  ```sh
  for L in hy_watercourse hy_water_area_polygon hy_water_point; do
    curl -s "https://opendata.maps.vic.gov.au/geoserver/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=open-data-platform:$L&resultType=hits&bbox=-39.005,143.995,-37.995,145.005,urn:ogc:def:crs:EPSG::4326" \
      | grep -o 'numberMatched="[0-9]*"'
  done        # S39E144: the cell ± 0.005°, lat,lon order
  ```

  On 23 December 2026, after 08:22 UTC:

  | Cell | Watercourses / areas / points | Last build (5 Dec) |
  |---|---|---|
  | `S39E144` | 8,343 / 5,158 / 6,796 | 8,343 / 5,158 / 6,795 |
  | `S35E140` | 2,081 / 2,328 / 6 | identical |

  The rebuild that followed fetched 8,343 / 5,158 / 6,796.
- **Today's choice.** There is no fallback and no hydro snapshot (core 5): wait for the service, then build.

## 7. Build history and lessons

All 55 Regions runs, from 9 November to 23 December 2026, were counted from their logs (the
`{"id": …, "file": …}` line each cell writes):

| Day | Runs | Cell builds | First builds | What drove them (the runs' head commits) |
|---|---|---|---|---|
| 9 Nov | 6 (2 on push; 1 failed) | 6 | 5 | the first pipeline and CI (`2536b8c`, `5007196`, `64cd0d5`) |
| 27 Nov | 6 | 12 | 3 | both nodes kept at every edge crossing (`766bedf`); links that join networks (`1fddff1`); coastline and sea (`a853f24`) |
| 29 Nov | 1 (failed) | 0 | 0 | – |
| 30 Nov | 6 | 6 | 6 | new cells in the west, one per run |
| 1 Dec | 7 | 20 | 6 | short links that save a long walk (`18e4cfb`): 14 cells; then new cells |
| 2 Dec | 23 (1 cancelled) | 125 | 17 | salt lakes (`835e96e`, `717c027`: 6 and 24 cells); OSM lakes and lagoons (`8e91558`), intermittent water left out (`1d3e496`), no OSM lake on flood flats (`3665502`): 26 cells each; new cells, one per run |
| 3 Dec | 3 | 3 | 3 | the last border strips |
| 5 Dec | 2 (1 cancelled) | 54 | 0 | link pieces at region edges: `68ffdd6` was cancelled after 14 cells; `0959b3f` rebuilt all 40 |
| 23 Dec | 1 | 1 | 0 | OSM salt ponds (`9993e26`): `S39E144` |
| **Total** | **55** | **227** | **40** | 212 builds in successful runs; 13.3 hours of CI |

Builds per cell in successful runs:

| Builds | Cells |
|---|---|
| 2 | 13 (the last cells added) |
| 3 | 1 |
| 5 | 2 |
| 6 | 7 |
| 7 | 6 |
| 8 | 10 |
| 9 | 1 (`S38E142`) |

**Lessons, which became the Lego rules (core 11.2):**

1. **The catalogue grew while the rules changed.** Cells were added a few at a time over three and a half weeks:
   5 on 9 November, and the last 3 on 3 December. Each rule change then rebuilt every cell built so far. The early
   cells were built 8–9 times, and the last ones twice.
2. **Rules were changed after the cells were checked.** On 2 December, the lake rules alone rebuilt 26 cells three
   times in one day, at 34–79 minutes per run. Settle the rules on pilot cells first, then build the rest once.
3. **Edge rules changed twice,** on 27 November and 5 December. Each time, every cell built so far was rebuilt.
   Edge rules are now frozen (rule 1).
4. **43 of the 55 runs built a single cell.** Each run downloads the 1 GB OSM extract, and neighbouring cells end up
   on different extracts. Build a batch of cells in one run.
5. **A content change needs only the cells that have the content.** The salt-pond change of 23 December rebuilt
   one cell, in 5 min 40 s. Its edges still joined 365 of 365 crossings against neighbours built 18 days earlier
   (core 11.1).

## 8. Known limits in Victoria

As re-checked on app 0.1.24 and the region files of 5 December 2026 (decided 23 December 2026: not to be fixed):

| Item | Measured |
|---|---|
| The Murray has no name on the map below the upper river. It is mapped there as river areas, and the app does not label river areas. | about 195 km² over 11 cells, including the River Murray in South Australia. Named Murray lines exist only in the upper Murray (about 54 km). The Snowy at Orbost and the Edward River are the same. |
| Border strips | five cells with 21–333 km² of Victoria each. 94–97 % of each file's roads, water and places are in South Australia; 14.0 MB in all. Terrain is 93–97 % of each of the four large files (`S37E140`: 3.58 of 3.84 MB), and 78 % of `S39E140` (re-measured 29 Dec 2026) |

Other limits:

- **OSM salt wetlands are not added where Vicmap leaves them out.** For example, 34 ha at 146.468, −38.694 is
  missing.
- **A partly covered OSM salt lake is drawn only where Vicmap has it.** An OSM salt lake that Vicmap covers by a
  fifth or more is drawn only within Vicmap's outline: way 143488975, 56 ha, is 21 % drawn.
- **Two cells are built in full for slivers of Victoria.** `S36E146` (Corowa) holds 52 km² of Victoria and
  `S36E147` (Jingellic) 192 km². Their NSW side's water is Vicmap's reach beyond the border (section 4), until the
  New South Wales session rebuilds them.

## 9. Check data for Victoria

- **Sea checks:** `tools/checks/osm_sea.py` `KNOWN` holds land and sea places for the 15 coastal cells: `S38E140`,
  `S38E144`, `S38E145`, `S38E147`, `S38E148`, `S38E149`, `S39E140`–`S39E147` and `S40E146`.
- **Edge joins on 23 December 2026,** for `S39E144` against its neighbours: 0 not joined in 365 checks (core 11.1).
- **The done-checks** load `S38E145` from the release (`SAMPLE_REGION`).

## References

- [DataVic](https://www.data.vic.gov.au/) · [DataVic planned outage (1–2 Dec 2026)](https://www.data.vic.gov.au/datavic-planned-outage)
- Vicmap Hydro WFS: `https://opendata.maps.vic.gov.au/geoserver/wfs` (layers `open-data-platform:hy_watercourse`,
  `hy_water_area_polygon`, `hy_water_point`)
