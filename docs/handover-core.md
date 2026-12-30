# Handover: the core session, 30 Dec 2026

The core session built Victoria and the shared code (step 2 of core 13.1), and wrote the blueprint. A fresh
thread takes over that role. New South Wales is built by its own session, on its own branch: this thread does not
build NSW cells.

## 1. Read first

1. `CLAUDE.md`.
2. `docs/BUILD_BLUEPRINT.md`. The NSW session has edited it since: 167 lines changed by 30 Dec. Read it as it is now, not
   as this file remembers it.
3. `docs/states/VIC.md`, and `docs/states/NSW.md` sections 1 and 4 (status, and the owner's decisions).
4. This file.

Fetch both branches first, as the NSW session merges into the default branch several times a day:

```sh
git fetch origin ccr-b4fed5af-s3mplh claude/great-gauss-aa50u2
```

## 2. Where things stand, 30 Dec 2026 about 14:00 UTC

| What | State |
|---|---|
| Default branch | `ccr-b4fed5af-s3mplh` at `ad991a8` (merge of pull request #4) |
| NSW branch | `claude/great-gauss-aa50u2` at `de8c4a2`; pull request #5 open (13 more cells marked built) |
| Release `regions-v1` ("Australia regions") | 100 assets: 40 `vic_`, 59 `nsw_`, and `regions-index.json` |
| Release `regions-archive` | 35 replaced files kept (prerelease) |
| Release `golden-v1` | 1 asset, `golden-inputs-v1.tar.xz`, 47,397,492 bytes, sha256 `bee087ddce05725d…`, made by the owner by hand on 29 Dec |
| Catalogue | 123 cells: Victoria 40, built; NSW 83, of which 46 marked built on the default branch and 59 on the NSW branch |
| States | VIC and NSW built; SA, QLD, ACT and JBT listed, not built |
| Download page | APK 0.1.33, built 30 Dec 13:42 UTC; title "offline topo maps of Victoria and New South Wales" |
| Tests on `ad991a8` | pipeline 107, OK; app 47 of 47 |
| Last runs | Regions #60, App #33, Golden #6: all succeeded |

## 3. Waiting for the owner

Both were asked on 30 Dec and not answered. Do neither without a yes.

1. **A test that compares the blueprint with the repo,** and naming the 9 scripts the blueprint misses (section 4).
   The test would fail when a script is not named, or a stated test count is wrong.
2. **The missing checks on the 59 published NSW cells,** run here or handed to the NSW session. They read files
   only: no rebuild, no workflow run.

The owner's last question was what to do with NSW, given the gap. The answer given: keep all published cells and let
the NSW session carry on; run the missing checks on the files; fix only what a check finds, and rebuild only the
cells that have that fault; fix the blueprint before the last 24 NSW cells.

## 4. The blueprint gap

Measured on `ad991a8`: of 41 scripts, the blueprint names 32. The pipeline (16 of 16), workflows (3 of 3) and
`scripts/` (2 of 2) are complete.

| Not named | What it checks | NSW so far |
|---|---|---|
| `tools/checks/poi-check.mjs` | toilets and fountains in a view's data against the number drawn | data complete (below); drawing not checked |
| `tools/checks/routes.mts` | routes from a list | covered: 30 routes with the app's route code, all work |
| `tools/checks/peak-max.mts`, `highest.mts` | summit heights against the terrain | pilots only (Griffith 22 of 23 within 10 m; Sydney 31 of 47, 46 within 25 m) |
| `tools/checks/osm_edge_joins.py` | edge joins on OSM, before a build | covered after the build: roads 644 of 645, then 654 of 654 |
| `tools/checks/osm_links.py` | link bridging on OSM | partly, through the routes |
| `tests/e2e/browser-donecheck.mjs`, `android-donecheck.mjs`, `fetch-region.sh` | the App workflow's 18 + 18 checks | the blueprint names only "the App workflow" |

All 6 `tools/checks` scripts came in one commit, `6069b36`, on 29 Nov.

**Toilets in the NSW files,** counted on 30 Dec in all 59 published files against the OSM extract of 23 Dec with the
pipeline's own rule: toilets 4,005 in the files and 4,001 in OSM; fountains 2,451 and 2,444. Only 3 cells differ
(`S34E151`, `S34E150`, `S32E150`), by 1 to 4, the files having more (a newer extract). The 4 cells with no toilets
have none in OSM either.

## 5. Victoria's wet and dry codes

Vicmap's `hy_water_area_polygon` has a field `waterbody_state`, values 1, 2 or empty. `pipeline/fetch_vicmap.py` does
not fetch it. The code list (HY_WATERBODY_STATE, VMREFTAB) is only an ordered Datashare download, not read. Code 1 sits
on usually dry lakes (Lake Tyrrell, Lake Albacutya), code 2 on lakes that always hold water (Wendouree, Wellington,
King, Colac, Boga); so 1 is taken to mean dry, unconfirmed. Counts, whole dataset: `wb_lake` 9,442 code 1 and 102,619
code 2 of 245,214; `wetland_swamp` 300 and 219 of 6,584. Swamps inside Victoria: 58 code 1 (8,574 ha), 43 code 2
(5,750 ha), 2,670 none (49,565 ha). A note with this went to the NSW session, which recorded it in `NSW.md`.

## 6. Decided by the owner: do not propose again

- **The Android check's screenshot timing** (the measure picture taken before the second leg draws; the "globe"
  picture taken before the menu folds): "No", 29 Dec. The checks themselves pass.
- **Lord Howe Island** is included whatever it measures (`"include": ["NSW"]` in the catalogue, `catalogue.states_in`).
- **`S37E145`** stays Victorian (the sliver rule).
- The Victorian items in `VIC.md` marked "decided 23 December 2026: not to be fixed".

## 7. Lessons from this thread

- **Size a change honestly.** I described a 9-line catalogue change for Lord Howe Island so that it sounded like a
  rewrite, and the owner dropped the island because of it. Say how many lines, which files, and whether it is needed at
  all.
- **Write down only what the owner decided.** I once recorded "left out, whatever the official boundary gives", which
  went further than the owner's words.
- **Answer a "why" first,** in plain words, and say plainly when the mistake is mine.
- **Look at the NSW branch before speaking about NSW.** It moved 39 commits in one day.
- **One question per message,** at the end, in its own paragraph.

## 8. Environment

- GitHub through `gh api` (REST) only.
- This session type cannot create, edit or delete releases (HTTP 403). The owner does release steps by hand: give
  them the file and the steps. Do not route around it, for example through a workflow.
- Vicmap's WFS, `https://opendata.maps.vic.gov.au/geoserver/wfs`, answered on 30 Dec (it gave HTTP 504 on 29 Dec).
- Nothing in the old thread's scratchpad is needed: every count above can be made again from the release, the
  service and the OSM mirror in `CLAUDE.md`.
