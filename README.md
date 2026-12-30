# Topo Globe

Offline 3D topographic maps of Victoria for Android (Capacitor). The app opens on a 3D globe; tapping a loaded region flies into a 3D terrain map with 10 m contours, hillshade, steep-ground colouring, OpenStreetMap roads/tracks/paths and Vicmap waterways. **The app makes no network calls** – the APK does not even request the INTERNET permission – and every calculation runs on the phone.

*by @SamAndNinjaCat*

## Downloads

- Test APKs: the GitHub Pages download page of this repository (`https://samplatypus.github.io/Topo-Globe/`), rebuilt by the **App** workflow on every push together with the automated done-check results. The workflow deploys the page itself, which needs **Settings → Pages → Source: GitHub Actions** (GitHub does not deploy branch pushes made by a workflow). Every APK is also kept on the `gh-pages` branch, e.g. `https://raw.githubusercontent.com/SamPlatypus/Topo-Globe/gh-pages/apk/topo-globe-0.1.11.apk`.
- Region files: release **`regions-v1`** (`vic_<ID>.topo`), built by the **Regions** workflow. It runs only when dispatched for named cells, keeps each file it replaces on the release `regions-archive`, and runs the golden test first (`docs/BUILD_BLUEPRINT.md` 9.2 and 9.4).

## Regions

Victoria is split into 40 one-degree cells (about 88 × 111 km), aligned with the Copernicus GLO-30 tiles and named by their south-west corner (`S38E145` = 38–37° S, 145–146° E). Each file holds:

| Layer | Source | Encoding |
|---|---|---|
| Elevation | Copernicus DEM GLO-30, full 1″ grid (3601 × 3601 incl. shared edges) | TGD1: 8-neighbour predictor + slope-adaptive quantisation (0.5 m on ground flatter than 1:6, 1 m to 1:3, 2 m steeper → contour lines move ≤ 3 m) + context-modelled binary range coding, in independent 240 × 240 blocks |
| Roads, tracks, paths, walker POIs | OpenStreetMap (Geofabrik Australia extract) | TGV1: junction-preserving chains, Douglas-Peucker 2 m, 2e-5° grid, delta + range coding in 8 × 8 chunks |
| Coastline (sea) | OpenStreetMap `natural=coastline` (land on the left of each way) | sea polygons for the cell, 3 m simplification with cell-edge vertices kept, split along the 8 × 8 chunk grid; the app draws land and sea from them inside loaded regions (zoom ≥ 8) instead of the bundled 1:10M world coastline |
| Waterways, water bodies, waterfalls/springs | Vicmap Hydro (DataVic WFS) | as above, 4 m simplification (1:25 000 product) |

Neighbouring regions share their edge samples and their boundary-crossing road segments (the nodes on both sides of each edge are never simplified away, and where two nodes round to the same grid point, the one moved aside never crosses a region edge), so contours and walking routes continue across region edges. Car-park aisles, driveways, sidewalks and crossings are left off the map, except the shortest pieces that join walking networks which would otherwise be separate (for example a trail that starts from a car-park aisle), and short cuts: a car-park aisle, crossing, sidewalk or pedestrian area of up to 500 m whose two ends are otherwise more than 1 km further apart on foot (for example a campground reached from its entrance road only through the car park, but also by a long loop walk). Driveways are never kept as short cuts, as they are often private. Those two tests look at one region's networks only, so the regions either side of an edge could decide differently about a piece that crosses it, and the one that kept it would end a path in a stub at the edge; such pieces are left out on both sides. Nothing is derived from elevation: streams are only the mapped Vicmap features.

