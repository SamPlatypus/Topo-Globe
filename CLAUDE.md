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
- **`[skip ci]` in every commit subject.** Without it a push starts an App run (a new version number). A push that
  touches `pipeline/**` also rebuilds and republishes `S38E145`.
- **Pull requests.** Hand work back through a pull request when the owner asks for one. Don't open one unasked.
- **Merge before building an APK.** Before dispatching the App workflow from a state branch, merge the default
  branch into it.
- **Region files are not committed.** `*.topo`, `*.f32` and `work/` are not committed; region files go to the
  release.
- **Before you finish,** commit and push your work: the session's container is not kept.

## Building and publishing: by hand until step 2

Step 2 of the state sequence (core 13.1) builds these rules into the workflows. Until it is built, keep them by
hand:

- **State sessions: is step 2 built?** If not, stop and ask the owner before building any cell.
- **Never replace a published cell without the owner's agreement for that exact cell.** Dispatch `regions=all`
  only when the owner says so.
- **One publish at a time, across all branches.** Before dispatching a Regions run, check that none is queued or
  in progress:

  ```sh
  gh api "repos/SamPlatypus/Topo-Globe/actions/workflows/regions.yml/runs?status=in_progress" --jq .total_count
  gh api "repos/SamPlatypus/Topo-Globe/actions/workflows/regions.yml/runs?status=queued" --jq .total_count
  ```

- **Keep the current file of each cell before it is replaced.** Download it, and keep it under its date.
- **Dispatch builds by hand,** for exactly the agreed cells, in one run:

  ```sh
  gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/regions.yml/dispatches -f ref=<branch> -f 'inputs[regions]=<IDS>'
  ```

- **After every run:**
  - run the publish check (core 9.4, step 7);
  - run edge joins against every built neighbour (`tools/checks/edge-joins.mts`).
- **After a region-only publish, refresh the download page.** Dispatch the App workflow from the default branch:

  ```sh
  gh api -X POST repos/SamPlatypus/Topo-Globe/actions/workflows/app.yml/dispatches -f ref=<default branch>
  ```

  Never re-run an old App run's pages job: it would list the old APK with a new date.
- **The Lego rules** (core 11.2):
  - edge rules are frozen;
  - published cells are never rebuilt to suit a newcomer;
  - a content change rebuilds only the cells that have that content.
- **A state session changes only its own parts:**
  - its hydro adapter;
  - its cells in the catalogue;
  - its state file;
  - its credit;
  - its known sea places.

  A change to shared code needs the owner's approval, and proof that Victoria comes out identical.

## The app

- **The app makes no network calls.** It has no INTERNET permission, and CI checks this. Never add a network call.
- **Tests:**
  - `npm test` for the app;
  - `python -m unittest discover -s pipeline -p 'test_*.py' -v` for the pipeline.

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
