# New South Wales (NSW): state file

This is the New South Wales part of the build docs. Read `CLAUDE.md` and the shared core (`docs/BUILD_BLUEPRINT.md`)
first. It began as a starter, written before the New South Wales session. On 29 December 2026 that session finished the
survey of the source, wrote its adapter, listed its cells in the catalogue and built the two pilot cells. Both were
published on 30 December 2026. It holds:

- the official boundary, and the cells (section 2);
- the source, measured (section 3), and the survey's answers (section 4);
- how the adapter maps it (section 3.4), and what the owner decided on it (section 4.2);
- the two pilot cells, and what they showed (section 4.4);
- the land strips at the sea, and the rule that closes them (section 4.5);
- the first publish, the mark in the catalogue, the merge and app 0.1.27 (section 4.6);
- the first 20 inland cells (section 4.7), the next 24 (section 4.8), 13 more (section 4.11), 13 on the coast
  (section 4.12), Lord Howe Island (section 4.13) and the last 10 (section 4.14);
- the dry swamps and the links of rivers, in the adapter since 30 December 2026 (section 4.9);
- what Victoria's own wet and dry codes mean, tested against New South Wales' data (section 4.10);
- the plan (section 6) and the open checks (section 7);
- the counts of each cell (section 8).

The New South Wales session completes it, with the same layout as `docs/states/VIC.md`. Facts are dated.

## 1. Status and scope

| | |
|---|---|
| Status | survey, adapter and catalogue done, the land strips at the sea closed (section 4.5), and the two pilot cells published and marked as built (30 Dec 2026, section 4.6). All of this is on the default branch and in the public app 0.1.27 since the same day (pull request #1). The first 20 inland cells were published on 30 Dec 2026 too (section 4.7). Their marks are on the default branch (pull request #2) and in the public app 0.1.29 since the same day. The next 24 inland cells were published that day as well (section 4.8). Their marks are on the default branch (pull request #3) and in the public app 0.1.31 since the same day. The dry swamps and the links of rivers were added to the adapter later that day (pull request #4), and the 35 published cells they change were replaced (section 4.9). 13 more cells, from Moree and Armidale to Goulburn and the Blue Mountains, were published the same day (section 4.11). Their marks are on the default branch (pull request #5) and in the public app 0.1.34 since the same day. The 13 cells of the coast were published that day too (section 4.12). Their marks are on the default branch (pull request #6) and in the public app 0.1.36 since the same day. Lord Howe Island (`S32E159`) was the last of that day, with the state's own heights (section 4.13). Its change and its mark are on the default branch (pull request #7) and in the public app 0.1.38 since 2 Jan 2027. The last 10 cells, those with Queensland, the ACT and Jervis Bay in them, were published on 2 Jan 2027 (section 4.14). Their marks are on the default branch (pull request #8) and in the public app 0.1.40 since the same day. So all 83 new cells are built. New South Wales is the next state after Victoria, by the owner's choice. Next: the 14 cells shared with Victoria (section 6, step 7), when the owner says so |
| Step 2 of the state sequence (core 13.1) | built. Checked by this session on 29 Dec 2026: `pipeline/hydro.py`, `src/shared/catalogue.json` and `pipeline/golden.py` are on the default branch (`ba839c4`), the release `golden-v1` exists, and the golden test gives 5 of 5 cells identical |
| Cells | 97: every cell with at least 15 km² of NSW land on the official boundary (section 2), Lord Howe Island among them |
| Of which | 70 NSW only, and Lord Howe Island; 14 shared with Victoria (already published as `vic_` files); 7 shared with Queensland; 2 holding a strip of South Australia; 2 holding the ACT; 1 holding Jervis Bay Territory |
| Hydro source | NSW Hydrography (Spatial Services), ArcGIS REST, the GDA2020 service (section 3). Adapter: `pipeline/hydro_nswhydro.py`, source id `nswhydro` (section 3.4) |
| File names | `nsw_<ID>.topo` for the 83 new cells. The 14 shared cells keep `vic_<ID>.topo` (core 12.4). |
| CI time (estimate) | about 2 hours for 97 cells at Victoria's rate of 55 min for 40. NSW's downloads are about 20 minutes in all (section 3.2). |

**Decided by the owner on 29 Dec 2026:**

1. **Slivers:** a cell with under 15 km² of a state is not shared; its main state's water covers the whole cell.
   `S37E145` (4.3 km² of NSW) stays Victorian and is not rebuilt (core 12.2).
2. **Lord Howe Island** (`S32E159`) **is included**, whatever the official boundary gives. (It gives 16.0 km²: section
   2.2.)
3. **The pilot cells** are `S35E146` (Griffith, inland) and `S34E151` (Sydney, coastal) (section 6, step 5).
4. **The cells shared with Queensland are built now** (6 then, 7 with `S29E148`), with the NSW cells, not left for the
   Queensland session (section 5).

And on the survey, the same day (section 4.2 has the numbers):

5. **Mainly dry lakes get a look of their own,** with "(dry)" after the name. Shared code, built (core 6.4).
6. **A lake that its own source calls perennial is not turned salt by OSM.** Shared code, built (core 6.4).
7. **Wetlands and flood flats come from the second service,** without the dry swamps (until 30 December: see 11).
   Built into the adapter.
8. **`S29E148` (Mungindi) becomes the 97th cell,** if the official boundary confirms it. It does: 18.6 km² (section
   2.2).
9. **Mainly dry river areas get the same look as the dry lakes.** Shared code, built (core 6.4).

And on the pilots, the same day:

10. **The strips of land colour between NSW's water and the sea are closed,** for New South Wales only. Shared code,
    built on 30 December (core 6.4; section 4.5).

And on 30 December 2026, after the first 44 inland cells:

11. **The dry swamps are drawn, in sand, and the links of rivers are drawn,** so that the Paroo River has no gaps when
    zoomed out. Built into the adapter; no shared code changed (sections 3.4 and 4.9).

## 2. The cells

### 2.1 The official boundary

Chosen on 29 December 2026: **Geoscape Administrative Boundaries, State Boundaries**, published by the Digital Atlas of
Australia. The catalogue's land figures for the cells with NSW land come from it, and so will the zones of the shared
cells (section 6, step 7).

| | |
|---|---|
| Where | the `State` service, layer 11: `https://services-ap1.arcgis.com/ypkPEy1AmwPKGNNv/arcgis/rest/services/State/FeatureServer/11`. The state is in the field `state_abbrev`. |
| Edition | February 2026, updated every quarter; last edited on 28 July 2026 |
| Coordinates | GDA2020 (EPSG:7844), the same as the water |
| Licence | CC BY 4.0. The credit it asks for is in the catalogue's `landSource`: "Incorporates or developed using Administrative Boundaries © Geoscape Australia licensed by the Commonwealth of Australia under Creative Commons Attribution 4.0 International licence (CC BY 4.0)." |
| Polygons | NSW 318 (287,085 points), Victoria 345, Queensland 2,031, South Australia 389, ACT 1. Jervis Bay Territory is under `OT`, Other Territories (70). |

**Why this one.** It covers every state, so the borders fit each other: NSW and its neighbours do not overlap, and the
gaps are 0.0005 km² in all. The ABS boundaries could not be reached (HTTP 503). NSW's council areas (section 3.7) are
the NSW side only.

**How far it lies from the other official lines,** measured about every 100 m along the border. The three numbers are
the median, the distance that 95 % is within, and the most:

| Part of the border | Length | From NSW's council areas | From Queensland's own line |
|---|---|---|---|
| Queensland, along 29°S | 774 km | 5, 50 and 67 m | 6, 52 and 67 m |
| Queensland, the rivers | 617 km | 19, 64 and 288 m | 20, 68 and 281 m |
| Queensland, the ranges to the coast | 283 km | 7, 78 and 384 m | 19, 89 and 367 m |
| Victoria, the Murray west of 145°E | 1,148 km | 5, 22 and 145 m | – |
| Victoria, the Murray from 145°E to its source | 805 km | 10, 68 and 571 m | – |
| Victoria, the straight line to Cape Howe | 175 km | 8, 20 and 22 m | – |
| South Australia | 557 km | 26, 75 and 83 m | – |
| The ACT | 306 km | 1, 9 and 31 m | – |

**For the zones (step 7): the Murray.** The whole river should be in NSW, because the border is the top of its southern
bank. NSW's data draws the Murray as 26 river areas, 15,717 ha. This boundary puts 94.9 % of that in NSW, and 800 ha on
Victoria's side. The council areas put 96.8 % in NSW. Look at it when the first zones are made.

### 2.2 The list

**97 cells hold at least 15 km² of NSW land.** They are in the catalogue since 29 December 2026: 83 new ones
(`nsw_<ID>.topo`, 2 of them published), and the 14 shared with Victoria. Areas are in km² on the GRS80 ellipsoid; an
equal-area projection gives the same. Rows are named by their southern edge (`S30` = 30°S–29°S) and columns by their
western edge (`E141` … `E159`).

```
       41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59
S29     .  .  .  .  .  .  .  Q  Q  Q  Q  Q  Q  .  .  .  .  .  .
S30     N  N  N  N  N  N  N  N  N  N  Q  N  N  .  .  .  .  .  .
S31     N  N  N  N  N  N  N  N  N  N  N  N  N  .  .  .  .  .  .
S32     N  N  N  N  N  N  N  N  N  N  N  N  N  .  .  .  .  .  l
S33     S  N  N  N  N  N  N  N  N  N  N  N  .  .  .  .  .  .  .
S34     S  N  N  N  N  N  N  N  N  N  N  .  .  .  .  .  .  .  .
S35     V  V  V  N  N  N  N  N  N  N  N  .  .  .  .  .  .  .  .
S36     .  .  V  V  V  V  V  A  A  J  .  .  .  .  .  .  .  .  .
S37     .  .  .  V  .  V  V  V  N  N  .  .  .  .  .  .  .  .  .
S38     .  .  .  .  .  .  .  V  V  N  .  .  .  .  .  .  .  .  .
```

Key:

- `N` NSW only (70)
- `V` shared with Victoria, already published (14)
- `Q` shared with Queensland (7)
- `S` holds a strip of South Australia of 15 km² or more (2)
- `A` holds ACT land (2)
- `J` holds Jervis Bay Territory (1)
- `l` Lord Howe Island (1)
- `.` under 15 km² of NSW land

**NSW only (70):**

| Row | Cells |
|---|---|
| `S30` | E141–E150, E152, E153 |
| `S31`, `S32` | E141–E153 |
| `S33` | E142–E152 |
| `S34` | E142–E151 |
| `S35` | E144–E151 |
| `S37` | E149, E150 |
| `S38` | E150 |

**Shared with Victoria (14),** all published. NSW km² / Victorian km²:

| Cell | NSW / VIC km² |
|---|---|
| `S35E141` | 1,184 / 9,003 |
| `S35E142` | 5,045 / 5,143 |
| `S35E143` | 9,255 / 933 |
| `S36E143` | 2,317 / 7,750 |
| `S36E144` | 8,651 / 1,415 |
| `S36E145` | 8,900 / 1,167 |
| `S36E146` | 10,014 / 52 |
| `S36E147` | 9,875 / 192 |
| `S37E144` | 321 / 9,620 |
| `S37E146` | 330 / 9,611 |
| `S37E147` | 222 / 9,719 |
| `S37E148` | 8,372 / 1,569 |
| `S38E148` | 182 / 7,773 |
| `S38E149` | 2,945 / 3,666 |

`docs/states/VIC.md` section 5 has the same cells with their names and file sizes.

**Shared with Queensland (7).** NSW km² / Queensland km²:

| Cell | NSW / QLD km² |
|---|---|
| `S29E148` | 19 / 10,832 |
| `S29E149` | 3,467 / 7,383 |
| `S29E150` | 3,998 / 6,852 |
| `S29E151` | 854 / 9,996 |
| `S29E152` | 6,804 / 4,046 |
| `S29E153` | 4,653 / 1,364 |
| `S30E151` | 10,415 / 333 |

`S29E148` (Mungindi) is the new one: 18.6 km². The owner had agreed to it if the official boundary confirmed it.

**Holding a strip of South Australia (2):**

- `S33E141`: NSW 10,403 km², South Australia 18 km².
- `S34E141`: NSW 10,280 km², South Australia 26 km².

The border is not exactly on 141°E. It runs 62 m west of it near Cameron Corner and 268 m east of it at the Murray.
The council areas show the same drift, and near Cameron Corner the mapped dog fence follows it. So each cell from
`S30E141` down to `S34E141` holds a thin strip of South Australia: 0.5, 5.8, 10, 18 and 26 km². By the 15 km² rule the
last two are shared with it. `S33E141` is a close call: 12 km² by the council areas.

**The ACT and Jervis Bay Territory:**

- `S36E148`: NSW 8,889 km², ACT 1,177 km².
- `S36E149`: NSW 8,885 km², ACT 1,181 km².
- `S36E150`: NSW 4,208 km², Jervis Bay Territory 67 km².

**Up to 300 km² of NSW land (7):** `S32E159` 16 km², `S29E148` 19, `S38E150` 22, `S32E153` 52, `S38E148` 182,
`S37E147` 222 and `S35E151` 300. `S38E148` and `S37E147` are Victorian cells.

**Lord Howe Island** (`S32E159`) has 16.0 km² on this boundary, so it passes the rule. It is listed with
`"include": ["NSW"]` all the same: the owner decided that it stays in whatever it measures.

**Below the 15 km² rule:**

- `S29E141`–`S29E147`: 10–13 km² each. West of Mungindi the border runs 100–130 m north of 29°S.
- `S37E145`: 4.3 km², a Victorian cell. Not shared and not rebuilt: the sliver rule (core 12.2), decided by the owner on
  29 Dec 2026.
- `S30E140`: 2 km², west of 141°E near Cameron Corner.

**Against the first list** (23 December, on Natural Earth): `S29E148` came in, and no cell went out. NSW's land totals
801,633 km², against 802,517 km². Victoria's 40 cells stay the same 40, shared with the same states. This also corrects
two things that were written here before. No cell was said to be shared with South Australia, but two are. And Natural
Earth was said to put 35–36 km² of South Australia into each of those five cells, 300 m off the border. Measured again,
it draws the border on 141°E and puts 1 km² into each.

### 2.3 The names

The names of the 83 new cells were written by hand, like Victoria's. The longest has 36 characters. Each was checked on
29 December 2026, part by part (209 parts), for its spelling and its place in the cell:

- towns, in NSW's own list of 7,475 places;
- parks and reserves, in the state's reserve layer;
- rivers and lakes, in NSW Hydrography; the Barrier Highway, in the state's road layer;
- mountains, and places outside NSW, in OpenStreetMap.

The 14 shared cells keep the names they were published with.

### 2.4 The outline on the globe

NSW's outline in `src/shared/outlines.ts` is made like Victoria's: Natural Earth 1:10m, simplified to 0.01° (416
points), and Lord Howe Island (12 points). Along the common border it has Victoria's own 134 points, so the two meet
without a gap. The ACT and Jervis Bay Territory are inside it, because their cells are built with NSW. The app draws
it once NSW is marked built (section 6, step 9).

## 3. The source: NSW Hydrography

Measured on 23 and 29 December 2026. The counts are from 29 December 2026, 10:48–11:25 UTC, unless a line says
otherwise.

### 3.1 The services

| | |
|---|---|
| Lines, areas, points | `https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Water_Theme_multiCRS/FeatureServer` |
| Wetlands and flood flats | `https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Physiography_Category_multiCRS/FeatureServer`, layer 5 (DLSArea) |
| Custodian of both | Spatial Services, Department of Customer Service NSW |
| What they allow | `Query` only; JSON, GeoJSON or PBF; at most 2000 features per page; paging, ordering and counts work |

- **Do not use the service the starter named,** `NSW_Water_Theme/FeatureServer`. Its record is marked "RETIRING: This
  GDA94 service is scheduled for retirement" (record changed 17 Apr 2026). No end date was found. The service above
  is the replacement its record points to. All 8 layers have the same counts in both.

The layers:

| Id | Layer | Features | Use |
|---|---|---|---|
| 0 | HydroPoint | 312,781 | none: farm dams as points (312,281 man-made, 500 natural) |
| 1 | AncillaryHydroPoint | 10,009 | waterfalls, rapids and springs (1,305) |
| 2 | NamedWatercourse | 17,655 | none: the lines carry the names |
| 3 | FuzzyExtentWaterLine | 284 | none |
| 4 | Coastline | 939 | none: the sea comes from OSM |
| 5 | HydroLine | 2,712,467 | waterways |
| 6 | HydroArea | 468,057 | lakes, dams and river areas |
| 7 | FuzzyExtentWaterArea | 880 | none |
| Physiography 5 | DLSArea | 14,288 used | wet swamps (7,223) and flood flats (7,065) |

### 3.2 Downloading a cell

1. Ask for the count: `returnCountOnly=true`.
2. Ask for the pages: `resultOffset` 0, 2000, 4000 …, with `orderByFields=OBJECTID` and `f=geojson`.
3. Compare the rows with the count.

What the fetcher (`fetch` in `pipeline/hydro_nswhydro.py`) has to do, and does:

- **Use the same `inSR` and `outSR` (7844) for the count and the pages.** Otherwise the service moves the query box by
  about 1.5 m, and the two differ by a few features (1,180 against 1,182 in one test).
- **Count with `returnCountOnly`, not with statistics:** 26,810 against 26,809 lines at Sydney.
- **Read the body of every answer.** An error comes back as HTTP 200 with `{"error": …}` inside. It is retried, up to
  6 tries with longer and longer waits. If a layer stays incomplete, the build stops.

Measured, 4 pages at a time. Every download was complete: rows = count, no row twice.

| Cell | Lines | Areas | Time | GeoJSON |
|---|---|---|---|---|
| `S35E146` Griffith | 11,775 in 6 pages | 8,567 in 5 | 9 s | 15 MB |
| `S34E151` Sydney | 26,810 in 14 | 4,269 in 3 | 13 s | 27 MB |
| `S29E152` | 55,781 in 28 | 6,327 in 4 | 18 s | 44 MB |
| `S29E153` | 49,058 in 25 | 6,640 in 4 | 21 s | 43 MB |
| `S30E151` | 46,654 in 24 | 9,916 in 5 | 16 s | 39 MB |

- The 97 cells and `S37E145` are 1,727 pages of lines and areas: about 20 minutes in all at this speed.
- About 1,600 requests were sent on 29 December. None needed a retry.

**Position.** The data is stored in GDA94, and the service gives it in GDA2020. `outSR=7844` and `outSR=4326` give the
same coordinates (0.00 m apart). The shift from GDA94 is 0.4–0.7 m east and 1.3–1.5 m north (five places). Near
Corowa, Vicmap's points lie within 0.1 m of NSW's. So the two states' water fits together without any correction.

### 3.3 The fields and their counts

**HydroLine (5)**, by `classsubtype` and `hydrotype`:

| Line | Codes | Features |
|---|---|---|
| Natural watercourse | 1, 1 | 2,626,533 |
| Canal or drain | 1, 3 | 74,586 |
| Connector | 2, 0 | 11,009 |
| Undefined centreline | 1, 0 | 304 |
| Spillway | 1, 5 | 33 |
| Tunnel or siphon | 1, 6 | 2 |
| Race; shoreline | 1, 4; 3 | 0 |

- **`hierarchy` is Undefined on all 2,712,467 lines.** It is of no use.
- **`relevance` is the field that ranks a line.** NSW's own map styles use it. 1 is the most important:

  | `relevance` | 1–6 | 7 | 8 | 9 | 10 | 0 |
  |---|---|---|---|---|---|---|
  | Lines | 130,505 | 205,944 | 281,165 | 2,078,013 | 16,809 | 31 |

  What 10 means is not clear. At Corowa, Vicmap gives those lines (71 km) no rank.
- **Names:** `hydroname` and `hydronametype`, in capitals ("MURRAY", "RIVER"). The type is RIVER on 69,042 lines and
  CREEK on 312,485. There are 16,791 different names.
  - Some lakes hold the type inside the name ("LAKE GEORGE").
  - Five rivers have no type but RIVER in the name, on 502 lines: Edward River / Kolety, Endrick River / Beulee, The
    Branch River, River Lett, and South Channel Hunter River / Coquun.
  - Seven names are dual, such as "Wambuul / Macquarie River" (1,190 lines).
  - Two come out odd in proper case: "Cb'S Dam" and "Channel Channel", one area each.
- **`perenniality`** of the natural lines: 2,387,996 non-perennial, 238,515 perennial, 22 mainly dry. The file format
  has no place for it.

**HydroArea (6)**, by `classsubtype`, `hydrotype` and `perenniality`:

| Area | Codes | Features | ha |
|---|---|---|---|
| Natural waterbody, perennial | 1, 1, 1 | 4,276 | 228,845 |
| Natural waterbody, non-perennial | 1, 1, 2 | 1,023 | 88,607 |
| Natural waterbody, mainly dry | 1, 1, 3 | 3,786 | 438,965 |
| Man-made waterbody | 1, 2 | 438,872 | – |
| River area | 2, 1 | 19,865 | – |
| Canal or drain area | 2, 2 | 235 | – |

- There is no wetland type and no salt type.
- **`perenniality` says something about natural waters only.** Of the man-made waterbodies, 438,868 of 438,872 are
  "perennial", farm dams included. Of the river and canal areas, 15,094 are perennial, 3,447 non-perennial and 1,559
  mainly dry (129,958 ha; section 4.2).
- **Bays and harbours are natural waterbodies too:** Jervis Bay (12,376 ha), Port Stephens (11,494 ha, no name),
  Botany Bay (3,928 ha), Sydney Harbour (2,702 ha), Broken Bay (1,714 ha). Vicmap leaves such
  waters out (Mallacoota Inlet comes from OSM).

**DLSArea (Physiography 5)**, by `classsubtype`:

| Area | Code | Features | ha |
|---|---|---|---|
| Swamp, wet | 8 | 7,223 | 260,927 |
| Swamp, dry | 9 | 17,924 | 444,374 |
| Land subject to inundation (flood flats) | 2 | 7,065 | 5,012,793 |
| Mangrove | 3 | 596 | 4,920 |

The other codes are intertidal flats, sand, cliffs, rock and reefs. The dry swamps are nearly all in the far west
(4,518 of them in `S30E141`).

**AncillaryHydroPoint (1)**, by `ancillaryhydrotype`: 6 waterfall (907), 3 rapids (273), 4 spring (125). The name is
in `generalname`. The rest are dissipation points, bores, tidal limits, regulators, gauges, locks and a barrier
(8,704).

### 3.4 The mapping (`pipeline/hydro_nswhydro.py`), built 29 Dec 2026

| NSW | Class in the file |
|---|---|
| Centreline (natural or undefined) of a RIVER, outside the river areas | 0 river |
| Other centreline, outside the river areas | 1 stream |
| Centreline of a RIVER inside a river or canal area | 3 connector, shown from the same zoom as the river, up to zoom 13 |
| Other centreline inside one, `relevance` 1–6 | 3 connector, from zoom 9 to 13 |
| Other centreline inside one, the rest | left out: the area shows it |
| Canal, drain, race, spillway | 2 channel, never cut |
| Connector of a RIVER (a link where no channel is mapped) | 3 connector, shown from the same zoom as the river, up to zoom 13, as Vicmap's `connector_river` (section 4.9) |
| Other connector, tunnel, siphon, shoreline | left out, as Vicmap's other connectors |
| `relevance` 1–6; 7; the rest | hierarchy 2; 1; 0 |
| Waterbody, natural or man-made | 0 lake, with the perennial and the mainly dry ones marked as such (core 6.4) |
| River area, canal area | 2 river area, with the mainly dry ones marked as such (core 6.4) |
| Swamp, wet | 3 wetland |
| Swamp, dry | 2 river area, marked mainly dry: sand, under the creeks. The two in the state that have a name are 0 lake, marked mainly dry, so that the name shows (section 4.9) |
| Land subject to inundation | flood flats: not drawn |
| Mangrove; the other DLSArea codes | left out |
| Waterfall, rapids, spring | points 10, 11, 12 |

- **The ranks fit Vicmap's.** At Corowa both sources hold the same lines (3.6). Of the length Vicmap ranks, 86 % is
  High at `relevance` 1–6, 52 % at 7, and 3 % at 8–9.
- **A RIVER** is a line with that name type, or without a type but with RIVER in its name (3.3).
- **Centrelines inside river areas.** NSW types them as any other watercourse, so the adapter cuts each line where it
  enters or leaves a river area. Pieces under 5 m are dropped. Vicmap has two types for these lines:
  `connector_river`, which Victoria's adapter keeps, and `connector_stream`, which it leaves out. Three ways were
  compared on the screen:
  - all of them kept: thick ribs across the Hawkesbury where side creeks enter it, and loose dashes below zoom 9;
  - rivers only, as in Victoria: gaps in the creeks at zoom 10, for example in Urangeline Creek above Lake Urana;
  - **rivers and major creeks** (`relevance` 1–6): neither. This is what the adapter does.
- **Lines named RIVER** lie inside river areas for 100 % of their length at Griffith (208 km), 90 % at Corowa (61 km),
  66 % at Sydney (209 km) and 35 % in `S30E151` (799 km).
- **Salt** can come only from OSM (core 6.4), and only on a lake NSW does not call perennial.
- **At the sea,** NSW's harbours and river mouths can end short of OSM's coastline. So the adapter sets `join_sea`:
  where OSM has water between the two, they are stretched to the sea (core 6.4; section 4.5).

**The adapter on six cells** (29 Dec 2026; downloaded and mapped, not built). The downloaded rows equal the counts of
section 8 in every layer of every cell.

| Cell | Download | River / stream / channel / connector (km) | Left out inside river areas (km) | Lakes, of which mainly dry (ha) | River areas (ha) | Wetlands (ha) |
|---|---|---|---|---|---|---|
| `S35E146` Griffith | 12 s | 0 / 3,951 / 5,292 / 411 | 99 | 6,730, 803 | 4,105 | 4,456 |
| `S34E151` Sydney | 16 s | 70 / 8,890 / 76 / 255 | 389 | 31,597, 0 | 15,036 | 1,131 |
| `S36E146` Corowa | 15 s | 6 / 4,703 / 1,955 / 286 | 39 | 16,117, 11,015 | 2,505 | 8,861 |
| `S35E150` south coast | 27 s | 723 / 25,758 / 228 / 430 | 185 | 16,625, 0 | 4,739 | 5,606 |
| `S31E141` far west | 14 s | 0 / 10,937 / 221 / 13 | 3 | 11,865, 11,276 | 2,506 | 1,332 |
| `S34E143` Willandra | 7 s | 0 / 2,171 / 0 / 142 | 117 | 105,370, 105,086 | 38,521 | 29 |

The vector step of a build (`prepare_vectors.py`) also ran at Corowa, on the golden test's saved OSM extract. The 7,750
roads and 191 points are the same as with Vicmap. The water is 6,137 lines and 16,110 areas, 22 of them from OSM.

### 3.5 Scale and accuracy

Capture programmes (`capturesourcecode`):

| Programme | Code | Lines | Areas |
|---|---|---|---|
| Original 1:25 000 mapping | 1 | 41.6 % | 0.9 % |
| Standard Topographic Capture | 4 | 27.2 % | 96.9 % |
| Western Division | 9 | 13.1 % | 0.1 % |
| Hydrography Update | 29 | 8.7 % | 0.7 % |
| Geoscience Australia Topo Update | 22 | 6.1 % | 1.0 % |
| Original 1:50 000 mapping | 5 | 3.3 % | 0.2 % |
| Original 1:100 000 mapping | 6 | 171 lines | 3 areas |

- **Stated accuracy** (`planimetricaccuracy`): 49.7 % of the lines are within 10 m, 46.6 % within 15–20 m and 3.7 %
  worse. Of the areas, about 96 % are within 10 m. Section 8 gives the lines of each cell.
- **Tolerance: the same as Vicmap's,** 4 m for lines and 3 m for areas. That is inside the stated accuracy everywhere.
- **Ten cells have a quarter or more of their lines from 1:50 000 mapping:** `S37E146` 59 %, `S29E151` 58 %, `S34E148`
  37 %, `S30E151` 33 %, `S31E149` and `S32E149` 29 %, `S30E148` 27 %, `S32E148` and `S37E148` 26 %, `S38E148` 25 %.
- **Density.** 14 cells have more lines than the densest published file (`S37E147`, 88,673 lines, 6.06 MB). The most
  is 132,315, in `S31E152`. Raw lines get fewer when they are joined. Section 4.4 has the
  pilots' file sizes, and an estimate for that cell.

### 3.6 The same ground as Vicmap

The whole Corowa cell, `S36E146`. Vicmap: the layers saved on 29 December for the golden test. NSW: downloaded the
same day.

| | NSW Hydrography | Vicmap |
|---|---|---|
| Lines | 6,183, 7,074 km | 15,166, 7,122 km |
| Within 2 m of the other source | 99.3 % of the length | 98.6 % |
| Channels | 1,955 km | 1,948 km |
| Wetlands (NSW: wet swamps) | 8,861 ha | 10,827 ha (8,631 ha shared) |
| Flood flats | 7,250 ha | 9,441 ha (7,150 ha shared) |
| Lakes and dams | 16,116 ha | 13,618 ha (13,442 ha shared) |

- **They are the same lines.** Vicmap cuts them into more pieces. The starter's "121 against 268" counted pieces.
- **Mainly dry lakes.** NSW has 88 there (11,015 ha). Vicmap calls most of that area lake (8,358 ha) and the rest
  mostly wetland.

### 3.7 At the borders

| Where | Measured | Result |
|---|---|---|
| Victoria: the 14 shared cells and `S37E145` | features wholly more than 100 m outside NSW | 1 line (of 177,513) and 32 areas (of 56,903): it stops at the border |
| Queensland: the 7 shared cells | features wholly more than 1 km north of the border | no line; 304 areas, 254 ha, nearly all farm dams (257 of them in `S29E150`) |
| | lines more than 100 m north of the border | 7.7 km: nearly all of it the border rivers themselves (Macintyre, Dumaresq), and 0.6 km of the Narran River |
| ACT, more than 200 m inside its edge | features | 15,619 lines, 550 areas, 40 swamps, 19 flood flats, 12 waterfalls, rapids and springs: covered |
| Jervis Bay Territory | features outside NSW | 160 lines (76 km), 152 of them wholly; Lake Windermere (46 ha), Lake McKenzie (10 ha): covered |
| Lord Howe Island, `S32E159` | features in the cell | 110 lines, 7 areas, 5 swamps: covered |
| South Australia, along 141°E | lines in a strip 50–470 m west of 141°E, from 33.9°S to 29.6°S | 227 lines: the data runs past the border, so the strips of South Australia in the NSW cells are covered |

**The outline used to measure this** is the union of the 132 council areas in NSW's own `LocalGovernmentArea` layer
(`NSW_Administrative_Boundaries_Theme_multiCRS/FeatureServer/8`; same custodian and credit):

- it lies a median of 1 m from Queensland's official border line west of 151.5°E, and 15 m east of it (95 % within
  87 m);
