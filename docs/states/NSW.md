# New South Wales (NSW): state file (starter)

This is the New South Wales part of the build docs. Read `CLAUDE.md` and the shared core (`docs/BUILD_BLUEPRINT.md`)
first. It is a starter, written before the New South Wales session began. It holds:

- what was measured beforehand;
- the cells;
- the plan;
- the open checks.

The New South Wales session completes it, with the same layout as `docs/states/VIC.md`. Facts are dated.

## 1. Status and scope

| | |
|---|---|
| Status | not started (29 Dec 2026). New South Wales is the next state after Victoria, by the owner's choice. |
| Starts | after step 2 of the state sequence (core 13.1), built on 29 Dec 2026. Check it as `CLAUDE.md` says; if it is not built, stop and ask the owner. |
| Cells | 96: the 95 cells with at least 15 km² of NSW land, from Natural Earth 1:10m, and Lord Howe Island, included by the owner's decision. They are to be re-measured on the official boundary (section 2). |
| Of which | 72 NSW only, and Lord Howe Island; 14 shared with Victoria (already published as `vic_` files); 6 shared with Queensland; 2 holding the ACT; 1 holding Jervis Bay Territory |
| Hydro source (candidate) | NSW Hydrography (Spatial Services), ArcGIS REST (section 3) |
| File names (proposed) | `nsw_<ID>.topo` for new cells. The 14 shared cells keep `vic_<ID>.topo` (core 12.4). |
| CI time (estimate) | about 2 hours for 96 cells at Victoria's rate of 55 min for 40, before any difference in service speed |

**Decided by the owner on 29 Dec 2026:**

1. **Slivers:** a cell with under 15 km² of a state is not shared; its main state's water covers the whole cell.
   `S37E145` (3.7 km² of NSW) stays Victorian and is not rebuilt (core 12.2).
2. **Lord Howe Island** (`S32E159`, 14.3 km²) **is included**, although it is under the 15 km² rule (section 7,
   check 7).
3. **The pilot cells** are `S35E146` (Griffith, inland) and `S34E151` (Sydney, coastal) (section 6, step 5).
4. **The 6 cells shared with Queensland are built now**, with the NSW cells, not left for the Queensland session
   (section 5).

## 2. The cells

Cells with at least 15 km² of NSW land, measured on Natural Earth 1:10m on 23 December 2026, with km² on an
equal-area projection. Rows are named by their southern edge (`S30` = 30°S–29°S) and columns by their western
edge (`E141` … `E159`).

```
       41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59
S29     .  .  .  .  .  .  .  .  Q  Q  Q  Q  Q  .  .  .  .  .  .
S30     N  N  N  N  N  N  N  N  N  N  Q  N  N  .  .  .  .  .  .
S31     N  N  N  N  N  N  N  N  N  N  N  N  N  .  .  .  .  .  .
S32     N  N  N  N  N  N  N  N  N  N  N  N  N  .  .  .  .  .  l
S33     N  N  N  N  N  N  N  N  N  N  N  N  .  .  .  .  .  .  .
S34     N  N  N  N  N  N  N  N  N  N  N  .  .  .  .  .  .  .  .
S35     V  V  V  N  N  N  N  N  N  N  N  .  .  .  .  .  .  .  .
S36     .  .  V  V  V  V  V  A  A  J  .  .  .  .  .  .  .  .  .
S37     .  .  .  V  .  V  V  V  N  N  .  .  .  .  .  .  .  .  .
S38     .  .  .  .  .  .  .  V  V  N  .  .  .  .  .  .  .  .  .
```

Key:

- `N` NSW only (72)
- `V` shared with Victoria, already published (14)
- `Q` shared with Queensland (6)
- `A` holds ACT land (2)
- `J` holds Jervis Bay Territory (1)
- `l` Lord Howe Island: 14.3 km², just under the rule, but included by the owner's decision
- `.` under 15 km² of NSW land

**NSW only (72):**

