# Zones files

One file per cell shared by two or more built states: `<ID>.geojson`, one polygon per state
(`properties.state`), which together cover the cell with no gap and no overlap. In such a cell each state's water
is cut to its zone (core 12.2 in `docs/BUILD_BLUEPRINT.md`). A shared cell without its zones file does not build.

Make one from an official state boundary dataset:

```sh
python pipeline/make_zones.py --id <ID> --boundaries <boundaries.geojson>
```

There are none yet: only Victoria is built.