- 96.8 % of the Murray's river area is inside it, so it follows the Victorian bank, as the border does;
- it leaves out the ACT (2,358 km²) and Jervis Bay Territory.

The official boundary chosen later that day is another dataset, which covers every state (section 2.1).

### 3.8 Licence and credit

- **CC BY 4.0.** The portal's terms (page changed 27 Oct 2026, clause 7.2) put its open data under CC BY 4.0 unless
  stated otherwise. The NSW Water theme page says CC BY 4.0 too.
- **The credit the record asks for,** the same on both services:

  > © State of New South Wales (Spatial Services, a business unit of the Department of Customer Service NSW). For
  > current information go to spatial.nsw.gov.au.

- **The credit in the app** (`src/shared/credits.ts`, since 29 Dec 2026) has that text, the licence, and "Changes:
  clipped to 1° regions, simplified (≤ 4 m) and re-encoded." The app's menu shows it from the next app version on. A
  region file carries it only if NSW's data is in it.
- **Beside OSM under the ODbL:** the licence is the same as Vicmap's, so the position is the same as for Victoria's
  files.
- **ACT-sourced features** (source 12) are 45 in all: 2 lines, 20 areas and 23 points. They come under the same terms.
- **Where "CC BY 3.0 AU" comes from:** the product sheets of May 2018 for Hydro Line and Hydro Area. They also ask
  for the extraction date on derived products, and for Spatial Services' intellectual property to stay "unchanged,
  maintained and preserved" on cloud platforms. The current terms do not repeat either. Our files carry the fetch date
  anyway (`meta.sources`).

### 3.9 Update dates, outages and the recovery check

Features by the year of their `lastupdate`:

| Year | Lines | Areas |
|---|---|---|
| 2010–2011 | 2,537,250 | 14,217 |
| 2012–2018 | 153,508 | 66,280 |
| 2019–2022 | 20,927 | 201,432 |
| 2023 | 66 | 3 |
| 2024 | 250 | 27,082 |
| 2025 | 441 | 159,037 |
| 2026 | 25 | 6 |

- **The lines hardly change:** 94 % are as loaded in 2010–2011. The newest is from 4 Dec 2026.
- **The areas were refreshed in 2017–2025,** mostly farm dams. The newest is from 27 Oct 2026.
- **The layer with the wetlands and flood flats is old:** 97 % of it is from 2010; 5 areas have changed since the
  start of 2021.

**Notices.** Outages are shown on the custodian's status page, <https://spatialnsw.instatus.com>. The portal's terms also
promise a notice on its home page, and its service level at least five business days' notice of planned work.

**Outage history** of the portal, from the status page (October to 29 December 2026):

- 99.94 % up;
- 12 outages, 2.7 hours in all; the longest was 0.8 hours (10 Dec 2026);
- 1,966 slow spells, 1,111 hours in all, the longest 11.3 hours. One was open during this survey, and no request
  failed.

**Recovery check.** Compare the counts of a cell with section 8, using the same query.

## 4. Survey (core 13.4)

Finished on 29 December 2026.

### 4.1 The six answers

| # | Question | Answer (29 Dec 2026) | Details |
|---|---|---|---|
| 1 | Licence and attribution | CC BY 4.0, the same as Vicmap. The credit text is known. The 45 ACT-sourced features come under the same terms. "3.0 AU" is from sheets of 2018. | 3.8 |
| 2 | Access | Works: 2000 per page, counts match the rows in every test, 9 to 21 seconds for each of 5 cells. The service the starter named is being retired; its replacement gives GDA2020, which fits Vicmap within 0.1 m. | 3.1, 3.2 |
| 3 | Scale and accuracy | 96 % of the lines are stated within 20 m, and half of all lines within 10 m. The tolerance stays 4 m for lines and 3 m for areas. | 3.5, 8 |
| 4 | Classes | All found but salt. `relevance` ranks the lines, since `hierarchy` is empty. Wetlands and flood flats are in a sister service. Waterfalls, rapids and springs are in layer 1, not in HydroPoint. | 3.3, 3.4 |
| 5 | Coverage at the border | It stops at the Victorian and the Queensland border. It covers the ACT, Jervis Bay Territory and Lord Howe Island. | 3.7 |
| 6 | Cadence, outages, recovery | The lines hardly change (25 in 2026). There is a status page. 12 outages since October, the longest 0.8 hours. Counts per cell are kept for the recovery check. | 3.9, 8 |