| Row | Cells |
|---|---|
| `S30` | E141–E150, E152, E153 |
| `S31`, `S32` | E141–E153 |
| `S33` | E141–E152 |
| `S34` | E141–E151 |
| `S35` | E144–E151 |
| `S37` | E149, E150 |
| `S38` | E150 |

The five 35–36 km² "South Australian" shares that Natural Earth puts in `S30E141`–`S34E141` are artefacts. The
border is 141°E, and Natural Earth is about 300 m off it. So those cells count as NSW only.

**Shared with Victoria (14),** all published. NSW km² / Victorian km²:

| Cell | NSW / VIC km² |
|---|---|
| `S35E141` | 1,238 / 8,961 |
| `S35E142` | 5,011 / 5,192 |
| `S35E143` | 9,198 / 967 |
| `S36E143` | 2,302 / 7,791 |
| `S36E144` | 8,649 / 1,402 |
| `S36E145` | 8,995 / 1,058 |
| `S36E146` | 10,040 / 26 |
| `S36E147` | 9,898 / 168 |
| `S37E144` | 387 / 9,552 |
| `S37E146` | 410 / 9,536 |
| `S37E147` | 365 / 9,578 |
| `S37E148` | 8,228 / 1,698 |
| `S38E148` | 169 / 7,934 |
| `S38E149` | 2,951 / 3,793 |