Lakes, reservoirs and pondages are drawn blue, wetlands pale blue, and salt lakes and salt pans pale grey with a grey-blue shore. Lakes and river areas that the state's data calls mainly dry are drawn sand, and the lakes have "(dry)" after the name (New South Wales; Vicmap does not say so). Where a harbour or a river mouth in the state's data ends short of the sea, and OpenStreetMap has water between the two, it is stretched to the sea (New South Wales). Vicmap leaves some water bodies out, notably coastal lagoons such as Mallacoota Inlet, Sydenham Inlet and Lake Yambuk; an OpenStreetMap lake or lagoon (`natural=water`, not a river or canal, and not tagged intermittent or seasonal: those are mostly lake beds that are dry in most years, like the flood flats Vicmap leaves out) of 1 ha or more that Vicmap water covers less than a fifth of, and Vicmap flood flats (`flat_sti`) no more than 30% of, is added as a lake with its OSM name, less what the coastline already makes sea. An OpenStreetMap salt pond (`landuse=salt_pond`, in use or disused) that Vicmap water covers less than a fifth of is added the same way as a salt pan, from 150 m² up and whatever flood flats lie under it: the 129 disused ponds of the old saltworks east of Lara. A lake is salt where Vicmap types it so (`wb_lake_salt`, `pondage_saltpan`) or where OpenStreetMap salt water (water or a wetland tagged `salt=yes`, or `landuse=salt_pond`) covers at least half of it: Vicmap types Lake Tyrrell and Lake Corangamite as plain lakes. Lakes are drawn over the watercourses, so a river's course across a lake is hidden wherever the lake is drawn (and still shows where the lake is too small to draw at that zoom); a watercourse's name is left off where it runs more than 10 m inside a lake, so no river name is placed on a lake. Each region file's header lists its salt water bodies per chunk (`ChunkRef.salt`), so app versions from before this change still draw them, as ordinary lakes. Named lakes and wetlands are labelled once each, at the point inside the water farthest from its shores, from the zoom at which the water body covers about 3000 square pixels (55 × 55); where Vicmap or a region edge splits a lake into pieces, the pieces with its name within 2 km of each other share one label, on the biggest; salt ones are labelled with "(salt)" after the name. Flats subject to inundation (`flat_sti`) are left off the map.

Build one region locally (needs Python 3.12 with `pipeline/requirements.txt`, Node 22, optionally `osmium-tool`):

```sh
npm ci
python pipeline/build_region.py --id S38E145 --osm australia-latest.osm.pbf --out dist-regions
```

Add `--neighbours <folder>` with the published files of the cell's neighbours to fit its edges to them (`pipeline/edge_match.ts`). The cells, their names and file names are in the national catalogue, `src/shared/catalogue.json`; each state's water comes through its adapter, `pipeline/hydro_<source>.py` (Victoria: `hydro_vicmap.py`).

## Calculations (all offline, on the phone)