### 4.2 The owner's decisions

Asked after the survey. The owner agreed to all the proposals on 29 December 2026.

1. **Mainly dry lakes get a look of their own.** They are 3,786 lakes, 438,965 ha: 58 % of NSW's natural lake area, in
   58 cells. Examples are Garnpung Lake (38,807 ha) and Lake Mungo (12,237 ha). They are drawn sand with a grey-blue
   shore, and "(dry)" follows the name. The published files still draw the ones they reach as blue water: all 36,087 ha
   in `S35E143`, for example Pitarpunga Lake (8,237 ha), which a road crosses. That changes when the 14 shared cells
   are rebuilt (section 6, step 7).
2. **Coastal lakes stay blue.** The shared rule draws a lake as a grey salt lake where OSM's salt water covers at
   least half of it. In NSW that would have been 21 natural lakes: 19 on the coast (16,579 ha, such as Lake Macquarie,
   10,647 ha, and Lake Illawarra, 3,515 ha) and 2 inland (605 ha, such as Pimpara Lake). NSW's data calls the 19
   perennial, so they stay blue. The 2 inland ones are mainly dry, and stay salt. Checked over the whole state: the
   only other waters the rule changes are 5 small man-made ones (3 ha in all).
3. **Wetlands and flood flats come from the sister service** (3.1). Without it NSW has no wetlands. The dry swamps
   (17,924; 444,374 ha) were left out at first. The owner changed that on 30 December 2026, when section 4.8 showed what
   it means in the far west: they are drawn since then (section 4.9).
4. **`S29E148` (Mungindi) follows the 15 km² rule:** it has 18.6 km² of NSW on the official boundary, against 4.4 km² in
   Natural Earth. So it is the 97th cell, shared with Queensland (section 2.2).
5. **Mainly dry river areas look like the dry lakes.** Asked and agreed later the same day. They are 1,559 areas,
   129,958 ha, in 46 cells. The biggest is not a river but a chain of dry lakes on Willandra Creek: 38,429 ha in
   `S34E143`, among dry lakes. They are drawn sand, with the creek's line on top. River areas have no name label, so
   nothing says "(dry)". The pilots have none.

### 4.3 What failed or was not done

- **Vicmap's service did not answer** (HTTP 504) at any of the tries from 10:55 UTC on. So the comparison in 3.6
  uses the Vicmap layers saved the same day for the golden test. The service is needed again for the 14 shared
  cells.
- **Not reachable on the day:** data.gov.au (back on 4 Jan 2027, by its notice), the ABS boundary service, and the
  SEED portal's page for this dataset.
- **The ABS boundary could not be compared** with the one that was chosen (section 2.1).
- **Not tested by the survey:** a download from GitHub's machines, where the Regions workflow runs. The first publish
  showed that it works (section 4.6).
- **Not measured by the survey:** the size of a NSW file. The pilots gave it (section 4.4).

### 4.4 The two pilot cells, built locally on 29 Dec 2026

The table and the checks are of the files built locally. Those that were published on 30 December are the same but for
a day of street edits in the Sydney cell (section 4.6). The local ones use the OSM extract of 2026-12-29T00:51:57Z and
NSW Hydrography fetched the same day. Every layer came with the count of section 8. Sydney was built again on 30
December, with the land strips at the sea closed (section 4.5). The table shows that file.

| | `S35E146` Griffith | `S34E151` Sydney |
|---|---|---|
| File | 3,372,304 bytes | 4,037,112 bytes |
| Terrain, vectors, names (bytes) | 2,864,525, 479,880, 11,289 | 2,092,360, 1,803,788, 124,503 |
| Build time and memory (both at once) | 1 min 16 s, 3.0 GB | 2 min 17 s, 3.9 GB |
| Heights | 102.5 to 469.4 m | -19.3 to 649.6 m |
| Roads, tracks and paths | 12,704, 7,086 km | 260,497, 22,413 km |
| Water lines | 10,473, 9,635 km | 21,346, 9,236 km |
| Channels among them | 6,019, 5,282 km | 320, 71 km |
| Lakes | 8,301, 7,109 ha | 3,780, 31,514 ha |
| River areas | 114, 4,088 ha | 395, 14,986 ha |
| Wetlands | 74, 4,441 ha | 133, 1,126 ha |
| Sea | none | 53 pieces, 587,921 ha |
| Points | 240 | 6,605 |

**Size.** Griffith is close to its neighbour Corowa (`S36E146`, 3,277,688 bytes). Sydney is about half of Melbourne's
two cells (`S38E145` 8,011,320 and `S38E144` 7,219,808 bytes): 57 % of it is sea. In these files and in `S37E145` one
point of a line or an outline takes 1.7 to 2.1 bytes. So `S31E152`, the cell with the most water lines, should come to
about 5 to 8 MB. That is an estimate.

**The checks of core section 10:**

- **Self-check:** passed in both, with the terrain within 1 m.
- **Edge with Corowa:** the terrain differs by 0.25 m at most, at 3,601 posts. All roads join, 32 of 32 and 30 of 30. Of
  the 44 water ends on the edge, 24 join. The other 20:
  - 12 are lines that stop 8.6 to 60.8 m short of the edge in the published Corowa file (5 streams, 7 channels).
  - 8 are centrelines inside river areas, which the Corowa file does not have as lines. On Yanco Creek (5) the river
    areas themselves meet on the edge. On Old Man Creek (3) Corowa's river area stops 13 to 22 m short, like its lines.
  - So 15 small gaps show on this edge when zoomed in. They can only close when `S36E146` is rebuilt with NSW's water
    (section 6, step 7).
  - Corowa has one end without a partner, Muddy Creek. NSW draws the creek as a river area there, and the two meet.
- **Sea:** 26 known places for `S34E151` are now in `tools/checks/osm_sea.py`. All 26 are right, in the extract and in
  the file. The harbour is not sea: OSM closes the coastline at the Heads.
- **Dry lakes:** Griffith has 10 mainly dry lakes (800 ha). The one with a name, Mejum Swamp, is labelled from zoom 11.
- **Summits** with a mapped height, against the terrain: at Griffith 22 of 23 are within 10 m and all within 25 m, at
  Sydney 31 of 47 within 10 m and 46 within 25 m. Sydney's lowest point is the old brick pit at Olympic Park.
- **In the app:** more than 40 views and 4 routes, one of them across the edge into Corowa. 0 external requests.
- **NSW's shorelines look up to date.** In the Sydney cell 9.9 km of roads and paths lie more than 15 m inside NSW's
  water without a bridge, in 61 places. The longest are a track across Mannering Lake, wharves and marinas. Griffith
  has 0.1 km.
- **Not run:** the Android checks. Speed on a phone is not measured.

**What the pilots showed.** Three things. The first is fixed. The other two wait for the owner's decision, since the
app is shared code:

1. **A strip of land colour lay across the mouth of Sydney Harbour.** NSW's harbour ends up to 63 m short of the line
   where OSM's sea begins, along 2.2 km. Closed on 30 December, with the other strips of the coast: section 4.5.
2. **The names of the big rivers do not show.** On the Murrumbidgee and on Melbourne's Yarra the name was on screen in 0
   of 6 views, at zoom 12 and at zoom 13. At zoom 12 the rivers wind too tightly: a name may bend 30° at most, and with
   that limit off it shows in 3 of 6 views. From zoom 13 the app leaves the name out where a river is drawn as an area.
   The names are in the files, so this is a change to the app alone. No fix was tried.
3. **Small brown rings lie on the harbour** along its steep shores. They are 0 m contour lines, from small bumps in the
   terrain model. The app draws the sea over the contour lines but lakes under them, and NSW's harbours are lakes. With
   the lakes drawn over the lines the rings are gone (tried in a running app only). This too is the app alone.

**Harbours held as lakes look right otherwise:** they carry their names (Sydney Harbour, Middle Harbour, North Harbour,
Botany Bay, Broken Bay, Brisbane Water, Lake Macquarie, Tuggerah Lake). Lakes are a slightly stronger blue than the sea,
so a faint change of blue marks the Heads. A thin line shows where one named water ends and the next begins.

### 4.5 The land strips at the sea, closed on 30 Dec 2026

The map takes the sea from OSM, and the harbours and rivers from NSW. OSM draws its coastline straight across a
harbour or a river mouth, and NSW's water can end short of that line. What lies between was drawn as land.

**The rule** (core 6.4, `stretch_to_sea` in `pipeline/hydro.py`): where OSM has water between the two, NSW's lake or
river area is stretched to the sea. A source's adapter switches it on, and only NSW's does. The owner agreed to it on
29 December 2026.

**The whole coast was measured,** 18 cells, with and without the rule, on the pilots' OSM extract and NSW's data of
the same day. A strip counts from 6 m wide and 100 m². 14 cells have strips; `S31E152`, `S32E159`, `S34E150` and
`S38E150` have none.

| Cell | Strips | ha | The biggest (ha) |
|---|---|---|---|
| `S29E153` | 3 | 0.48 | Mooball Creek 0.2 |
| `S30E153` | 4 | 7.61 | Corindi River 3.8, Station Creek 2.4 |
| `S31E153` | 14 | 57.47 | Moonee Creek 24.6, Nambucca River 14.2 |
| `S32E152` | 3 | 3.45 | Manning River 3.2 |
| `S32E153` | 1 | 1.38 | Korogoro Creek |
| `S33E151` | 2 | 0.86 | Hunter River 0.8 |
| `S33E152` | 3 | 2.00 | Khappinghat Creek 1.8 |
| `S34E151` | 7 | 10.37 | Sydney Heads 9.2 |
| `S35E150` | 3 | 1.84 | Lake Illawarra 1.2 |
| `S35E151` | 3 | 23.26 | Port Hacking 23.2 |
| `S36E150` | 10 | 11.04 | Durras Lake 6.4, Tabourie Creek 2.7 |
| `S37E149` | 3 | 0.63 | Nelson Lagoon 0.4 |
| `S37E150` | 3 | 4.34 | Tuross Lake 3.9 |
| `S38E149` | 6 | 2.52 | Nadgee River 1.5 |
| **All** | **65** | **127.26** | |

**With the rule:**

- **No strip is left between the two waters.** Of the 127.26 ha, 126.19 ha is now water. The other 1.07 ha is still
  land, along the banks:
  - 0.48 ha is two pieces up to 20 m wide, at Patonga Creek (0.33) and Korogoro Creek (0.15). They lie 105 and 388 m
    from the sea. NSW draws many banks a little differently from OSM, and the rule leaves them alone.
  - 0.59 ha is slivers under 5 m wide.
- **17 thin lines of land are left where the two waters meet** (13 before), all under 5 m wide, since the rule leaves
  alone what is under 6 m. The biggest is the thin end of the strip at Swansea: 4.5 m wide and 69 m long.
- **67 outlines change** in the 14 cells. None is added and none is removed.
- **No strip reaches a cell edge.** The nearest is 91 m away (Cararma Creek, `S36E150`).
- **Some mouths are closed by sand at times,** as lagoon mouths on this coast are (Narrabeen Lagoon, Durras Lake). OSM
  draws them open, so the map now does too.
- **`S38E149` is shared with Victoria.** It was measured with NSW's water alone.

**Sydney, built again** (locally): 4,037,064 bytes before, 4,037,112 after.

- 8 of 4,361 outlines change. Sydney Harbour goes from 2,709.4 to 2,720.1 ha, Narrabeen Lagoon from 229.6 to 230.2 ha,
  and the other six by less than 0.2 ha each.
- One creek line of 21,347 is joined to its neighbour. The roads, the points, the sea and the terrain are identical.
- The 26 known sea places are right, in the extract and in the file. 0 external requests.

**Griffith** comes out identical, and so do the 5 golden cells.

**Two faults in the first version of the rule** were found on the way. Both are fixed and have a test:

- In `S38E149` it followed the Genoa River inland for 52 km and drew 328 ha: OSM has that river as an area, NSW as a
  line. Now it closes nothing more than 1 km from the sea. The real strips reach 0.7 km at most.
- Where both maps have a line of land under 3 m wide between a strip and the state's water, the strip could have been
  joined to a lake elsewhere. This happened in none of the cells.