`docs/states/VIC.md` section 5 has the same cells with their names and file sizes. (The Victorian km² there are
the catalogue's.)

**Shared with Queensland (6).** NSW km² / Queensland km²:

| Cell | NSW / QLD km² |
|---|---|
| `S29E149` | 3,400 / 7,493 |
| `S29E150` | 4,101 / 6,760 |
| `S29E151` | 890 / 9,986 |
| `S29E152` | 6,730 / 4,129 |
| `S29E153` | 4,704 / 1,412 |
| `S30E151` | 10,470 / 291 |

**The ACT and Jervis Bay Territory:**

- `S36E148`: NSW 8,958 km², ACT 1,132 km².
- `S36E149`: NSW 8,824 km², ACT 1,217 km².
- `S36E150`: NSW 4,244 km², Jervis Bay Territory 76 km².

**Under 300 km² of NSW land (4):**

- `S38E148`: 169 km², a Victorian cell;
- `S38E150`: 24 km²;
- `S35E151`: 288 km²;
- `S32E153`: 56 km².

**Below the 15 km² rule:**

- Lord Howe Island, `S32E159`: 14.3 km² in Natural Earth. Included all the same, by the owner's decision of
  29 Dec 2026 (section 7, check 7).
- `S29E148`: 4.4 km².
- `S29E141`–`S29E147`: 0.7 km² each. These are Natural Earth artefacts along 29°S.
- `S37E145`: 3.7 km², a Victorian cell. Not shared and not rebuilt: the sliver rule (core 12.2), decided by the
  owner on 29 Dec 2026.

NSW's land in Natural Earth 1:10m totals 802,517 km².

## 3. The source: NSW Hydrography

Measured on 23 and 29 December 2026:

### 3.1 The service

- **FeatureServer:** `https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Water_Theme/FeatureServer`.
  There is also an `NSW_Water_Theme_multiCRS` service, and MapServer variants of both.
- **Capabilities:** `Query`.
- **Page size:** `maxRecordCount` 2000.
- **Spatial reference:** 102100 (3857).
- **Copyright text:** the service's copyright text is empty.
- **Layers:**

  | Id | Layer |
  |---|---|
  | 0 | HydroPoint |
  | 1 | AncillaryHydroPoint |
  | 2 | NamedWatercourse |
  | 3 | FuzzyExtentWaterLine |
  | 4 | Coastline |
  | 5 | HydroLine |
  | 6 | HydroArea |
  | 7 | FuzzyExtentWaterArea |

- **Count query:**

  ```
  <FeatureServer>/<layer>/query?where=1%3D1&geometry=W,S,E,N&geometryType=esriGeometryEnvelope&inSR=4326&spatialRel=esriSpatialRelIntersects&returnCountOnly=true&f=json
  ```

### 3.2 The fields that matter for the mapping

**HydroLine (5):**

- **`classsubtype`:** 1 WatercourseCentreline, 2 Connector, 3 Shoreline.
- **`hydrotype`,** which depends on the subtype:
  - centrelines: 0 Undefined, 1 NaturalWaterCourse, 3 Canal-Drain, 4 Race, 5 Spillway, 6 Tunnel-Siphon;
  - connectors: 0 Undefined;
  - shorelines: 1 InlandShoreline, 2 NotionalInlandShoreline.
- **`hierarchy`:** 0 Undefined, 1 Major, 2 Secondary, 3 Minor.
- **`perenniality`:** 0 NotApplicable, 1 Perennial, 2 NonPerennial, 3 MainlyDry.
- **`hydroname`:** upper case, like Vicmap's.
- **`capturesourcecode`:** 54 capture programmes, for example 1 "Original 1:25000 Mapping Program", 5 "Original
  1:50000 Mapping Program", 6 "Original 1:100000 Mapping Program", 12 "ACT Govt Data Integration Program" and 29
  "Hydrography Update Program".
- **`planimetricaccuracy`.**

**HydroArea (6):**

- **`classsubtype`:** 1 WaterbodyArea (`hydrotype` 1 NaturalWaterBody, 2 ManMadeWaterBody) and 2 Watercourse
  (`hydrotype` 1 NaturalWatercourse, 2 Canal-Drain).
- **`perenniality`** and **`hydroname`**.
- There is no wetland type and no salt type among these codes.

**NamedWatercourse (2):** `hydronamestring` (for example "MURRAY RIVER").

### 3.3 Coverage and density

| Test | NSW Hydrography | Vicmap |
|---|---|---|
| NSW side of the Murray near Corowa (146.0–146.5°E, 35.70–35.90°S), 23 Dec | 121 lines, 1,338 areas | 268 watercourses, 1,365 areas |
| Victorian side (146.0–146.5°E, 36.10–36.30°S), 23 Dec | 0 lines, 0 areas | 2,628 watercourses, 1,724 areas |
| Lake Burley Griffin, ACT (149.08–149.16°E, 35.28–35.31°S), 23 Dec | 45 lines, 13 areas | – |
| Namadgi, ACT (148.85–149.05°E, 35.55–35.75°S), 23 Dec | 2,263 lines, 12 areas | – |
| Queanbeyan, NSW side (149.22–149.32°E, 35.30–35.40°S), 23 Dec | 989 lines, 239 areas | – |

- **NSW Hydrography stops at the Victorian border.** It covers the ACT.
- **Near Corowa (146.0–146.5°E, 35.9–36.2°S), 29 Dec**, there are 113 HydroLines:
  - all with hierarchy 0 (Undefined);
  - 86 from the Hydrography Update Program, 16 from the Original 1:50000 Mapping Program, 9 from the Geoscience
    Australia Topo Update Program, and 2 from the Standard Topographic Capture Program.
- **The Murray, near Corowa (29 Dec):** NamedWatercourse has "MURRAY RIVER". HydroLine has a centreline "MURRAY"
  (subtype 1), and HydroArea has a river area "MURRAY" (subtype 2). In Victoria the Murray has no name below the
  upper river, because Vicmap maps it there only as river areas (`docs/states/VIC.md` section 8). The NSW data
  could name it in the shared cells.

### 3.4 Licence

The NSW Water theme page says CC BY 4.0, and some listings say CC BY 3.0 AU. The exact attribution text is still
to be confirmed.

## 4. Survey (core 13.4): what is answered and what is open

| # | Question | Status on 29 Dec 2026 |
|---|---|---|
| 1 | Licence and attribution | open: CC BY 4.0 or 3.0 AU; the exact credit text; ACT-sourced features (capture source 12) |
| 2 | Access | ArcGIS REST Query, 2000 per page, 3857. Open: paging by `resultOffset` with `orderByFields=objectid`, the completeness check against `returnCountOnly`, `outSR=4326` or the multiCRS service, and the datum (GDA94 or GDA2020) |
| 3 | Scale and accuracy | mixed: capture programmes from 1:25 000 to 1:100 000. Open: the distribution per cell, and the tolerance |
| 4 | Classes | partly: line subtypes, `hydrotype` and `hierarchy` exist, but hierarchy was Undefined in the Corowa test. Open: river or stream, wetlands, salt lakes, flood flats, and waterfalls, rapids and springs in HydroPoint |
| 5 | Coverage at the border | stops at the Victorian border; covers the ACT. Open: the Queensland border, and Jervis Bay Territory |
| 6 | Cadence, outages, recovery check | open: update dates (`lastupdate`), and the notice page for outages. Recovery can be checked with `returnCountOnly` per cell (R4) |

## 5. Border specifics

- **Victoria:**
  - The Murray is in NSW: the border is the top of its southern bank. So in the 14 shared cells the Murray comes
    from NSW data (core 12.2, rule 4).
  - East of the river's source, the border is the straight line to Cape Howe.
  - The 14 cells are published already. They are rebuilt once, last, with NSW water on the NSW side and Vicmap
    on the Victorian side.
  - Compare the two sources on the same ground first: NSW had 121 lines against Vicmap's 268 in the Corowa strip.
- **Queensland:**
  - West of Mungindi the border is 29°S, a cell edge. East of it the border follows rivers and ranges to Point
    Danger, which gives the 6 shared cells.
  - Measure NSW Hydrography north of the border first.
  - If it maps nothing there, the Queensland side of those cells shows only OSM lakes and no waterway lines until
    Queensland is built (core 12.2, rule 2).
  - **The owner decided on 29 Dec 2026: build them now,** with the NSW cells. The Queensland session rebuilds each
    once, as the second state (core 12.2, rule 3). Until then each is one NSW source, uncut, so it needs no
    zones file.
- **South Australia:** 141°E is a cell edge, so no cell is shared. The Natural Earth artefacts are described in
  section 2.
- **ACT:** NSW Hydrography covers it, so `S36E148` and `S36E149` take NSW water across the whole cell. The ACT's
  own data has not been surveyed.
- **Jervis Bay Territory** (`S36E150`, 76 km²): not checked.

## 6. Session plan (step 4 of core 13.1)

1. **Read** `CLAUDE.md`, the core and this file. Check that step 2 is built; if not, stop and ask the owner.
2. **Survey.** Finish section 4 with dates and counts, and report to the owner.
3. **Adapter.** Write `pipeline/hydro_<source>.py` (core 13.4): `fetch`, `load` into the fixed classes,
   `source_note`, the tolerances; add it to `hydro.ADAPTERS`, its credit to `src/shared/credits.ts` (with `id`
   equal to its `SOURCE`), and unit tests. The golden test must still pass (Victoria identical).
4. **Catalogue.** In `src/shared/catalogue.json`: set NSW's `hydro` to the adapter's `SOURCE` and add its
   `credit`; list the NSW cells from the official boundary (`nsw_<ID>.topo`, `builtBy: null`), with the names
   written by hand; add NSW's land to the shared Victorian cells if the official boundary changes it; add a `QLD`
   state entry (`hydro: null`, `built: false`) for the Queensland land of the 6 cells shared with it; add the
   outline to `src/shared/outlines.ts`. List Lord Howe Island too (`S32E159`, by the owner's decision); if the
   official boundary also puts it under 15 km², the catalogue code needs a small change first (section 7,
   check 7).
5. **Two pilot cells, built locally,** chosen by the owner on 29 Dec 2026:
   - **Inland: `S35E146`** (Griffith and the Murrumbidgee Irrigation Area). It tests channels, and its southern
     edge is the published Victorian cell `S36E146`. So it also tests edge matching, and a water seam between
     NSW and Vicmap data on a cell edge.
   - **Coastal: `S34E151`** (Sydney), the largest city cell. It tests time and size, as `S38E145` did for
     Melbourne.

   Run every gate in core section 10, compare the size with similar Victorian cells, look at both in the app,
   and report.
6. **The NSW-only cells.** Build them in a few runs (for example by rows), each run one batch on one OSM extract.
   After each run: the publish check, and edge joins against every built neighbour.
7. **The 14 cells shared with Victoria, once:**
   1. Get the owner's approval.
   2. Make each cell's zones file with `pipeline/make_zones.py` from the official boundary (core 12.2).
   3. Build with the border method, locally first.
   4. Compare each with its old file, per class.
   5. Publish in one run (the workflow keeps the old files), and run edge joins.
8. **The 6 cells shared with Queensland,** in this session (the owner's decision of 29 Dec 2026, section 5),
   **and the ACT and Jervis Bay cells,** as decided in section 5.
9. **Mark NSW built** (`built: true`, `builtBy: "NSW"` on its cells) in the change that publishes its first
   cells. The app's grid, outline and welcome line ("Victoria and New South Wales"), the "not loaded yet" file
   names and the download page follow from the catalogue. Still shared code (rule 3 of core 9.4):
   - the globe window in `scripts/build_world.py` 82: today `box(136, -44, 154, -31)`, but NSW reaches 28.2°S,
     and Lord Howe Island 159°E;
   - the release notes (`pipeline/RELEASE_NOTES.md`) and the README.
10. **Document:** finish this file (facts, build history, limits), and update the README.
11. **Pull request** when the owner asks for one.

## 7. Open checks

1. **Licence** and the exact attribution text, including ACT-sourced features.
2. **CRS:** query with `outSR=4326`, or use the multiCRS service. Check which datum the data is in, and the shift
   against Vicmap's EPSG:4326 output.
3. **Attribute mapping:**
   - river or stream (hierarchy was Undefined near Corowa);
   - wetlands and salt lakes (there are no such types in HydroArea; look at `perenniality`, FuzzyExtentWaterArea
     and other NSW themes);
   - waterfalls, rapids and springs in HydroPoint.
4. **Density:** NSW had fewer lines than Vicmap on the same ground (121 against 268 near Corowa). Look at the
   capture programmes per cell, and set the tolerance from them.
5. **The Murray's name:** NSW names a centreline "MURRAY" near Corowa. Confirm this along the river, and decide how
   centrelines inside river areas are mapped, so that the name shows.
6. **The official state boundary dataset:** source, licence and accuracy. It is used for the catalogue and the
   border method.
7. **Lord Howe Island** (`S32E159`, 14.3 km²): included, by the owner's decision of 29 Dec 2026. Measure it on
   the official boundary. If it is still under 15 km², the shared catalogue code must allow it first. Today
   `catalogue.py` gives a cell under 15 km² no state (`states_in`), so `build_region.py` finds no water source and
   stops, and `catalogue.py check` refuses a cell whose builder holds under 15 km² of it. That change is shared
   code: it needs the owner's approval, and the golden test must pass. The globe window must also reach 159°E
   (section 6, step 9).
8. **The Queensland side of the 6 shared cells:** built now, by the owner's decision of 29 Dec 2026. Measure NSW
   Hydrography's coverage north of the border first, and report it with counts.
9. **Jervis Bay Territory:** whether NSW data covers it.
10. **Paging and speed:** 2000 features per page against Vicmap's 5000. Measure the time per cell on the pilots.
11. **Outages:** whether Spatial Services publishes notices, and what an outage looks like (errors, or empty
    answers).

## References

- [NSW Hydrography](https://data.nsw.gov.au/data/dataset/nsw-hydrography) ·
  [NSW Water theme](https://www.nsw.gov.au/environment-land-and-water/spatial-data-and-mapping/foundation-spatial-data-framework/water)
- [NSW_Water_Theme FeatureServer](https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Water_Theme/FeatureServer)
