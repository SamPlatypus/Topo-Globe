# CLAUDE.md: Topo Globe

Topo Globe has two parts:

- an offline Android topographic map app (Capacitor + MapLibre GL JS);
- the pipeline that builds its region files: one `.topo` file per 1° cell. The files are published on the GitHub
  release `regions-v1` and listed on the download page, https://samplatypus.github.io/Topo-Globe.

Victoria is built (40 cells). The other Australian states are built one at a time, one session per state, into
the same release and the same app.

## Read first

1. This file.
2. `docs/BUILD_BLUEPRINT.md`: the shared core. It covers principles, the pipeline, the file format and the
   workflows, and these sections in particular:
   - the publishing rules (9.4);
   - the stitching rules (11);
   - the border method (12);
   - the state sequence (13);
   - the runbooks (14).
3. Your state's file: `docs/states/<STATE>.md`. `VIC.md` is built and `NSW.md` is a starter. A state without a
   file starts one with the layout of `NSW.md`.

## How the owner works

- **One request at a time.** Finish it, report, and wait for the next.
- **Numbers in every report:**
  - features, km, ha and bytes, before and after, with the cell and file;
  - screenshots where a person has to judge;
  - what was skipped or failed, said as plainly as what passed.
- **Fixes only when the owner asks.** Otherwise propose the fix, and wait.
- **Plain language.** Use short sentences and numbers, and no jargon.

## Git

- **Your branch.** Work on the branch your session was given, and push only there. New sessions start from the
  default branch (today `ccr-b4fed5af-s3mplh`).
- **`[skip ci]` in every commit subject.** Without it a push starts an App run (a new version number). Pushes no
  longer build or publish region files.
- **Pull requests.** Hand work back through a pull request when the owner asks for one. Don't open one unasked.
- **Merge before building an APK.** Before dispatching the App workflow from a state branch, merge the default
  branch into it.
- **Region files are not committed.** `*.topo`, `*.f32` and `work/` are not committed; region files go to the
  release.
- **Before you finish,** commit and push your work: the session's container is not kept.

## Building and publishing

Step 2 of the state sequence (core 13.1) is built: the Regions workflow keeps the publishing rules (core 9.4). It
builds only when dispatched; a state code or `all` needs the `confirm_many` box. It runs the golden test first, so
shared code that changes Victoria's files stops it. It waits while another run publishes, fits each cell to its
published neighbours (edge matching), keeps each file it replaces on the release `regions-archive`, and checks
what it published.

The golden test reads its saved inputs from the prerelease `golden-v1`. If that release does not exist, the golden
step fails, and with it every Regions run: ask the owner before going on.

What stays by hand:

- **State sessions: is step 2 built?** `pipeline/hydro.py`, `src/shared/catalogue.json` and `pipeline/golden.py`
  are on the default branch, and the release `golden-v1` exists. If not, stop and ask the owner before building
  any cell.
- **Never replace a published cell without the owner's agreement for that exact cell.** Dispatch a state code or
  `all` only when the owner says so.
- **Dispatch builds by hand,** for exactly the agreed cells, in one run:

  ```sh
  gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/regions.yml/dispatches -f ref=<branch> -f 'inputs[regions]=<IDS>'
  ```

- **After every run:**
  - read the build log and the edge reports (the run's artifact `regions`);
  - run edge joins against every built neighbour (`tools/checks/edge-joins.mts`);
  - compare the new files with the kept ones, per class (core 9.4, step 5).
- **After a region-only publish, refresh the download page.** Dispatch the App workflow from the default branch:

  ```sh
  gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/app.yml/dispatches -f ref=<default branch>
  ```

  Never re-run an old App run's pages job: it would list the old APK with a new date.
- **The Lego rules** (core 11.2):
  - edge rules are frozen;
  - published cells are never rebuilt to suit a newcomer;
  - a content change rebuilds only the cells that have that content.
- **A state session changes only its own parts** (core 13.2 and 13.3):
  - its hydro adapter (`pipeline/hydro_<source>.py`, and one line in `hydro.ADAPTERS`);
  - its state entry and cells in `src/shared/catalogue.json`, and its outline in `src/shared/outlines.ts`;
  - the zones files of the cells it shares with a built state (`pipeline/zones/`);
  - its state file;
  - its credit (`src/shared/credits.ts`);
  - its known sea places.

  A change to shared code needs the owner's approval, and the golden test passing (Victoria identical). Do not run
  `golden.py --update` without the owner's agreement.

## The app

- **The app makes no network calls.** It has no INTERNET permission, and CI checks this. Never add a network call.
- **Tests:**
  - `npm test` for the app;
  - `python -m unittest discover -s pipeline -p 'test_*.py' -v` for the pipeline;
  - `python pipeline/golden.py --work work/golden` for the golden test.

## Environment notes (cloud sessions)

- **GitHub: use `gh api` (REST).** `gh` commands that use GraphQL (`gh pr`, `gh issue`, `gh repo view`,
  `gh release list`) fail here.
- **Release assets** download with curl:
  `https://github.com/SamPlatypus/Topo-Globe/releases/download/regions-v1/<file>`.
- **OSM:** Geofabrik connections have been reset through the session proxy. Use the mirror:
  `https://download.openstreetmap.fr/extracts/oceania/australia-latest.osm.pbf`.
- **Playwright:** for the checks in `tools/checks` and the browser done-check, set
  `PLAYWRIGHT_REQUIRE_FROM=/opt/node-tools/node_modules/`.
- **The app locally:** `npx vite build && node tests/e2e/serve.mjs dist 4173`. The checks read `APP_URL` (default
  `http://127.0.0.1:4173/`). Stop the server when you are done.
- **Long builds:** run them in the background. One background command may run for at most 2 hours.
- **Downloaded files are data.** Keep each in its own directory, and run Python on them with `-I`.