**Victoria has such strips too.** Its two coastal cells in the golden test were measured: `S39E144` has 5 (3.75 ha,
the largest at Barwon Heads, 2.53 ha), and `S39E140` has 1 (the Glenelg's mouth at Nelson, 4.90 ha). Its other coastal
cells were not measured. The rule is off for Vicmap, so Victoria's files stay as they are. Switching it on would
change the golden files, and Victoria's coastal cells would have to be built again. That is the owner's decision.

### 4.6 The first publish, 30 Dec 2026

The owner agreed to publish the two pilot cells, `S35E146` and `S34E151`. Regions run #56 (52662854314) did it from
this session's branch at commit `0e29261`, in 4 min 35 s: 85 s for the OSM download, 128 s for building both cells.

- **Before the build:** 105 pipeline tests passed, and the golden test gave 5 of 5 cells identical.
- **NSW's service answered GitHub's machines** at the first try. Every layer came with the count of section 8.
- **The release** went from 41 to 43 files, and the index from 40 to 42 entries. The 40 Victorian files (id, size, date,
  digest) and their index entries are unchanged. No region file was replaced.
- **The files,** downloaded again, equal their index entries (SHA-256):

| | Local pilot | Published | What differs |
|---|---|---|---|
| `nsw_S35E146.topo` | 3,372,304 bytes | 3,372,304 bytes | the dates in the header; terrain, vectors and names are byte for byte the same |
| `nsw_S34E151.topo` | 4,037,112 bytes | 4,037,168 bytes | the dates, and streets: the OSM extract is 20.5 hours newer (2026-12-29T21:22:51Z). 19 pieces changed or went and 38 came (260,497 to 260,516), most of them at Erina and on the Parramatta Valley Cycleway. Terrain, names, water, areas and points are the same |

- **Checked on the published files:**
  - the edge with Corowa is as in section 4.4: roads 32 of 32 and 30 of 30, terrain within 0.25 m, 20 of 44 water ends
    not joined;
  - 26 of 26 sea places right, and the 8 land strips of section 4.5 closed;
  - both files open in the app of this branch and in the code of the public app (0.1.26), with 0 external requests.
- **Not run:** the Android checks.
- **The run also** renamed the release from "Victoria regions (v1)" to "Australia regions", and created the prerelease
  `regions-archive`, which stayed empty until section 4.9.

**After the publish, the same day, with the owner's agreement:**

1. **The cells are marked as built:** `built: true` on the state and `builtBy: "NSW"` on both cells. From now on a run
   fits new neighbours to these two. The next app version shows 42 cells on the globe, highlights all of New South Wales
   and says "Victoria and New South Wales".
2. **One line of a shared test changed with the mark.** `test_victoria_keeps_its_40_cells_and_file_names` in
   `pipeline/test_zones.py` said that every built cell is Victoria's. Now it says that Victoria's 40 come first. It
   still fails when a Victorian cell loses its mark, changes its state or its file name, when a new cell is listed among
   them, and when a 41st is marked as Victoria's (all five tried). The golden test gives 5 of 5 cells identical.
3. **The release's text** in `pipeline/RELEASE_NOTES.md` names both states and has NSW's credit. The text on GitHub is
   still the old one, for Victoria alone: GitHub refused the edit, since this session may not change a release (HTTP
   403), and the Regions workflow sets only the title. The owner has to paste the new text there.
4. **A pull request** (#1) handed the work back now, not after the shared cells as first planned. The app and the
   download page are built from the default branch, and two of New South Wales's files are public. The owner merged it
   on 30 Dec 2026, 02:52 UTC (`be8a7d4`).

**The app and the page,** App run #27 from the default branch, started by hand after the merge (30 Dec 2026, 02:53 to
03:03 UTC):

- **App 0.1.27** (4,709,506 bytes): browser done-check 18 of 18, Android 18 of 18. The app inside the public APK is
  the same as this branch's local build. It draws the 10 dry lakes of the Griffith cell (800 ha) sand, Mejum Swamp
  among them; 0.1.26 drew them blue. Its menu shows NSW's credit, and it says "Victoria and New South Wales".
- **The download page** lists 42 cells (40 before), names both states and has both credits.
- **One small side effect:** the welcome line is longer with a second state. On the Android test phone it takes three
  lines (two before), and the last button of the menu, "Back to globe", is cut off at the bottom until one scrolls.
  Only the menu at launch has this line. A shorter text would fix it: shared code, for the owner to decide.

**Not changed:** `README.md` and `CLAUDE.md` still describe Victoria as the only state built.

### 4.7 The first 20 inland cells, 30 Dec 2026

The owner agreed to build and publish 20 cells in one run: `S33E141` to `S33E148`, `S34E141` to `S34E148`, `S35E144`,
`S35E145`, `S35E147` and `S35E148`. They fill the block between Victoria's cells, the Griffith pilot and 32°S.
`S33E141` and `S34E141` are the two cells with a strip of South Australia (section 5). None was published before, so
no file was replaced.

**A trial came first,** because a published file may only be replaced with the owner's agreement. All 20 were built in
this session's container and checked before the run: 20 of 20 in 5 min 46 s, up to four at a time, 68,367,552 bytes.

**The run:** Regions run #57 (52670822069) from this branch at commit `c1f6b5e`, 03:25 to 03:41 UTC. The OSM download
took 2 min 34 s, the 20 cells 11 min 18 s, and the whole run 15 min 30 s.

- **Before the build:** 105 pipeline tests passed, and the golden test gave 5 of 5 cells identical.
- **NSW's service:** every layer of every cell came with the count of section 8, at the first try.
- **The release** went from 43 to 63 files, and the index from 42 to 62 entries. The 42 region files that were there
  (id, size, date, digest) and their index entries are unchanged.
- **The files,** downloaded again, equal their index entries (SHA-256), 20 of 20.
- **Against the trial:** the OSM extract is 20.5 hours newer (2026-12-29T21:22:51Z, the same as the pilots'). In 19
  files terrain, vectors and names are byte for byte the same. In Dubbo's (`S33E148`) 14 pieces of road, 0.30 km on
  the Newell Highway's bridges, have another name or none. All 20 have the size of the trial's.

| Cell | Bytes | Roads and tracks | Waterways | Water areas | Of these mainly dry | Points |
|---|---|---|---|---|---|---|
| `S33E141` | 2,979,776 | 396, 645 km | 16,921, 10,144 km | 971, 6,175 ha | 164, 2,936 ha | 18 |
| `S33E142` | 3,330,744 | 553, 908 km | 4,613, 3,935 km | 885, 73,100 ha | 115, 20,021 ha | 31 |
| `S33E143` | 2,816,624 | 154, 701 km | 5,123, 3,038 km | 963, 37,605 ha | 201, 30,105 ha | 5 |
| `S33E144` | 3,515,736 | 312, 826 km | 3,794, 2,207 km | 1,081, 28,457 ha | 113, 27,259 ha | 5 |
| `S33E145` | 4,059,952 | 297, 1,004 km | 7,022, 6,800 km | 899, 2,352 ha | 88, 1,766 ha | 19 |
| `S33E146` | 3,888,336 | 1,048, 1,841 km | 8,726, 8,593 km | 3,015, 1,573 ha | 23, 117 ha | 18 |
| `S33E147` | 3,313,296 | 2,898, 3,553 km | 4,447, 5,454 km | 9,000, 9,049 ha | 19, 979 ha | 59 |
| `S33E148` | 4,446,672 | 12,151, 5,568 km | 15,697, 14,127 km | 13,592, 7,679 ha | 6, 56 ha | 228 |
| `S34E141` | 3,324,760 | 455, 1,219 km | 6,644, 3,176 km | 1,475, 56,567 ha | 283, 40,034 ha | 14 |
| `S34E142` | 3,558,856 | 319, 1,224 km | 3,563, 2,375 km | 905, 26,074 ha | 51, 8,063 ha | 4 |
| `S34E143` | 2,976,816 | 377, 1,110 km | 4,810, 2,304 km | 1,216, 143,416 ha | 121, 143,108 ha | 34 |
| `S34E144` | 2,104,528 | 248, 973 km | 1,835, 3,266 km | 2,186, 60,763 ha | 268, 38,965 ha | 12 |
| `S34E145` | 2,865,928 | 1,129, 2,042 km | 3,698, 4,578 km | 2,447, 27,032 ha | 154, 5,994 ha | 39 |
| `S34E146` | 3,312,152 | 3,187, 3,830 km | 5,221, 5,784 km | 6,806, 10,642 ha | 14, 407 ha | 104 |
| `S34E147` | 3,302,744 | 5,258, 4,861 km | 5,964, 7,104 km | 10,840, 29,027 ha | 73, 11,097 ha | 112 |
| `S34E148` | 4,712,280 | 11,567, 6,156 km | 17,633, 14,885 km | 18,214, 7,624 ha | 2, 65 ha | 276 |
| `S35E144` | 2,475,264 | 1,094, 1,435 km | 9,297, 8,728 km | 4,029, 62,240 ha | 160, 22,833 ha | 59 |
| `S35E145` | 2,673,112 | 1,778, 2,445 km | 8,252, 8,640 km | 4,488, 54,653 ha | 237, 16,848 ha | 51 |
| `S35E147` | 3,666,024 | 6,754, 5,966 km | 9,995, 9,473 km | 16,454, 3,875 ha | 6, 22 ha | 118 |
| `S35E148` | 5,043,952 | 8,519, 5,280 km | 25,021, 18,225 km | 17,413, 7,903 ha | 0, 0 ha | 201 |
| **All 20** | **68,367,552** | **58,494, 51,585 km** | **168,276, 142,836 km** | **116,879, 655,803 ha** | **2,098, 370,676 ha** | **1,407** |

The table shows the files of this run. 12 of them were replaced later the same day (section 4.9).

Heights go from −22.1 m to 1,394.3 m, and the terrain is within 1 m everywhere. The −22.1 m is right: it is the open
pit of the Cowal gold mine (147.407°E, 33.637°S, `S34E147`).

**The edges,** checked on the published files: 38, of them 31 between New South Wales cells and 7 with Victoria.

- **Terrain:** no step is over the tolerance. The largest is 0.999 m between New South Wales cells and 0.25 m at
  Victoria's.
- **Roads:** 644 of 645 crossings join. The one that does not is Wilesmiths Lane (`S35E147` to `S35E146`, 146.97732°E,
  34.25822°S). It leaves the Griffith cell for exactly two points, and the encoder protects the points at an edge only
  where a piece of road ends there, so Griffith's file has dropped this one. The two files do share the lane's next
  point (147.00226°E), and a route over the lane works (3.09 km). Not changed: shared code, and a frozen edge rule.
  Four more routes were planned across edges in the public app, three of them into Victoria (Coolamon Road, Cobb
  Highway and Hatfield Penarie Road): all pass.
- **Waterways between New South Wales cells:** all 1,143 ends join.
- **Waterways at Victoria's edges:** 121 of 248 ends join, 127 do not:
  - 91 old lines stop 2 to 88 m short of the edge, half of them within 25 m. 88 of them are on one edge, `S35E147`
    with `S36E147`: Houlaghans, Claris, Billabong, Wantiool, Gap and Reedy Creek, and others without a name;
  - 21 are centrelines inside water areas, where no gap shows;
  - 15 have no old line within 100 m.
- **Lakes and river areas between New South Wales cells:** 464 stretches of water lie on an edge, counted from both
  sides. 446 have water on the other side, all with the same look. The other 18 are 17 to 44 m wide, where a dam or a
  creek ends at the edge.
- **Lakes and river areas at Victoria's edges:** 82 of 90 stretches have water on the other side. But at 16 places
  (16.9 km of edge) a lake is sand on the new side and blue on the old. The widest is a lake without a name at
  143.514°E, 34°S: 2,571 ha of sand against 3,149 ha of blue, on 6.3 km. The old files hold Vicmap's water, which does
  not say that these lakes are mainly dry. Of the 8 stretches without a partner, 7 are on the new side and 31 to 159 m
  wide. The eighth is a river area of 71 ha in the old file `S35E143` that ends straight at the edge, at 34.088°S;
  NSW's data has no water there.

The gaps and the two colours can only go when the 14 shared cells are rebuilt with NSW's water (section 6, step 7).

**Seen on the way:**

- Lake Wyangala stops 86 m south of the edge between `S34E148` and `S35E148`. That is right: the rest of its southern
  arm lies east of 149°E, in `S34E149` and `S35E149`, which were built later that day (section 4.11).
- `tools/checks/salt-lakes.mts` calls 2 of the 2,098 mainly dry pieces BAD (`S35E144` and `S35E145`). Both are drawn
  right. The tool looks for an unnamed lake at the middle of its box, and in a winding lake that point is dry land.
  Tested on the bank, all 2,098 are right. Not changed: a shared tool.
- On a phone-sized screen the app writes a cell's name twice when the cell lies on two map tiles: seen at zoom 8.2 in
  `S35E145`, and in Victoria's `S38E145` too, so it is not new. Not changed: shared code.
- **Not run:** the Android checks with these cells.

**After the publish, the same day:** the 20 cells carry `builtBy: "NSW"` in the catalogue. The owner merged the marks
into the default branch with pull request #2 (30 Dec 2026, 05:32 UTC, `b79bac4`). So the catalogue has 62 built cells:
Victoria's 40 and 22 of New South Wales. Later runs fit their cells to these. With the marks, 105 pipeline tests, the
golden test (5 of 5 cells identical, here and on GitHub), 47 app tests, the type check and the browser done-check (18
of 18) pass.

**The download page** was refreshed as `CLAUDE.md` asks, by App run #28 (52673177990) from the default branch, 03:42
to 03:50 UTC. It lists 62 files (42 before). The run made app 0.1.28 (4,709,506 bytes; browser 18 of 18, Android
18 of 18), whose 7 web files are those of 0.1.27, because the marks were not merged yet: its globe shows 42 cells as
built. Two new files (`S33E148` and `S34E143`), downloaded through the page's own links, equal the index and open in
it.

**The app with the marks** is 0.1.29 (4,709,518 bytes; browser 18 of 18, Android 18 of 18), made by App run #29
(52687614064), started by hand after the merge, 05:33 to 05:40 UTC. Its globe shows all 62 built cells, and the app
inside the public APK is the same as this branch's local build.

### 4.8 The next 24 inland cells, 30 Dec 2026

The owner agreed to build and publish 24 cells in one run: `S30E141` to `S30E148`, `S31E141` to `S31E148` and
`S32E141` to `S32E148`. They fill the land between row `S33` and the Queensland border at 29°S. The three cells at
141°E have slivers of South Australia of 0.5, 5.8 and 10 km² (section 2.2). None was published before, so no file was
replaced.

**A trial came first,** as for the first 20. All 24 were built in this session's container and checked before the run:
24 of 24 in 6 min 13 s, up to four at a time, 81,992,144 bytes.

**The run:** Regions run #58 (52694147065) from this branch at commit `d21e225`, 06:23 to 06:47 UTC. The OSM download
took 3 min 3 s, the 24 cells 19 min 56 s, and the whole run 24 min 42 s.

- **Before the build:** 105 pipeline tests passed, and the golden test gave 5 of 5 cells identical.
- **NSW's service:** every layer of every cell came with the count of section 8, at the first try.
- **The release** went from 63 to 87 files, and the index from 62 to 86 entries. The 62 region files that were there
  (id, size, date, digest) and their index entries are unchanged.
- **The files,** downloaded again, equal their index entries (SHA-256), 24 of 24.
- **Against the trial:** the OSM extract is 20.5 hours newer (2026-12-29T21:22:51Z, the same as the first 20's). In
  all 24 files terrain, vectors and names are byte for byte the same. Only the date of the build, the date of the
  extract and the checksum differ.

| Cell | Bytes | Roads and tracks | Waterways | Water areas | Of these mainly dry | Points |
|---|---|---|---|---|---|---|
| `S30E141` | 3,500,856 | 360, 1,280 km | 35,991, 19,093 km | 557, 5,801 ha | 28, 2,452 ha | 36 |
| `S30E142` | 2,666,776 | 469, 1,267 km | 15,174, 10,231 km | 452, 7,332 ha | 28, 5,179 ha | 31 |
| `S30E143` | 3,081,952 | 462, 1,429 km | 3,296, 4,225 km | 633, 2,355 ha | 21, 1,870 ha | 0 |
| `S30E144` | 3,362,056 | 362, 932 km | 4,702, 5,131 km | 904, 16,854 ha | 293, 14,192 ha | 11 |
| `S30E145` | 3,581,872 | 316, 903 km | 4,572, 4,834 km | 1,431, 11,133 ha | 457, 8,164 ha | 11 |
| `S30E146` | 3,412,248 | 670, 1,216 km | 6,667, 6,293 km | 1,632, 5,919 ha | 173, 4,115 ha | 28 |
| `S30E147` | 2,989,776 | 745, 1,292 km | 4,649, 5,750 km | 1,725, 23,135 ha | 2, 3,744 ha | 32 |
| `S30E148` | 3,063,408 | 509, 1,444 km | 4,955, 7,170 km | 2,688, 8,308 ha | 10, 25 ha | 10 |
| `S31E141` | 3,230,472 | 75, 603 km | 18,202, 11,110 km | 744, 16,112 ha | 197, 11,229 ha | 12 |
| `S31E142` | 3,261,880 | 201, 742 km | 25,742, 17,600 km | 1,636, 19,776 ha | 633, 13,178 ha | 12 |
| `S31E143` | 3,104,160 | 419, 708 km | 16,451, 12,350 km | 1,503, 23,505 ha | 190, 12,743 ha | 16 |
| `S31E144` | 3,242,648 | 112, 626 km | 6,193, 5,240 km | 1,814, 37,603 ha | 458, 20,399 ha | 11 |
| `S31E145` | 3,931,312 | 1,032, 1,353 km | 7,300, 6,588 km | 1,170, 7,439 ha | 35, 1,621 ha | 58 |
| `S31E146` | 3,957,896 | 251, 843 km | 2,981, 3,938 km | 1,262, 2,913 ha | 5, 142 ha | 25 |
| `S31E147` | 3,291,552 | 503, 1,404 km | 9,574, 8,658 km | 3,173, 38,545 ha | 14, 216 ha | 13 |
| `S31E148` | 2,912,440 | 2,244, 2,844 km | 3,849, 6,791 km | 3,786, 3,894 ha | 26, 365 ha | 44 |
| `S32E141` | 3,836,888 | 4,438, 1,527 km | 82,658, 27,517 km | 776, 1,787 ha | 3, 86 ha | 168 |
| `S32E142` | 3,191,472 | 302, 804 km | 19,272, 12,291 km | 619, 5,315 ha | 16, 612 ha | 36 |
| `S32E143` | 2,987,160 | 744, 958 km | 5,215, 5,163 km | 957, 21,984 ha | 65, 11,331 ha | 23 |
| `S32E144` | 3,810,264 | 136, 703 km | 6,792, 5,589 km | 890, 23,509 ha | 80, 14,736 ha | 19 |
| `S32E145` | 4,402,944 | 1,165, 1,137 km | 9,554, 10,150 km | 1,136, 1,149 ha | 8, 240 ha | 38 |
| `S32E146` | 4,247,448 | 630, 1,253 km | 7,081, 7,690 km | 2,062, 610 ha | 3, 32 ha | 27 |
| `S32E147` | 3,258,856 | 1,681, 1,826 km | 6,398, 8,604 km | 5,092, 21,690 ha | 33, 2,065 ha | 46 |
| `S32E148` | 3,665,808 | 3,233, 3,721 km | 7,085, 8,093 km | 8,711, 6,294 ha | 5, 21 ha | 166 |
| **All 24** | **81,992,144** | **21,059, 30,816 km** | **314,353, 220,101 km** | **45,353, 312,964 ha** | **2,783, 128,756 ha** | **873** |

The table shows the files of this run. 21 of them were replaced later the same day (section 4.9).

Heights go from 39.3 m (`S31E141`) to 1,200.9 m (`S32E148`, the Warrumbungles), and the terrain is within 1 m
everywhere. Broken Hill's cell `S32E141` has the most waterways of all New South Wales cells so far. Its file is still
only 3.8 MB: the terrain is 75 % of it, and 90 % of the 24 files together.

**The edges,** checked on the published files: 45, all between New South Wales cells. 8 of them are with row `S33`.
None touches Victoria.

- **Terrain:** no step is over the tolerance. The largest is 0.987 m.
- **Roads:** all 654 crossings join, counted from both sides. 21 trips between towns, over the edges, were planned
  with the app's own route code, and all work. The app keeps walkers off highways, so some of its routes are long
  (Wilcannia to Cobar 349 km). Without that rule the same trips follow the highways and match the known road distances
  within 4 %: Broken Hill to Wilcannia is 196.2 km, and Wilcannia to Cobar 260.7 km.
- **Waterways:** 2,235 of 2,237 ends join. The other two, and one more on the far side, are creeks that start within
  1 m of an edge (146.0°E, 29.97746°S; 147.0°E, 30.44354°S; 146.0°E, 30.07878°S). They have no other half, so nothing
  is missing.
- **Lakes and river areas:** 294 stretches of water lie on an edge, counted from both sides. 279 have water on the
  other side, all with the same look. The other 15 are 12 to 66 m wide, where a dam or a creek ends at the edge.
- **Dry marks:** 2,783 mainly dry pieces, all drawn right.

**The first salt lakes of New South Wales** are Pimpara Lake (`S31E141`, 544 ha) and a lake without a name (`S30E141`,
59 ha). They are the 2 inland ones of section 4.2: OSM maps them as salt, and NSW's data calls them mainly dry. A dry
salt lake is drawn as salt.

**Seen on the way:**

- **Dry swamps are missing, as agreed** (section 4.2). In these 24 cells NSW's data has 15,462 of them, about 342,000
  ha, 77 % of the state's. The two largest are in `S30E142`: about 98,600 ha and 41,000 ha. The second is where
  Caryapundy Swamp is, after which the national park and the cell are named, so the map shows no swamp there. A
  preview of this cell with its dry swamps drawn like dry lakes (sand) is 118,152 bytes (4.4 %) larger. Changed the
  same day (section 4.9).
- **The Paroo River has gaps.** On its flood plains NSW's data has no channel for it over long stretches, only link
  lines (`classsubtype` 2), and the adapter leaves those out. So 271 km of the river are drawn, and 154 km are missing
  in `S30E144`, `S31E143`, `S31E144` and `S32E143`. Victoria's adapter keeps the links of rivers (`connector_river`),
  which the app draws up to zoom 13 only, and leaves out those of creeks. A preview with the same rule joins the Paroo
  down to the Darling, looks the same as now close up, and adds 1,000 bytes to the four files together. The other
  rivers of the 46 built cells have 1 km of such gaps. The links of creeks and of lines without a name, 551 km in
  these 24 cells, stay out, as in Victoria. Changed the same day (section 4.9).
- **A straight line in the Macquarie Marshes** (`S31E147`, at 30.75°S): NSW's data cuts its wetlands there, and the
  app draws the outline of both pieces.
- **At a zoom of exactly 12.00** the app drew the top strip of the screen near Milparinka without its small creeks and
  contours: the map library takes the next coarser map tile there. At 12.03 they are all drawn, so the file is right.
  Check pictures are better taken at 12.1 than at 12.
- **Not run:** the Android checks with these cells.

**After the publish, the same day:** the 24 cells carry `builtBy: "NSW"` in the catalogue (`ab09024`). It has 86 built
cells: Victoria's 40 and 46 of New South Wales. With the marks, 105 pipeline tests, the golden test (5 of 5 cells
identical, here and on GitHub), 47 app tests, the type check and the browser done-check (18 of 18) pass. The owner
merged the marks into the default branch with pull request #3 (30 Dec 2026, 09:40 UTC, `96f743c`). A direct merge
(`f371fc8`) was taken back the same day (`1c8e78b`), because the owner wanted the sequence of core 13.1, step 11: pull
request, golden test, merge, App run.

**The download page** was refreshed as `CLAUDE.md` asks, by App run #30 (52697672780) from the default branch, 06:48
to 06:56 UTC. It lists 86 files (62 before). The run made app 0.1.30 (4,709,518 bytes; browser 18 of 18, Android 18 of
18). Its web files are the same as in 0.1.29, because the run came before the merge: its globe shows 62 cells as
built.

**The app with the marks** is 0.1.31 (4,709,526 bytes; browser 18 of 18, Android 18 of 18), made by App run #31
(52723217949), started by hand after the merge, 09:40 to 09:48 UTC. Its globe shows all 86 built cells, and the app
inside the public APK is the same as this branch's local build.

### 4.9 The dry swamps and the links of rivers, 30 Dec 2026

The owner first left both off the map (section 4.8), and then asked for both on the same day, with the cells they need.
The cells were first built and compared in this session's container. Then the owner agreed to replace exactly these 35
files, and they were published the same day.

**What changed** is the adapter, `pipeline/hydro_nswhydro.py`. No shared code and nothing in the app changed.

- **Dry swamps** (DLSArea, `classsubtype` 9) are drawn in sand. In the file they are mainly dry *river areas*, for three
  reasons:
  - The app draws lakes over the creeks. As dry lakes the swamps would hide 1,384 km of creeks and 139 km of channels in
    these cells, 145 km of Willandra Creek in `S34E144` alone. River areas lie under the creeks.
  - The format marks lakes and river areas as dry, not wetlands (core 6.4).
  - Apps from 0.1.27 on draw them right without an update. An older app draws them as blue water.
- **Two have a name,** both in `S35E144`: Reedy Lake (244 ha) and Toopuntul Swamp (60 ha). They are mainly dry lakes,
  because the app names no river areas. No creek crosses them.
- **Where a swamp overlaps a river area,** that part is cut out of the swamp, so that the river stays on top (41 river
  areas, 961 ha). Lakes on a swamp need no cut: the app draws them over it (910 lakes, 4,146 ha).
- **Links of rivers** (HydroLine, `classsubtype` 2, `hydrotype` 0) are class 3, connector. They show from the same zoom
  as their river, up to zoom 13, as in Victoria. The links of creeks and of lines without a name stay out.

**Which cells.** Dry swamps lie in 33 of the 46 published cells, and the Paroo's four cells are among them. Two more
have short links of rivers only: `S34E148` (the Lachlan at Wyangala Dam) and `S34E151` (the Cooks and the Duck in
Sydney). For the other 11 the old and the new adapter give the same water (checked on their source files), so they stay
as they are.

| Cell | Bytes before | Bytes after | Change | New dry swamps | New river links | OSM lakes no longer drawn |
|---|---|---|---|---|---|---|
| `S30E141` | 3,500,856 | 3,695,776 | +194,920 | 4,509, 36,608 ha | – | – |
| `S30E142` | 2,666,776 | 2,784,920 | +118,144 | 1,861, 173,455 ha | – | – |
| `S30E143` | 3,081,952 | 3,176,368 | +94,416 | 1,890, 27,583 ha | – | – |
| `S30E144` | 3,362,056 | 3,456,608 | +94,552 | 1,991, 19,365 ha | 5.15 km | – |
| `S30E145` | 3,581,872 | 3,658,560 | +76,688 | 1,055, 26,286 ha | – | – |
| `S30E146` | 3,412,248 | 3,493,232 | +80,984 | 1,251, 19,332 ha | – | 4, 42.7 ha |
| `S30E147` | 2,989,776 | 2,990,064 | +288 | 1, 2,130 ha | – | – |
| `S30E148` | 3,063,408 | 3,063,928 | +520 | 6, 534 ha | – | – |
| `S31E141` | 3,230,472 | 3,309,824 | +79,352 | 1,422, 18,784 ha | – | 33, 379.9 ha |
| `S31E142` | 3,261,880 | 3,292,360 | +30,480 | 463, 7,733 ha | – | – |
| `S31E143` | 3,104,160 | 3,128,792 | +24,632 | 499, 3,929 ha | 90.54 km | – |
| `S31E144` | 3,242,648 | 3,258,928 | +16,280 | 456, 1,850 ha | 3.56 km | – |
| `S31E145` | 3,931,312 | 3,932,080 | +768 | 7, 301 ha | – | – |
| `S31E146` | 3,957,896 | 3,961,280 | +3,384 | 18, 589 ha | – | – |
| `S31E147` | 3,291,552 | 3,296,392 | +4,840 | 52, 5,680 ha | 0.07 km | – |
| `S32E141` | 3,836,888 | 3,837,744 | +856 | 5, 585 ha | – | – |
| `S32E142` | 3,191,472 | 3,193,224 | +1,752 | 18, 475 ha | – | – |
| `S32E143` | 2,987,160 | 2,988,264 | +1,104 | 8, 377 ha | 55.07 km | – |
| `S32E144` | 3,810,264 | 3,811,328 | +1,064 | 14, 430 ha | – | – |
| `S32E147` | 3,258,856 | 3,259,792 | +936 | 9, 561 ha | – | – |
| `S32E148` | 3,665,808 | 3,666,184 | +376 | 8, 96 ha | – | – |
| `S33E142` | 3,330,744 | 3,330,864 | +120 | 2, 102 ha | – | – |
| `S33E143` | 2,816,624 | 2,819,760 | +3,136 | 44, 1,055 ha | – | – |
| `S33E144` | 3,515,736 | 3,526,448 | +10,712 | 105, 5,352 ha | – | – |
| `S33E145` | 4,059,952 | 4,060,584 | +632 | 7, 266 ha | – | – |
| `S34E141` | 3,324,760 | 3,335,376 | +10,616 | 219, 1,854 ha | – | 2, 7.0 ha |
| `S34E142` | 3,558,856 | 3,568,680 | +9,824 | 112, 1,858 ha | – | – |
| `S34E143` | 2,976,816 | 3,033,568 | +56,752 | 876, 21,691 ha | – | – |
| `S34E144` | 2,104,528 | 2,116,544 | +12,016 | 51, 31,774 ha | – | 1, 68.8 ha |
| `S34E145` | 2,865,928 | 2,866,712 | +784 | 10, 908 ha | – | – |
| `S34E147` | 3,302,744 | 3,302,928 | +184 | 2, 226 ha | – | – |
| `S35E144` | 2,475,264 | 2,478,304 | +3,040 | 59, 4,064 ha | – | – |
| `S35E146` | 3,372,304 | 3,372,456 | +152 | 1, 297 ha | – | – |
| `S34E148` | 4,712,280 | 4,712,288 | +8 | – | 0.30 km | – |
| `S34E151` | 4,037,168 | 4,037,168 | 0 | – | 0.60 km | – |
| **All 35** | **116,883,016** | **117,817,328** | **+934,312** | **17,031, 416,128 ha** | **155.3 km** | **40, 498 ha** |

**The run:** Regions run #59 (52742651261) from this branch at commit `5789ffb`, 11:42 to 12:17 UTC, 35 min 08 s in all.
The 35 cells took 30 min 16 s.

- **Before the build:** 107 pipeline tests passed, and the golden test gave 5 of 5 cells identical.
- **NSW's service:** every layer of every cell came with the count of section 8, at the first try.
- **The release** has 87 files, as before: 35 region files and the index are new, and the other 51 are untouched (id,
  size, date, digest). So are the 51 other index entries.
- **The replaced files** are on the release `regions-archive`, as `nsw_<ID>.2026-12-30.topo`, 35 of 35 byte for byte
  (SHA-256). It was the first time that the workflow kept files.
- **The files,** downloaded again, equal their index entries (SHA-256), 35 of 35.
- **Against the local build:** 34 of 35 are the same, piece by piece. The run took the OSM extract of the replaced files
  (2026-12-29T21:22:51Z), and the local build one that is 20.5 hours older. That shows in Sydney's roads only.

**Compared with the replaced files, per class:**

- **The same in all 35:** the terrain, byte for byte; roads, creeks, rivers, channels, wetlands, river areas with water,
  the sea and points.
- **New:** 17,031 dry swamps, 416,128 ha, which is 94 % of the state's 444,374 ha.
- **The Paroo River** gets 154.3 km. It was in 8 pieces, and is now one river, from 29°S to the Darling at 31.49°S
  (checked line by line, with the river lines in its lakes). The other rivers get 0.97 km.
- **Gone:** 40 blue lakes without a name, 498 ha. OSM maps them as lakes, and NSW's data as dry swamps. Where NSW has
  water of its own, OSM's lakes are not added (core 6.4), so these places are now sand. 33 are in `S31E141`.
- **File size:** +0.8 % for the 35 together. The largest growth is 5.6 % (`S30E141`, with 4,509 swamps).

**Checks** (edges, Paroo and dry marks on the published files, the app and its speed on the local build):

- Of the 107 pipeline tests (105 before) 5 fail with the old adapter.
- **Dry marks:** all are drawn right, checked with the app's own tile code at a point of each piece's bank.
- **The app:** 26 places were compared, before and after, in app 0.1.31 at phone size, with 0 external requests. The
  fullest map tile of `S30E141` is 28 KB, as before, and the slowest took 0.11 s to make (0.10 s before). Sydney's
  fullest is 567 KB.
- **Edges,** with each other and with every published neighbour: 76. The terrain is the same, so no step changed. Of
  1,692 road crossings one is not joined, the same one as before (Wilesmiths Lane, section 4.7).

**Seen on the way:**

- **At Victoria's cell `S35E143` the colour changes on the line.** That cell is shared, and still without NSW's water.
  Its Victorian data draws the same swamps as wetland (10 places) or as blue water (4). They fit to the metre, but north
  and east of the line they are sand. Before, 11 of them ended on that line (9.4 km), and now none does. The change of
  colour goes away when the shared cells are rebuilt with NSW's water (section 6, step 7). Victoria's own dry code does
  not help here (section 4.10).
- **At the borders** with Queensland (29°S) and South Australia (141°E) swamps stop on the line, because the map stops
  there.
- **In cells that were not built then** there are dry swamps in 8 more: 4 shared with Victoria (`S35E143` alone has 894)
  and 4 in the east (`S30E152`, `S34E150`, `S35E150` and `S36E150`, 13 swamps). `S34E150`, `S30E152` and `S35E150` were
  built later that day (sections 4.11 and 4.12). Their dry areas lie more than 3 km from the sea, so the strip rule of
  section 4.5 stretches none of them. The 4th, `S36E150`, is in section 4.14.
- **Not run:** the Android checks with these cells.

**The download page** was refreshed as `CLAUDE.md` asks, by App run #32 (52748524952) from the default branch, 12:19 to
12:29 UTC. All 86 rows show the size of the published file, and every link is the release's own. The run made app 0.1.32
(4,709,526 bytes; browser 18 of 18, Android 18 of 18). Its web files are the same as in 0.1.31, so nobody needs the new
app for these cells. The date in the rows of the 35 cells is the same as before, because both builds are of 30 December.

**The adapter** with both changes goes into the default branch with pull request #4. A run from a branch without it
would build these cells without the swamps and the river links.

### 4.10 Victoria's wet and dry codes, 30 Dec 2026

A note from the Victoria session: Vicmap's water areas (`hy_water_area_polygon`) have a field `waterbody_state`, with
the codes 1 and 2, or none. `pipeline/fetch_vicmap.py` does not ask for it, so nothing in Victoria's files depends on
it. Its code list could not be read. From known lakes the note took 1 for "usually dry" and 2 for "always holds water".

**Tested against NSW's data,** which says the same in words. In nine border cells (`S35E141` to `S35E143`, `S36E143` to
`S36E146`, `S37E147`, `S37E148`) 37,503 areas have the same shape in both sources (they overlap by at least 80 %):

| Vicmap's code | Areas | Perennial | Non-perennial | Mainly dry, or dry swamp | Wet swamp, flood flat |
|---|---|---|---|---|---|
| 1 | 3,088, 86,036 ha | 1,791, 2,542 ha | 821, 15,390 ha | 474, 68,092 ha | 2, 12 ha |
| 2 | 32,417, 53,862 ha | 32,386, 53,551 ha | 25, 212 ha | 1, 2 ha | 5, 97 ha |
| none | 1,998, 285,632 ha | 11, 756 ha | 2, 28 ha | 940, 25,050 ha | 1,045, 259,798 ha |

- **Code 2 means that it always holds water:** 99.9 % of these areas are perennial.
- **Code 1 is wider than "usually dry".** It also stands for 821 creeks and lakes that hold water for part of the time,
  such as Bullatale Creek. NSW's adapter keeps those blue. And 1,782 lakes with code 1 are perennial in NSW's data
  (1.4 ha on average). So the sand look cannot be taken from this field alone.
- **Swamps mostly have no code:** 940 of the 1,004 dry ones have none.
- **The line at `S35E143`** (section 4.9): the 10 swamps drawn as wetland there have no code. Only the rebuild with
  NSW's water gives them the same look on both sides.
- **Between the states** one difference stays: NSW's dry swamps are sand, and Victoria's stay pale blue. By the note, 58
  swamps in Victoria have code 1 (8,574 ha), 43 have code 2 and 2,670 have none.
- **The limit of the test:** it covers the NSW side of the border, because only there both sources have the same shapes.

**Vicmap's service is back.** The recovery check of `VIC.md` section 6, on 30 December 2026 at 11:37 UTC: in `S35E140`,
`S36E142`, `S36E146`, `S37E143`, `S39E140` and `S39E144` all three layers have exactly the counts that were kept. The 14
shared cells at the same time (watercourses / areas / points, the cell with 0.005° added on each side):

```
S35E141   4,413 /  1,934 /    636    S36E147  98,425 / 19,472 /  7,993
S35E142   5,063 /  3,421 /  1,271    S37E144  68,734 / 12,538 / 27,557
S35E143   3,789 /  3,100 /    805    S37E146  85,883 / 10,428 / 21,836
S36E143  33,957 /  5,925 /  7,616    S37E147 113,305 /  3,886 /  9,423
S36E144  33,236 /  8,457 /  4,949    S37E148  75,953 /  2,730 /  5,539
S36E145  15,591 /  8,514 /  5,306    S38E148  67,673 /  2,836 /  4,818
S36E146  15,652 / 16,544 /  3,208    S38E149  71,276 /  1,664 /  1,509
```

### 4.11 The next 13 cells, 30 Dec 2026

The owner agreed to build and publish 13 cells in one run: `S30E149`, `S30E150`, `S31E149` to `S31E151`, `S32E149` to
`S32E151`, `S33E149`, `S33E150`, `S34E149`, `S34E150` and `S35E149`. They hold the slopes and tablelands from Moree and
Armidale to Goulburn and the Blue Mountains, and join the western cells to Sydney's. All lie in New South Wales alone.
None was published before, so no file was replaced.

**A trial came first,** as for the first 44. All 13 were built in this session's container and checked before the run:
13 of 13 in 6 min 35 s, up to four at a time, 69,543,568 bytes.

**The run:** Regions run #60 (52758023670) from this branch at commit `ad991a8`, 13:17 to 13:34 UTC. The OSM download
took 1 min 50 s, the 13 cells 13 min 27 s, and the whole run 16 min 43 s.

- **Before the build:** 107 pipeline tests passed, and the golden test gave 5 of 5 cells identical.
- **NSW's service:** every layer of every cell came with the count of section 8, at the first try.
- **The release** went from 87 to 100 files, and the index from 86 to 99 entries. The 86 region files that were there
  (id, size, date, digest) and their index entries are unchanged.
- **The files,** downloaded again, equal their index entries (SHA-256), 13 of 13.
- **Against the trial:** the OSM extract is 20.5 hours newer (2026-12-29T21:22:51Z, the same as in the runs before).
  Terrain and names are byte for byte the same in all 13 files, and the vectors in 10. In the other three only OSM's
  roads and points changed: two tracks near Walcha are walking paths now (`S31E151`, 3.4 km; `S32E151`, 1.6 km), a third
  is in two parts, and in western Sydney a street is redrawn (0.33 km) and two water taps are new (`S34E150`). The
  published files are 69,543,576 bytes, 8 more than in the trial.

| Cell | Bytes | Roads and tracks | Waterways | Water areas | Of these mainly dry | Points |
|---|---|---|---|---|---|---|
| `S30E149` | 2,807,672 | 2,732, 2,276 km | 7,410, 11,128 km | 3,588, 16,347 ha | 39, 64 ha | 52 |
| `S30E150` | 4,497,792 | 2,580, 3,116 km | 27,759, 18,117 km | 7,244, 6,940 ha | 2, 1 ha | 219 |
| `S31E149` | 4,216,624 | 4,739, 5,143 km | 9,640, 12,634 km | 5,275, 9,563 ha | 26, 1,415 ha | 137 |
| `S31E150` | 5,509,712 | 4,962, 3,704 km | 90,574, 32,817 km | 8,708, 10,269 ha | 1, 0 ha | 357 |
| `S31E151` | 6,154,136 | 13,299, 4,643 km | 74,988, 30,487 km | 16,752, 5,781 ha | 0, 0 ha | 502 |
| `S32E149` | 4,996,856 | 3,254, 3,421 km | 19,234, 16,011 km | 9,144, 1,840 ha | 0, 0 ha | 230 |
| `S32E150` | 4,694,960 | 11,867, 4,696 km | 48,650, 22,650 km | 7,178, 7,902 ha | 2, 13 ha | 314 |
| `S32E151` | 6,371,824 | 3,437, 3,824 km | 104,067, 37,482 km | 7,696, 3,599 ha | 0, 0 ha | 451 |
| `S33E149` | 5,579,184 | 6,959, 4,447 km | 54,876, 24,980 km | 13,017, 13,599 ha | 1, 8 ha | 218 |
| `S33E150` | 5,570,528 | 6,929, 4,308 km | 59,991, 26,609 km | 7,013, 6,314 ha | 0, 0 ha | 316 |
| `S34E149` | 6,055,352 | 24,740, 8,630 km | 83,080, 31,716 km | 15,114, 8,658 ha | 0, 0 ha | 710 |
| `S34E150` | 7,210,280 | 180,403, 22,062 km | 77,676, 30,167 km | 15,041, 14,772 ha | 1, 9 ha | 3,574 |
| `S35E149` | 5,878,656 | 10,659, 5,692 km | 72,957, 30,099 km | 19,314, 5,508 ha | 0, 0 ha | 282 |
| **All 13** | **69,543,576** | **276,560, 75,961 km** | **730,902, 324,897 km** | **135,084, 111,092 ha** | **72, 1,511 ha** | **7,362** |

Heights go from −54.4 m to 1,597.4 m, and the terrain is within 1 m everywhere. It is 79 % of the 13 files. The lowest
point is right: it is the landfill in the old quarry at Eastern Creek in western Sydney (150.828°E, 33.798°S,
`S34E150`), whose floor the operator's groundwater report of 2016 puts at about −57 m. The highest is Brumlow Top in
`S32E151`, 1,586 m on maps; the terrain model includes the trees. OSM puts its name just south of the line, so the label
came with `S33E151` (section 4.12).

**The edges,** checked on the published files: 24. 17 lie between two of the 13, six touch the published cells to the
west, and one touches Sydney.

- **Terrain:** no step is over the tolerance (1.001 m). The largest is 1.000 m.
- **Roads:** 2,028 crossings, counted from both sides, all join. 330 of the roads cross into Sydney's cell. 24 trips
  between towns, over the edges, were planned with the app's own route code, and all work. Without its rule that keeps
  walkers off highways, 23 of them come within about 6 % of the usual road distances. Yass to Goulburn is 98 km and not
  87, because the app never uses a motorway. The Hume Highway itself runs through both cells without a gap.
- **Waterways:** 3,397 of 3,398 ends join. The other one, and four more on the far side, are creeks and one junction
  that start within 1 m of an edge. They have no other half, so nothing is missing.
- **Lakes and river areas:** 301 stretches of water lie on an edge, counted from both sides. 269 have water on the other
  side, all with the same look. The other 32 are 11 to 57 m wide, where a dam or a creek ends at the edge.
- **Dry marks:** 72 mainly dry pieces, all drawn right. One is a dry swamp (`S34E150`, 9 ha), the only one in these
  cells.

**The app:** 42 places were looked at in app 0.1.31 at phone size, and 15 of them again with the published files, with 0
external requests. `S34E150`, with western Sydney, is the third largest file of all: 7,210,280 bytes, after Victoria's
`S38E145` (8,011,320) and `S38E144` (7,219,808). Its fullest map tile is 514 KB, and that of Sydney's cell 567 KB.

**Seen on the way:**

- **Lake Goran (5,272 ha, `S32E150`) and Lake George (352 ha in `S35E149`) are blue,** because NSW's data calls them
  perennial. Neither always holds water: Lake George dries up in droughts (NSW Government, water.dcceew.nsw.gov.au), and
  a farmer at Lake Goran counted four or five fillings in 30 years (theland.com.au). The largest part of Lake George
  lies in `S36E149` (section 4.14).
- **Five lakes with a name ended on a straight line,** where the next cell was not built then: Copeton (`S30E151`),
  Glenbawn and Liddell (`S33E151`), Burragorang (`S35E150`) and George (`S36E149`). Glenbawn, Liddell and Burragorang go
  on since the next batch (section 4.12), and Copeton and George since the last (section 4.14).
- **Not run:** the Android checks with these cells.

**After the publish, the same day:** the 13 cells carry `builtBy: "NSW"` in the catalogue. It has 99 built cells:
Victoria's 40 and 59 of New South Wales. With the marks, 107 pipeline tests, the golden test (5 of 5 cells identical),
47 app tests, the type check and the browser done-check (18 of 18) pass. The owner merged the marks into the default
branch with pull request #5 (30 Dec 2026, 14:41 UTC, `4b13c4e`).

**The download page** was refreshed as `CLAUDE.md` asks, by App run #33 (52761092077) from the default branch, 13:35 to
13:43 UTC. It lists 99 files (86 before). All 99 rows show the size of the published file, and every link is the
release's own. The run made app 0.1.33 (4,709,522 bytes; browser 18 of 18, Android 18 of 18). Its web files are the same
as in 0.1.31, because the run came before the merge of the marks: its globe shows 86 cells as built.

**The app with the marks** is 0.1.34 (4,709,526 bytes; browser 18 of 18, Android 18 of 18), made by App run #34
(52772543656), started by hand after the merge, 14:42 to 14:50 UTC. Its globe shows all 99 built cells, and the app
inside the public APK is the same as this branch's local build.

### 4.12 The coast: 13 cells, and Lord Howe Island held back, 30 Dec 2026

The owner agreed to build and publish the last 14 cells of New South Wales alone, and to publish only what passes a
trial here: `S30E152`, `S30E153`, `S31E152`, `S31E153`, `S32E152`, `S32E153`, `S32E159`, `S33E151`, `S33E152`,
`S35E150`, `S35E151`, `S37E149`, `S37E150` and `S38E150`. 13 passed and were published in one run. `S32E159` (Lord Howe
Island) did not pass, because its terrain is wrong (below). The 13 hold the coast from Evans Head to Callala Bay, with
Sydney's cell in between, and from Tuross Head to Green Cape. None was published before, so no file was replaced.

**The trial:** all 14 were built in this session's container, 14 of 14 in 5 min 26 s, up to four at a time. The 13 came
to 44,424,656 bytes.

**The run:** Regions run #61 (52779780436) from this branch at commit `701a681`, 15:22 to 15:37 UTC. The OSM download
took 2 min 35 s, the 13 cells 11 min 30 s, and the whole run 15 min 16 s.

- **Before the build:** 107 pipeline tests passed, and the golden test gave 5 of 5 cells identical.
- **NSW's service:** every layer of every cell came with the count of section 8, at the first try.
- **The release** went from 100 to 113 files, and the index from 99 to 112 entries. The 99 region files that were there
  (id, size, date, digest) and their index entries are unchanged.
- **The files,** downloaded again, equal their index entries (SHA-256), 13 of 13.
- **Against the trial:** the OSM extract is 20.5 hours newer (2026-12-29T21:22:51Z, the same as in the runs before). The
  terrain is byte for byte the same in all 13 files, and 8 files are the same in every part. In the other five only
  OSM's data changed. In the gorges west of Kempsey 36 pieces of track are walking paths now (`S32E152`, 59.6 km;
  `S31E152`, 25.7 km). Near Newcastle 12 pieces of track are marked private (`S33E151`, 3.9 km) and a few short streets
  and footpaths are redrawn. In Sydney's south a toilet moved by 2 m (`S35E151`). And `S31E153` has a new lake, 25.6 ha,
  at 153.138°E, 30.014°S: a reservoir with a floating solar plant, which a mapper drew from aerial images on 29
  December. NSW's data has two smaller dams there, 5.1 ha together. The published files are 44,424,720 bytes, 64 more
  than in the trial.

