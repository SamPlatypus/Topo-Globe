// usage: npx tsx tools/checks/routes.mts <spec>
//   spec, as JSON inline or a .json file:
//     { "files": ["work/regions/vic_S38E142.topo", ...], "routes": [{ "name": "pinnacle", "from": [lon, lat], "to": [lon, lat] }] }
// Builds the app's own walking graph (RoadGraph, the way the worker does) from all the files together and
// plans each route without a browser. Prints the length on the WGS84 ellipsoid, the walking time (Tobler),
// how far each end was moved onto the connected network, and the named legs of 30 m or more. Fast; use it to
// choose routes before running region-check.mjs. The views in a region-check spec are ignored.
import { readFileSync } from 'node:fs';
import { Region } from '../../src/worker/region.ts';
import { World } from '../../src/worker/tiles.ts';
import { RoadGraph, type RoadInput } from '../../src/shared/calc/routing.ts';
import { inverse } from '../../src/shared/geo/geodesic.ts';
import { RC } from '../../src/shared/vectorcodec.ts';
import { readSpec } from './lib/spec.mjs';

const RCN = Object.fromEntries(Object.entries(RC).map(([k, v]) => [v, k.toLowerCase()])) as Record<number, string>;

const spec = readSpec(process.argv[2]);
const world = new World();
for (const f of spec.files as string[]) world.regions.push(new Region(f.split('/').pop()!, new Uint8Array(readFileSync(f)), true));
const inputs: RoadInput[] = [];
for (const r of world.regions) {
  const names = r.nameTable();
  for (let i = 0; i < r.meta.vec.chunks.length; i++) {
    const c = r.chunk(i).roads;
    if (c.n) inputs.push({ coords: c.coords, offsets: c.offsets, cls: c.a0, flags: c.a1, name: c.name, names, n: c.n });
  }
}
const g = new RoadGraph(inputs, world.regions[0].meta.vec.scale, (lon, lat) => world.elevation(lon, lat));
console.log(`graph: ${g.nodes} nodes, ${g.edges} edges from ${world.regions.map((r) => r.key).join(' + ')}`);
for (const rt of spec.routes as { name: string; from: [number, number]; to: [number, number] }[]) {
  const t0 = Date.now();
  const res = g.route(rt.from[0], rt.from[1], rt.to[0], rt.to[1]);
  if ('error' in res) { console.log(`${rt.name}: ERROR ${res.error}`); continue; }
  let m = 0;
  for (let k = 1; k < res.coords.length; k++) m += inverse(res.coords[k - 1][1], res.coords[k - 1][0], res.coords[k][1], res.coords[k][0]).s12;
  const legs = res.legs.filter((l) => l.metres >= 30).map((l) => `${l.name || '(' + RCN[l.cls] + ')'} ${Math.round(l.metres)}`).join(' > ');
  console.log(`${rt.name}: ${(m / 1000).toFixed(2)} km, ${Math.round(res.seconds / 60)} min, ${Date.now() - t0} ms, ends moved ${res.snapMetres.map((v) => Math.round(v)).join('/')} m :: ${legs}`);
}