- **Distance, bearing, area** – WGS84 ellipsoid, Karney's algorithms (GeographicLib); cross-checked against Vincenty in the tests.
- **Grid references** – MGA2020 zones 54/55 (GRS80 Transverse Mercator, Krüger series to n⁸, matches PROJ to < 1 mm), 100 km square letters and 6/8-figure references; grid convergence for grid bearings. GPS positions are moved from WGS84/ATRF2014 to GDA2020 with the Australian plate motion model before a grid reference is shown.
- **Magnetic declination** – bundled World Magnetic Model WMM2025, degree-12 spherical-harmonic synthesis (passes all 100 official test values); bearings shown true, magnetic and grid.
- **Elevation** – bilinear interpolation of the 30 m grid.
- **Contours** – marching squares on the phone from the native grid; 10 m (index 50 m) from zoom 14, 20/100 m at 13, 50/250 m at 12, 100/500 m at 11, 200/1000 m at 10.
- **Hillshade, slope, steep ground** – multidirectional hillshade; slope from central differences with ellipsoidal grid spacing, coloured from 15° to ≥ 40°.
- **Profiles** – geodesic legs sampled every ≤ 15 m; ascent/descent on a 45 m moving average with a 3 m hysteresis (rejects DEM noise).
- **Walking routes** – A* on mapped tracks, paths and roads (private and no-foot ways excluded); edge time from Tobler's hiking function with elevations sampled every ≤ 30 m; admissible straight-line heuristic at 6 km/h. Taps are snapped to the nearest start and end on one connected network (within 1.5 km), so a tap beside a dead-end path still plans; the route panel says when a tap was moved 40 m or more.
- **Toilets** – shown as a plain "WC" (no names) on a layer that gives way to the other labels (street names, lake names and the other map symbols): where one of them is in the way, the WC moves just beside its spot (about 10 px, 75 m at zoom 13), so a lookout or camp name next to a trailhead toilet does not hide it; where they crowd, one per ~2 km cell shows from zoom 13, one per ~500 m cell from 14, one more per ~160 m cell from 15, and all from 16 (an isolated toilet from 13).
- **Drinking fountains** – thinned the same way where they crowd: one per ~1 km cell from zoom 13, ~500 m at 14, ~160 m at 15, all from 16 (an isolated fountain always shows from 13). Every point stays in the map data, tagged with the zoom it shows from; the map style shows or hides it. The cell sizes are for Victoria's latitudes (at the equator the same cells are about a quarter bigger). The **Facilities** switch in Map layers hides toilets and drinking fountains.
- **GPS** – raw GNSS (Android GPS provider, no network location), accuracy circle, satellites-in-view/used while waiting for a slow first fix with no phone signal.
- **Waypoints** – written to app storage with fsync + atomic rename (survive crashes and reboots).
- **Budget phones** – a frame-rate governor steps render resolution, labels, slope shading, pitch and finally 3D down when frames get slow, and back up when they are fast.

## Development

```sh
npm ci
npm test                 # unit tests: codecs, geodesy, MGA2020, WMM2025, contours, Tobler, A*, edge matching
python -m unittest discover -s pipeline -p 'test_*.py'   # pipeline unit tests
python pipeline/golden.py --work work/golden             # golden test: Victoria's vectors unchanged
npx vite build           # web bundle in dist/
npx cap sync android && (cd android && ./gradlew assembleDebug)
node tests/e2e/serve.mjs dist 4173 & node tests/e2e/browser-donecheck.mjs http://127.0.0.1:4173/ vic_S38E145.topo out
```

`tests/e2e/android-donecheck.mjs` is the phone done-check run on an Android emulator in CI: airplane mode, the real Android file picker, emulator GNSS, waypoint, profile, route, then `adb reboot` and a check that the waypoint survived.

`docs/BUILD_BLUEPRINT.md` is the operating manual of the map build, shared by every Australian state. It covers:

- the principles, sources and licences;
- the pipeline, stage by stage;
- the region file and app contracts;
- the CI and publishing workflows, the checks and the runbooks;
- how cells fit together across region and state edges, including cells shared by two states;
- how a new state is added.

Each state has its own file in `docs/states/`: `VIC.md` (built) and `NSW.md` (starter). `CLAUDE.md` is the brief every build session reads first.

`tools/checks/` holds the scripts used to check each new region file: views and routes in the real app, edge joins with neighbours, named places, heights, and checks against the OSM extract (see its README).

Test APKs are signed with a committed **test-only** key (`android/app/test-signing.keystore`) so that newer test builds install over older ones without losing data. Do not use it for store releases.

## Credits

- Roads, tracks, paths and POIs © OpenStreetMap contributors, ODbL 1.0 – openstreetmap.org/copyright. Region files are a derived database, also under the ODbL.
- Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
- Vicmap Hydro © State of Victoria (Department of Transport and Planning), CC BY 4.0.
- World Magnetic Model WMM2025 – NOAA NCEI and BGS (public domain). Natural Earth (public domain).
- Software: MapLibre GL JS (BSD-3-Clause), GeographicLib (MIT), fflate (MIT), Capacitor (MIT).