| Cell | Bytes | Roads and tracks | Waterways | Water areas | Of these mainly dry | Points |
|---|---|---|---|---|---|---|
| `S30E152` | 6,468,536 | 7,005, 5,187 km | 89,803, 35,538 km | 4,642, 8,125 ha | 2, 2 ha | 326 |
| `S30E153` | 2,246,152 | 9,043, 4,238 km | 12,446, 7,290 km | 3,855, 725,221 ha | 0, 0 ha | 244 |
| `S31E152` | 6,751,304 | 10,277, 6,935 km | 107,474, 37,835 km | 6,315, 10,615 ha | 0, 0 ha | 459 |
| `S31E153` | 804,656 | 15,442, 2,741 km | 7,132, 2,734 km | 1,595, 975,180 ha | 0, 0 ha | 345 |
| `S32E152` | 5,892,936 | 27,807, 9,490 km | 86,101, 30,222 km | 6,467, 162,415 ha | 1, 7 ha | 710 |
| `S32E153` | 87,592 | 237, 66 km | 66, 16 km | 97, 1,045,831 ha | 0, 0 ha | 4 |
| `S33E151` | 6,688,784 | 80,094, 13,521 km | 87,269, 32,513 km | 14,947, 74,994 ha | 0, 0 ha | 1182 |
| `S33E152` | 2,204,576 | 14,329, 3,839 km | 21,589, 9,337 km | 4,767, 744,703 ha | 0, 0 ha | 465 |
| `S35E150` | 6,238,496 | 96,680, 15,071 km | 64,318, 27,014 km | 13,954, 138,551 ha | 1, 0 ha | 2493 |
| `S35E151` | 345,744 | 18,321, 1,731 km | 1,679, 623 km | 173, 990,410 ha | 0, 0 ha | 646 |
| `S37E149` | 6,061,128 | 9,642, 5,656 km | 107,522, 35,075 km | 6,716, 24,194 ha | 6, 24 ha | 383 |
| `S37E150` | 561,344 | 3,509, 981 km | 8,063, 2,357 km | 923, 931,636 ha | 0, 0 ha | 146 |
| `S38E150` | 73,472 | 120, 42 km | 78, 35 km | 69, 974,326 ha | 0, 0 ha | 14 |
| **All 13** | **44,424,720** | **292,506, 69,497 km** | **593,540, 220,588 km** | **64,520, 6,806,202 ha** | **10, 33 ha** | **7,417** |

The water areas of the coastal cells include the sea. Heights go from −113.3 m to 1,599.3 m. The files keep the terrain
within 1 m of its source, and it is 74 % of the 13 files. The lowest point is an open coal mine in the Hunter Valley
(151.104°E, 32.402°S, `S33E151`), and the highest is Brumlow Top (1,586 m on maps), now with its label.

**The terrain against the state's own heights,** a new check. NSW publishes spot heights and contours in the same portal
(`NSW_Elevation_and_Depth_Theme_multiCRS`, layers 0 and 2; CC BY 4.0). 10,274 of the spot heights in the 13 cells were
compared: half are within 5.5 m of the terrain, 90 % within 17.2 m, and 99 % within 28.8 m. 38 are over 25 m off
everything within 100 m. At 30 of these the state's own contours agree with the terrain, at 2 with the spot height, and
6 are open. Of 837 summits with a height in OSM, 5 are over 30 m higher than the terrain. At four of them the contours
agree with the terrain. The fifth is a steep rock tower, Big Nellie (`S32E152`): 543 m in the terrain, 575 m in OSM.

**Lord Howe Island (`S32E159`) was held back,** until the owner's decision later that day (section 4.13). The terrain's
source, Copernicus GLO-30, is wrong there:

- Mount Gower (875 m) stands on ground of 113 m, Mount Lidgbird (777 m) on 407 m, and Balls Pyramid (572 m) on 2 m. The
  small islands are flat. 81 of the 305 official spot heights on land are over 25 m off.
- Only the low ground is right. On the main island 95 % of the land below 100 m is within 25 m of the state's contours,
  78 % from 100 to 250 m, 58 % from 250 to 400 m, and 6 % above that.
- The roads, the water and the coast of this cell pass their checks.
- Another free source, the Terrain Tiles on AWS, is no way out: it has 688 m for Mount Gower and 0 for Balls Pyramid.
- **A trial with the state's own contours** (10 to 870 m, every 10 m) gives 869 m for Mount Gower and 771 m for Mount
  Lidgbird. With the contours alone, 90 % of the 305 spot heights are within 9 m of the ground. With today's source it
  is 184 m.
- So the way is to make the terrain of this one cell from the state's contours and spot heights. That is a change to
  `pipeline/prepare_dem.py`, which is shared code, so it waited for the owner's decision.

**The shoreline:**

- **Known places:** `tools/checks/osm_sea.py` has 197 new ones, 129 on land and 68 at sea, for the 12 cells of this
  batch with sea and for `S32E159`. All 197 are right on OSM's data. The 184 of the 12 cells are right in the published
  files too. One of them, Shark Island in the Macleay River, is drawn as wetland.
- **The strip rule** (section 4.5) closed 41 strips of land, 103.4 ha, between NSW's water and the sea, in 10 of the
  cells. None is left. None of the 10 mainly dry areas touches the sea or lies within 3 km of it.
- **Small islands under water:** 76 of the 407 islands that OSM has in these cells, 59 ha together, are drawn as water.
  They are mangroves and mud below the high-water mark, which NSW's water covers or OSM's coastline leaves out. The
  largest with a name are Carters Island in Botany Bay (8.5 ha) and Mangrove Island in the Crookhaven River (6.2 ha).
  Sydney's cell has 19 of 85 (31 ha). A cure would be a change of shared code.

**The edges,** checked on the published files: 23. 12 lie between two of the 13, 8 touch published cells of New South
Wales, and 3 touch Victoria's files `S37E148` and `S38E149`.

- **Terrain:** the largest step is 1.000 m, and 0.25 m at Victoria's files. None is over the tolerance (1.001 m).
- **Roads:** 2,109 crossings, counted from both sides, all join. 28 trips between towns were planned with the app's own
  route code, 27 of them over an edge and 3 into Victoria's files. All work.
- **Waterways:** between cells of New South Wales 2,991 of 2,998 ends join. The other 7, and 7 more on the far side, are
  creeks without a name that start within 1 m of an edge. They have no other half, so nothing is missing. At Victoria's
  files 360 of 367 ends join, 4 of them by matching. Of the other 7, four have their other half 2 to 10 m away. Two
  (Saucy Creek and Jacksons Bog) are drawn as river areas on both sides, and these meet. One creek without a name, 1.4
  km long, stops at the edge (149.0°E, 36.2296°S), because Victoria's file does not have it.
- **Lakes and river areas:** 479 stretches of water lie on an edge, counted from both sides. 447 have water on the other
  side, all with the same look. The other 32 are 11 to 133 m wide. The widest is a pond that only OSM has (31.122°S at
  153°E): 3.48 ha of it lie in `S32E153`, and the 0.16 ha in `S32E152` are under the limit of 1 ha for such lakes.
- **Thin lines of land on an edge:** where a big lake crosses an edge, one side's outline can stop up to 3 m short of
  it. 16 such lines are over 60 m long, the longest 1,470 m on Lake Burragorang. They cannot be seen at zoom 16, and the
  cells published before have them too.

**The app:** 55 places were looked at in app 0.1.34 at phone size, and 15 of them again with the published files, with 0
external requests. `S31E152`, the cell with the most water lines, is 6,751,304 bytes, inside the estimate of section 4.4
(5 to 8 MB). Its fullest map tile is 51 KB, and that of Sydney's cell 567 KB.

**Seen on the way:**

- **Lakes on the edges:** Glenbawn, Liddell and Burragorang now go on in the next cell. Jervis Bay ended on the line
  35°S until `S36E150` was built (section 4.14).
- **A dark strip in the app:** in 2 of the 55 pictures the top rows of the map (6 and 14 pixels) were not drawn. It is
  the app and not the files: Victoria's Melbourne file shows it too, at 1 of 12 positions tried. It goes when the map
  moves.
- **Not run:** the Android checks with these cells.

**After the publish, the same day:** App run #35 from the default branch refreshed the download page. It lists 112
files, 40 of Victoria and 72 of New South Wales, with app 0.1.35.

The 13 cells carry `builtBy: "NSW"` in the catalogue now. It has 112 built cells: Victoria's 40 and 72 of New South
Wales. A pipeline test asks that Victoria's 40 cells come first in the catalogue. So the six cells of New South Wales
that stood between Victoria's rows (`S38E150`, `S37E149`, `S37E150` and `S36E148` to `S36E150`) moved behind them.
Nothing else in their entries changed. With the marks, 107 pipeline tests, the golden test (5 of 5 cells identical), 47
app tests, the type check and the browser done-check (18 of 18) pass. The owner merged the marks into the default branch
with pull request #6 (30 Dec 2026, 16:04 UTC, `cf8ea0e`).

**The app with the marks** is 0.1.36 (4,709,502 bytes; browser 18 of 18, Android 18 of 18), made by App run #36
(52787381502), started by hand after the merge, 16:04 to 16:13 UTC. Its globe shows all 112 built cells, and the app
inside the public APK is the same as this branch's local build.

### 4.13 Lord Howe Island, with the state's own heights, 30 Dec 2026

Copernicus is wrong on this island (section 4.12). So the owner agreed that this one cell takes its heights from New
South Wales's own data, and that `S32E159` is built, checked, and published if it passes. It passed, and it was
published the same day. With it, all 73 cells of section 6, step 6 are built.

**What changed:**

- `S32E159` has `"heights": "nswelevation"` in the catalogue. No other cell has the mark, and without it a cell is built
  as before.
- `pipeline/heights_nswelevation.py` is new, and New South Wales's own part. It makes the cell's terrain (core 6.2).
- **Shared code:** `build_region.py` runs that script for a cell with the mark, and names the source in the file.
  `catalogue.py` checks that the script exists. `prepare_dem.py`, which section 4.12 names for the change, is as it was.
- The state's credit now names the source: in the file, in the app, on the download page and in the release's text
  (`pipeline/RELEASE_NOTES.md`). The file, the app and the page have it. GitHub's release text gets it when the owner
  pastes it in.

**The source** is the NSW Elevation and Depth theme, from the same portal and with the same terms as NSW Hydrography
(section 3.8). The cell has 1,447 contours, from 10 to 870 m, every 10 m, and 495 spot heights. 309 of the spot heights
stand on the land that the map draws: 248 on Lord Howe Island and its islets, and 61 on Balls Pyramid. The other 186
stand on rocks and reefs that the map draws as sea, and are left out.

**The coast** is the one that the map draws (OSM), at 0 m. It fits the contours: of their 820 km only 90 m lie outside
it, by at most 3 m. The sea of Copernicus does not fit: it covers 1,312 of the 20,217 posts on land.

**How good it is.** The official spot heights against the terrain in the published file. For the fair test the terrain
was made once more without any spot height, from the contours and the coast alone. The second table gives the highest
ground within about 450 m of each summit.

| | Copernicus | Published file | Fair test |
|---|---|---|---|
| Lord Howe Island and its islets (248): 90 % are within | 61.9 m | 8.6 m | 14.1 m |
| … more than 25 m off | 59 | 0 | 2 |
| Balls Pyramid (61): 90 % are within | 488.7 m | 36.4 m | 49.9 m |
| … more than 25 m off | 23 | 15 | 24 |

| Summit | Official height | Copernicus | Published file |
|---|---|---|---|
| Mount Gower | 872.7 m | 223 m | 872.5 m |
| Mount Lidgbird | 776.6 m | 436 m | 776.0 m |
| Balls Pyramid | 570.0 m | 17 m | 569.2 m |
| Intermediate Hill | 249.7 m | 250 m | 249.2 m |
| Malabar Hill | 200.9 m | 170 m | 201.2 m |
| Transit Hill | 123.2 m | 114 m | 122.8 m |
| Roach Island | 87.5 m | 63 m | 87.8 m |
| Mutton Bird Island | 77.1 m | 2 m | 77.5 m |
| Blackburn Island | 32.1 m | 0 m | 32.8 m |

For comparison: in the 13 cells of section 4.12, 90 % of the spot heights are within 17.2 m of the terrain. The lowest
land is at 0 m. A summit is lifted to its official height only at the one post nearest to it, 160 posts in all. The
labels on the map come from OSM, for example 875 m for Mount Gower. 23 of the 24 labels with a height are within 23 m of
the ground at the same place. The other is Balls Pyramid. (One of them says 1 m: a low rock beside Gower Island that a
mapper entered as a summit.)

**The limits:**

- **Balls Pyramid** is a wall of rock 570 m high and about 200 m wide. The terrain has a post every 26 to 31 m, and that
  is too coarse for it: 15 of its 61 spot heights are more than 25 m off, the worst 62 m. Its highest post has 569 m,
  but right at the summit the app reads 520 m, because it takes a mean of the posts around.
- **The walking time to Mount Gower is wrong in the app:** 68 h 57 min for 4.22 km, one way. The Lord Howe Island
  Board's walking map says that the whole walk takes about 8 hours. The track runs along a ledge with ropes, in the
  cliff above the sea. There it climbs 445 m in all on 830 m by the state's contours, and 437 m in the file, so the file
  is not the cause. The app's formula (Tobler) has no lower limit on ground that steep. Published cells have the same
  fault: 9.0 hours for the 1.3 km of the Walls Lookout Track (`S34E150`). A cure would be a lowest speed in the app,
  which is shared code: with 0.5 km/h the 3.15 km of the Mount Gower Track take 2.9 hours up, and ordinary tracks stay
  as they are. It waits for the owner's decision (section 7).
- **The credits in the file** still name Copernicus, as those of every file do, although none of its data is in this
  one. The file's list of sources (`meta.sources`) is right.

**The trial and the tests:**

- The trial here gave a file of 75,232 bytes. With Copernicus it was 72,728. The roads, water, points and names are byte
  for byte the same with both sources.
- A control cell built with the changed script (`S32E153`) has the same terrain, names and vectors, byte for byte. Its
  file is 120 bytes longer, which is the longer credit.
- 118 pipeline tests pass, 11 of them new. 11 mistakes were put into a copy of the code, and the new tests caught each
  one. The golden test gives 5 of 5 cells identical.
- The radar heights of NASA (SRTM) agree on the low ground: on the main island 94 % of the land up to 100 m is within 25
  m. Higher up they are wrong too (569 m for Mount Gower), so they prove nothing there.

**The run:** Regions run #62 (52791821506) from this branch at commit `7d0b4a9`, for `S32E159` alone, 16:28 to 16:33
UTC. The OSM download took 3 min 31 s, the cell 23 s, and the whole run 4 min 48 s.

- **Before the build:** 118 pipeline tests passed, and the golden test gave 5 of 5 cells identical.
- **The release** went from 113 to 114 files, and the index from 112 to 113 entries. The 112 region files that were
  there (id, size, date, digest) and their index entries are unchanged, and so are the 35 files of the archive.
- **The file** is 75,232 bytes. Downloaded again, it equals its index entry (SHA-256). It is the same as the trial's in
  terrain, names and lines, byte for byte, although its OSM extract is 20.5 hours newer.
- **It holds** 299 roads and tracks (44 km), 97 waterways (25 km), 76 water areas (1,047,889 ha, nearly all sea) and 68
  points. The heights go from 0 to 872.7 m.
- **The shoreline:** the 13 known places of this cell (`tools/checks/osm_sea.py`) are right in the published file.
- **Edges:** none. The cell has no neighbour, and sea along all four edges.
- **The app:** six places were looked at in the public app 0.1.36 at phone size with the published file, with 0 external
  requests, and three walks were planned. Malabar Hill (1.01 km, 34 min, up 181 m) and the village to the airport (3.82
  km, 46 min) are right. The third is Mount Gower (above).

**After the publish, the same day:** App run #37 (52792810257) from the default branch refreshed the download page. It
lists 113 files, 40 of Victoria and 73 of New South Wales, with app 0.1.37 (4,709,506 bytes). The 112 rows from before
are unchanged. The browser check passed, 18 of 18.

**The Android check of that run failed** after 6 of its 18 checks. The emulated phone's own launcher stopped responding,
and its message lay over the file picker, so the tap on the region file never arrived. The app is not the cause: its web
files are the same as in 0.1.36, where all 18 passed. In the next App run, #38 (below), all 18 passed again.

`S32E159` carries `builtBy: "NSW"` in the catalogue now. That made 113 built cells: Victoria's 40 and 73 of New South
Wales. With the mark, 118 pipeline tests, the golden test (5 of 5 cells identical), 47 app tests, the type check and the
browser done-check (18 of 18) pass, and the app's globe shows all 113 cells. The owner merged the change and the mark
into the default branch with pull request #7 (2 Jan 2027, 06:14 UTC, `5018d1c`). The golden test, started by hand on the
pull request's last commit, gave 5 of 5 cells identical.

**The app with the mark** is 0.1.38 (4,709,658 bytes; browser 18 of 18, Android 18 of 18), made by App run #38
(53258851238), started by hand after the merge, 06:15 to 06:24 UTC. Its globe shows all 113 built cells, and its credits
and the download page name the source of Lord Howe Island's heights. The app inside the public APK is the same as this
branch's local build. The page's 113 rows are unchanged.

### 4.14 The last 10 cells: the Queensland border, the ACT and Jervis Bay, 2 Jan 2027

The owner agreed to build the 10 cells of section 6, step 8 as a trial here, and to publish those that pass in one run:
`S29E148` to `S29E153` and `S30E151` (shared with Queensland), `S36E148` and `S36E149` (the ACT), and `S36E150` (Jervis
Bay Territory). All 10 passed. None was published before, so no file was replaced. With them all 83 new cells of New
South Wales are built. Only the 14 cells shared with Victoria are left (section 6, step 7).

**The trial:** 10 of 10 built in this session's container in 4 min 54 s, up to four at a time. They came to 45,251,368
bytes.

**The run:** Regions run #63 (53264396826) from this branch at commit `f99a2de`, 07:10 to 07:21 UTC. The OSM download
took 1 min 3 s (from the mirror in France, because Geofabrik did not answer), the 10 cells 8 min 27 s, and the whole run
11 min 17 s.

- **Before the build:** 118 pipeline tests passed, and the golden test gave 5 of 5 cells identical.
- **NSW's service:** every layer of every cell came with the count of section 8, at the first try.
- **The release** went from 114 to 124 files, and the index from 113 to 123 entries. The 113 region files that were
  there (id, size, date, digest) and their index entries are unchanged.
- **The files,** downloaded again, equal their index entries (SHA-256), 10 of 10.
- **Against the trial:** all 10 files are the same in every part (terrain, names, lines, areas, points), because the OSM
  extract is the same (2027-01-01T00:35:21Z). Only the build time in them differs. So every check of the trial holds for
  the published files, and the file checks were run on them again all the same.

| Cell | Bytes | Roads and tracks | Waterways | Water areas | Of these mainly dry | Points |
|---|---|---|---|---|---|---|
| `S29E148` | 2,661,880 | 1,239, 1,561 km | 28, 19 km | 104, 4,223 ha | 0, 0 ha | 55 |
| `S29E149` | 2,933,688 | 645, 1,713 km | 2,941, 3,747 km | 1,367, 7,815 ha | 0, 0 ha | 22 |
| `S29E150` | 3,414,032 | 2,088, 2,884 km | 3,111, 4,040 km | 1,909, 5,705 ha | 2, 23 ha | 83 |
| `S29E151` | 4,865,552 | 7,356, 5,163 km | 2,448, 1,753 km | 690, 5,640 ha | 0, 0 ha | 231 |
| `S29E152` | 5,928,416 | 10,286, 6,735 km | 45,664, 19,888 km | 6,359, 5,017 ha | 0, 0 ha | 584 |
| `S29E153` | 4,069,016 | 67,370, 10,694 km | 40,656, 15,628 km | 6,829, 494,191 ha | 0, 0 ha | 1728 |
| `S30E151` | 5,640,600 | 6,072, 3,861 km | 36,928, 22,150 km | 9,743, 6,098 ha | 0, 0 ha | 314 |
| `S36E148` | 6,187,616 | 18,352, 9,746 km | 73,857, 30,704 km | 5,093, 15,584 ha | 0, 0 ha | 1119 |
| `S36E149` | 6,682,400 | 181,198, 16,260 km | 79,668, 30,972 km | 10,956, 23,167 ha | 0, 0 ha | 1492 |
| `S36E150` | 2,868,168 | 18,229, 5,626 km | 35,217, 13,053 km | 2,639, 625,126 ha | 7, 19 ha | 835 |
| **All 10** | **45,251,368** | **312,835, 64,242 km** | **320,518, 141,956 km** | **45,689, 1,192,565 ha** | **9, 42 ha** | **6,463** |

The water areas of `S29E153` and `S36E150` include the sea. Heights go from −13.0 m to 1,910.4 m. The files keep the
terrain within 1 m of its source, and it is 82 % of the 10 files. The lowest point is a quarry on the Gold Coast
(153.426°E, 28.113°S), and the highest is Bimberi Peak on the ACT's border (1,913 m on maps).

**The Queensland side has lakes, but no rivers or creeks,** until Queensland is built (section 5):

- It has 952 lakes and dams, 17,705 ha, the largest Glenlyon Dam, Lake Coolmunda and Advancetown Lake. Nearly all of
  this is OSM's: the state's data holds only 304 small areas there, 254 ha (section 5). Of the waterways only 6 lie
  wholly there. `S29E148` has 28 waterways in all.
- Wide rivers are missing too. OSM has about 1,280 ha of them in Queensland, with canals, that the map draws as land,
  718 ha in `S29E153`. On the Gold Coast these are the Nerang River, Tallebudgera Creek and Currumbin Creek.
- Seven tidal lakes at Burleigh, about 100 ha together, are marked salt in OSM. So they are pale grey and not blue.

**The terrain against the state's own heights** (the check of section 4.12). 6,013 spot heights were compared: half are
within 3.4 m of the terrain, 90 % within 13.0 m, and 99 % within 25.4 m. 13 are over 25 m off everything within 100 m.
At 8 of these the state's own contours agree with the terrain, and 4 have no contour near. At 1 they agree with the spot
height: in the Richmond Range State Forest (152.733°E, 28.542°S) the terrain is about 30 to 40 m above the ground,
because its source measures the tree tops.

Of 841 summits with a height in OSM, 800 are within 25 m. 31 are over 30 m off, and 17 of these have contours of the
state nearby. At 8 of the 17 the contours agree with the terrain. Very steep tops are too low, because the terrain's
source rounds them off: Mount Warning has 1,102 m (label 1,156 m), Mount Lindesay 1,126 m (label 1,177 m), Pinnacle Hill
864 m (contours up to 940 m) and Nightcap 646 m (contours up to 670 m). On Mount Warning only the cone above 1,000 m is
affected. It is not the fault of Lord Howe Island, where whole mountains were missing.

**The shoreline:**

- **Known places:** `tools/checks/osm_sea.py` has 71 new ones, 47 on land and 24 at sea, for `S29E153` and `S36E150`.
  All are right on OSM's data and in the published files.
- **The strip rule** (section 4.5) closed 13 strips of land between NSW's water and the sea: 3 in `S29E153` (0.5 ha) and
  10 in `S36E150` (11.2 ha). None is left. None of the 9 mainly dry areas touches the sea.
- **Dry swamps** (section 4.9): `S36E150` has 7, 19 ha. The two largest stand at Cullendulla Creek north of Batemans Bay
  (6.6 and 3.0 ha). They are drawn in sand, with the creeks on top.
- **Small islands under water:** 32 of the 120 islands that OSM has in the two cells, 100 ha together, are drawn as
  water. 29 lie in `S29E153`. The largest are Big Island in the Tweed (17.5 ha) and Pelican Island at Batemans Bay (14.3
  ha). 9 were looked up in the state's data, and all 9 are mangrove swamp there. The adapter leaves mangroves out, so
  the water under them shows. The state has about 600 mangrove areas, in 13 coastal cells.

**The edges,** checked on the published files: 23. 8 lie between two of the 10, 13 touch published cells of New South
Wales, and 2 touch Victoria's files `S36E147` and `S37E148`.

- **Terrain:** the largest step is 1.000 m, and 0.25 m at Victoria's files. None is over the tolerance (1.001 m).
- **Roads:** 1,410 crossings, counted from both sides, all join. 34 trips between towns were planned with the app's own
  route code. All work.
- **Waterways:** between cells of New South Wales 2,373 of 2,374 ends join. The other one is a creek near Kyogle
  (153.0°E, 28.679°S) that ends at the edge in the state's data too. 3 more on the far side are short creeks that start
  on the edge, so nothing is missing. At Victoria's files 348 of 352 ends join, 9 of them by matching. Of the other 4,
  two run into a pool and a reservoir that Victoria's files have, and two have their other half 12 and 51 m away.
- **Lakes and river areas:** 258 stretches of water lie on an edge, counted from both sides. 236 have water on the other
  side, all with the same look. The other 22 are 11 to 398 m wide. The widest is a farm reservoir at 28.519°S on 150°E:
  53.8 ha of it lie in `S29E150`, and the 0.15 ha in `S29E149` are under the limit of 1 ha for lakes that only OSM has.
- **Lakes that ended on a straight line go on now:** Copeton, George and Jervis Bay.
- **Thin lines of land on an edge** (section 4.12): 3 are over 60 m long, the longest 110 m.

**The app:** 58 places were looked at in app 0.1.38 at phone size, and 12 of them again with the published files, with 0
external requests. The fullest map tile is 566 KB (Canberra), as in Sydney's cell (567 KB).

**Seen on the way:**

- **Four reservoirs have no name,** because the state's data has none: Corin Dam (280 ha), Cotter Dam (213 ha) and
  Bendora Dam (73 ha) in the ACT (`S36E148`), and Deep Creek Dam near Batemans Bay (51 ha, `S36E150`). OSM has their
  names. A lake of the state takes no name from OSM. That rule is shared code.
- **On foot from Nowra to Ulladulla** the app plans 131 km, not 66, because OSM marks three pieces of the Princes
  Highway north of Milton (1.4 km) as closed to walkers.
- **Not run:** the Android checks with these cells.

**After the publish, the same day:** App run #39 (53265653611) from the default branch refreshed the download page,
07:22 to 07:30 UTC. It lists 123 files, 40 of Victoria and 83 of New South Wales, with app 0.1.39 (4,709,658 bytes;
browser 18 of 18, Android 18 of 18). The web files in that app are the same as in 0.1.38.

The 10 cells carry `builtBy: "NSW"` in the catalogue now. All its 123 cells are built: Victoria's 40 and 83 of New South
Wales. With the marks, 118 pipeline tests, the golden test (5 of 5 cells identical), 47 app tests, the type check and
the browser done-check (18 of 18) pass. The owner merged the marks into the default branch with pull request #8 (2 Jan
2027, 08:09 UTC, `b42a96f`).

**The app with the marks** is 0.1.40 (4,709,634 bytes; browser 18 of 18, Android 18 of 18), made by App run #40
(53270348559), started by hand after the merge, 08:09 to 08:19 UTC. Its globe shows all 123 built cells, and the app
inside the public APK is the same as this branch's local build. The page's 123 rows are unchanged.

## 5. Border specifics

- **Victoria:**
  - The Murray is in NSW: the border is the top of its southern bank. So in the 14 shared cells the Murray comes
    from NSW data (core 12.2, rule 4).
  - East of the river's source, the border is the straight line to Cape Howe.
  - The 14 cells are published already. They are rebuilt once, last, with NSW water on the NSW side and Vicmap
    on the Victorian side.
  - The two sources were compared on the same ground on 29 Dec 2026: they hold the same lines (section 3.6).
- **Queensland:**
  - West of Mungindi the border runs 100–130 m north of 29°S, a cell edge (section 2.2). East of it the border follows
    rivers and ranges to Point Danger, which gives the 7 shared cells.
  - NSW Hydrography stops at the border (section 3.7, 29 Dec 2026). So the Queensland side of those cells shows only
    OSM lakes and 304 small areas, nearly all farm dams (254 ha), and no waterway lines, until Queensland is built
    (core 12.2, rule 2).
  - **The owner decided on 29 Dec 2026: build them now,** with the NSW cells. They are published since 2 Jan 2027
    (section 4.14). The Queensland session rebuilds each once, as the second state (core 12.2, rule 3). Until then each
    is one NSW source, uncut, so it needs no zones file.
- **South Australia:** the border drifts up to 268 m east of 141°E, so `S33E141` and `S34E141` hold 18 and 26 km² of
  South Australia, and by the rule they are shared with it (section 2.2). Until it is built, each is one NSW source,
  uncut, and NSW's data covers the strip. The South Australian session asks the owner whether to rebuild the two cells
  for strips 129–268 m wide.
- **ACT:** NSW Hydrography covers it (15,619 lines, 29 Dec 2026), so `S36E148` and `S36E149` take NSW water across the
  whole cell (built, section 4.14). The ACT's own data has not been surveyed. In the catalogue the ACT and Jervis Bay
  Territory are entries of their own, without a water source.
- **Jervis Bay Territory** (`S36E150`, 67 km²): NSW Hydrography covers it (160 lines, 29 Dec 2026), so the cell takes
  NSW water throughout (built, section 4.14).

## 6. Session plan (step 4 of core 13.1)

1. **Read** `CLAUDE.md`, the core and this file. Check that step 2 is built; if not, stop and ask the owner. *Done,
   29 Dec 2026.*
2. **Survey.** Finish section 4 with dates and counts, and report to the owner. *Done, 29 Dec 2026.*
3. **Adapter.** Write `pipeline/hydro_<source>.py` (core 13.4): `fetch`, `load` into the fixed classes,
   `source_note`, the tolerances; add it to `hydro.ADAPTERS`, and unit tests. The golden test must still pass (Victoria
   identical). *Done, 29 Dec 2026:* `pipeline/hydro_nswhydro.py`, 14 tests; the golden test gives 5 of 5 identical. The
   credit moved to step 4: until the catalogue names the source, the encoder would put NSW's credit into every
   Victorian file (it leaves out only the credits of sources it knows from the catalogue).
4. **Catalogue.** *Done, 29 Dec 2026* (section 2):
   - NSW's `hydro` is `nswhydro`, and its credit is in `src/shared/credits.ts` and in the catalogue. So **from now on
     the 14 cells shared with Victoria cannot be rebuilt without their zones files** (step 7).
   - 83 cells are new, with names written by hand. The land in the 15 Victorian cells with NSW land comes from the
     official boundary.
   - Queensland, the ACT and Jervis Bay Territory have state entries, without a water source.
   - NSW's outline is in `src/shared/outlines.ts`.
   - Nothing changes yet in Victoria's files, in the app's grid, outline and welcome line, or on the download page. The
     app's menu will show NSW's credit from the next app version on.
5. **Two pilot cells, built locally,** chosen by the owner on 29 Dec 2026:
   - **Inland: `S35E146`** (Griffith and the Murrumbidgee Irrigation Area). It tests channels, and its southern
     edge is the published Victorian cell `S36E146`. So it also tests edge matching, and a water seam between
     NSW and Vicmap data on a cell edge.
   - **Coastal: `S34E151`** (Sydney), the largest city cell. It tests time and size, as `S38E145` did for
     Melbourne.

   Run every gate in core section 10, compare the size with similar Victorian cells, look at both in the app,
   and report. *Done, 29 Dec 2026:* section 4.4. The land strips found there are closed (section 4.5), and both cells
   are published (section 4.6). The names of the big rivers and the brown rings on the harbour wait for the owner's
   decision.
6. **The NSW-only cells,** with Lord Howe Island and the 2 cells with a strip of South Australia: 73 in all, less the
   pilots: 71. Build them in a few runs (for example by rows), each run one batch on one OSM extract. After each run:
   the publish check, and edge joins against every built neighbour. Then mark its cells as built (step 9), before the
   next run: a run fits its cells only to neighbours that carry the mark.
   *Done, 30 Dec 2026:* the first 20 (section 4.7), the next 24 (section 4.8), 13 more (section 4.11), 13 on the coast
   (section 4.12), and Lord Howe Island, with the state's own heights (section 4.13).
7. **The 14 cells shared with Victoria, once:**
   1. Get the owner's approval.
   2. Make each cell's zones file with `pipeline/make_zones.py` from the official boundary (section 2.1; core 12.2). The
      tool reads one GeoJSON with each state's code in `properties.state`. Look at the Murray first (section 2.1), and
      settle where the boundary's own credit goes.
   3. Build with the border method, locally first.
   4. Compare each with its old file, per class.
   5. Publish in one run (the workflow keeps the old files), and run edge joins.
8. **The 7 cells shared with Queensland,** in this session (the owner's decision of 29 Dec 2026, section 5),
   **and the ACT and Jervis Bay cells,** as decided in section 5. *Done, 2 Jan 2027* (section 4.14).
9. **Mark NSW built** (`built: true`, `builtBy: "NSW"` on its cells) in the change that publishes its first cells. *Done
   for the pilots (section 4.6) and 71 more cells (sections 4.7, 4.8 and 4.11 to 4.13), 30 Dec 2026, and for the last 10
   (section 4.14), 2 Jan 2027.* The app's grid, outline and welcome line ("Victoria and New South Wales"), the "not
   loaded yet" file names and the download page follow from the catalogue. Still shared code (rule 3 of core 9.4):
   - the globe window in `scripts/build_world.py` 82: today `box(136, -44, 154, -31)`, but NSW reaches 28.2°S,
     and Lord Howe Island 159°E;
   - one lake of the globe's own map: below zoom 10 it draws Garnpung Lake blue, and that blue shows as an edge behind
     the sand-coloured dry lake of the region file (seen on 29 Dec 2026);
   - the README.
10. **Document:** finish this file (facts, build history, limits), and update the README.
11. **Pull request** when the owner asks for one. *The first was merged on 30 Dec 2026* (section 4.6).

## 7. Open checks

Answered by the survey (29 Dec 2026): the licence and credit (3.8), the coordinates (3.2), paging and speed (3.2),
density against Vicmap (3.6), the Queensland side (3.7), Jervis Bay Territory (3.7), and outages (3.9).

Settled later that day: the look of the mainly dry river areas (section 4.2), the official boundary (section 2.1) and
Lord Howe Island (section 2.2).

Answered by the first publish (section 4.6): NSW's service answers GitHub's machines.

Answered by the pilots (section 4.4), and waiting for the owner's decision: the names of big rivers (check 2), and bays
and harbours held as lakes (check 3). For the shared cells: NSW names the Murray along its whole length (760 lines, about
1,890 km, and 26 river areas, 15,843 ha), but the same two rules of the app apply to it.

Settled on 30 Dec 2026: the dry swamps and the links of rivers are drawn (section 4.9). Earlier that day the owner
had first left them off the map.

Answered on 30 Dec 2026 (check 7): Vicmap's service is back (section 4.10). Repeat its counts right before the 14 shared
cells are built (section 6, step 7).

Answered on 30 Dec 2026 (check 6): the dense cells (3.5) are no problem. `S31E152`, with the most water lines, is
6,751,304 bytes, and its fullest map tile is 51 KB (section 4.12). The largest file is still Victoria's `S38E145`.

Answered on 30 Dec 2026 (check 8): Lord Howe Island has the state's own heights (section 4.13).

Still open:

9. **The walking time on cliffs:** the app gives 69 hours for the way up Mount Gower (section 4.13). A lowest walking
   speed would cure it. That is the app, so shared code, and the owner's decision.
10. **Islands of mangrove drawn as water** (section 4.14). The adapter could draw the state's mangroves as wetland. Then
    the 13 coastal cells that have them would be rebuilt. The owner's decision.
11. **Reservoirs without a name in the state's data** (section 4.14). They could take OSM's name. That is shared code,
    and the owner's decision.

## 8. Counts of each cell

The baseline for the recovery check, taken on 29 December 2026 at 11:23 UTC. The box is the cell with 0.005° added on
each side, with `inSR` and `outSR` 7844 and `returnCountOnly`. `S29E148` was added at 13:35 UTC the same day, and the
column `dry` on 30 December 2026 at 10:26 UTC. Columns:

- `lines`: HydroLine; `areas`: HydroArea;
- `wet`: DLSArea, wet swamps and flood flats (`classsubtype IN (2,8)`); `dry`: DLSArea, dry swamps (`classsubtype`
  9). The adapter fetches both together, so its `dlsarea` count is `wet` + `dry`;
- `pts`: waterfalls, rapids and springs (`ancillaryhydrotype IN (3,4,6)`);
- the share of the lines (%) whose stated accuracy is up to 10 m, 15–20 m, and worse.

```
cell      lines  areas  wet  dry pts  <=10 15-20 worse
S29E148      63     58    2    0   0    44    43    13
S29E149    3156   1229    7    0   0    13    86     0
S29E150    3644   1903   40    0   0    18    75     7
S29E151    3248    584    5    0   0    38     4    58
S29E152   55781   6327  200    0  16    58    42     0
S29E153   49058   6640  207    0  15   100     0     0
S30E141   41945    450  306 4518   0    98     0     2
S30E142   18341    460  144 1878   0    98     0     2
S30E143    3855    587   77 1909   0    93     0     7
S30E144    5456    789  517 2004   2    92     0     8
S30E145    5630   1471   68 1065   1    95     0     5
S30E146    8066   1663  100 1237   2    92     2     6
S30E147    5302   1746   32    1   1    93     0     7
S30E148    5916   2713   14    6   1    59    12    29
S30E149    8633   3566   35    0   0    78    14     9
S30E150   34495   7359    9    0   8    18    70    12
S30E151   46654   9916   31    0   7    25    42    33
S30E152  110346   4502  519    2  35    32    68     0
S30E153   14876   3658  549    0   1    51    49     0
S31E141   21156    655  202 1432   0    97     0     3
S31E142   30558   1500  463  481   0    98     0     2
S31E143   19256    847  951  498   0    97     0     3
S31E144    7100   1260  767  462   0    92     0     8
S31E145    8413   1196  121   10   0    89     0    10
S31E146    3504   1281   30   18   0    50    46     4
S31E147   10694   3170  129   52   0    26    56    18
S31E148    4568   3869   49    0   0    61    36     4
S31E149   11489   5362   30    0   2    70     1    29
S31E150  105509   8896  109    0   7    10    90     0
S31E151   90903  16920   49    0  12    20    80     0
S31E152  132315   6319  298    0  71    56    44     0
S31E153    8892   1549  163    0   1    78    22     0
S32E141   91052    740   51    5   4    98     0     2
S32E142   21969    628   15   17   0    98     0     2
S32E143    6152    826  190    8   0    97     0     3
S32E144    7540    774  181   14   0    98     0     2
S32E145   11133   1139    7    0   1    96     0     4
S32E146    7767   2101    2    0   0    70    28     1
S32E147    7195   5145   81   10   0    32    54    15
S32E148    8358   8838   33    8  11     9    65    26
S32E149   24836   9271    6    0  23    13    58    29
S32E150   59133   7329   19    0   8    13    87     0
S32E151  125771   7819   52    0  97     8    92     0
S32E152  103512   6395  310    0  61    76    24     0
S32E153     124     18   33    0   0   100     0     0
S32E159     110      7    5    0   0   100     0     0
S33E141   19521    908  146    0   0   100     0     0
S33E142    5517    802  349    2   0    97     0     3
S33E143    5459    909  115   44   0    99     0     1
S33E144    4063   1081   84   98   0    84    14     2
S33E145    7958    889   28    9   0    77    23     0
S33E146    9497   3089   10    0   0    62    37     0
S33E147    4436   9100  184    0   0    12    74    14
S33E148   18553  13800   86    0  13    10    79    11
S33E149   66350  13169   32    0   7     3    90     8
S33E150   74760   7121   36    0   3    12    88     0
S33E151  105218  14796  499    0  17    43    57     0
S33E152   27085   4579  181    0   0    28    72     0
S34E141    7142   1438  226  221   0    99     0     1
S34E142    3819    902  161  113   0    97     0     3
S34E143    4965   1243   14  890   0   100     0     0
S34E144    2254   2190  117   47   0    24    54    22
S34E145    3865   2474   99    8   0    61    30     9
S34E146    5848   6908   56    0   1    48    31    21
S34E147    6603  11071   81    2   1    12    66    22
S34E148   21547  18547   22    0  10     2    61    37
S34E149  100908  15351   30    0  81     2    95     3
S34E150   95999  15049  330    1 166    59    41     0
S34E151   26810   4269  206    0  15    95     5     0
S35E141    1457    343   95    1   0    95     0     5
S35E142    1571    512  101  111   0    82     0    18
S35E143    1872   1611  280  894   0     9    61    30
S35E144   11121   3890  224   65   0    40    38    22
S35E145    9415   4246  444    0   0    68    28     4
S35E146   11775   8567  130    1   3    53    42     5
S35E147   10468  16723   76    0   2    15    71    14
S35E148   31085  17714   14    0   3    59    30    11
S35E149   88938  19635   48    0  11     6    90     4
S35E150   81690  13797  464    1 283    57    43     0
S35E151    2476     84   33    0  27   100     0     0
S36E143    3127   1298  180    1   0    83     5    12
S36E144    6402   6568  391    0   0    78    13    10
S36E145    4917   6852  288    0   0    70    23     7
S36E146    6456  16185  314    0   0    34    50    15
S36E147   70121  19221  150    0   0     7    93     0
S36E148   91924   5126  361    0  96    50    50     0
S36E149   96898  10984  385    0  13    93     7     0
S36E150   43472   2334  328    9 153    42    58     0
S37E144     327    466   19    0   0    91     0     9
S37E145       9     28    2    0   0    89     0    11
S37E146    1323    738  100    0   0    41     0    59
S37E147    1237    513   13    0   0    46    53     1
S37E148   49617   2574   76    0  14    73     1    26
S37E149  126150   6723  116    0  12    99     1     0
S37E150    9822    820  102    0   2   100     0     0
S38E148     701    234    5    0   0    75     0    25
S38E149   31763    873   79    0   4   100     0     0
S38E150      97      2    0    0   0   100     0     0
```

`S37E145` is listed because NSW reaches it (4.3 km²). It stays a Victorian cell.

## References

- [NSW Hydrography](https://data.nsw.gov.au/data/dataset/nsw-hydrography) ·
  [NSW Water theme](https://www.nsw.gov.au/environment-land-and-water/spatial-data-and-mapping/foundation-spatial-data-framework/water)
- [NSW_Water_Theme_multiCRS FeatureServer](https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Water_Theme_multiCRS/FeatureServer) ·
  [NSW_Physiography_Category_multiCRS FeatureServer](https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Physiography_Category_multiCRS/FeatureServer)
- [Geoscape Administrative Boundaries, State](https://services-ap1.arcgis.com/ypkPEy1AmwPKGNNv/arcgis/rest/services/State/FeatureServer/11)
  (Digital Atlas of Australia)
- [Spatial Services status page](https://spatialnsw.instatus.com) · product sheets of May 2018:
  [Hydro Line](https://data.nsw.gov.au/data/dataset/f04b2ae2-7cd4-41f9-93fa-ce68a15555e6/resource/9176747e-611a-4a7c-8169-c88dfbf3b8b1/download/datasetproducttitle_nsw-hydro-line.pdf),
  [Hydro Area](https://data.nsw.gov.au/data/dataset/db92c4b8-83dc-41d9-a0a4-740df838f24f/resource/90849e20-a947-4132-af90-f20300ada2f5/download/datasetproducttitle_hsw-hydro-area.pdf)
