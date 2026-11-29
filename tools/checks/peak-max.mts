// usage: npx tsx tools/checks/peak-max.mts <file.topo> <radius in arc-seconds> lon,lat,label ...
// For a mapped summit: the DEM height at its mapped position, and the highest grid post within the radius,
// with its distance and bearing (WGS84) from the mapped point.
import { readFileSync } from 'node:fs';
import { Region } from '../../src/worker/region.ts';
import { inverse } from '../../src/shared/geo/geodesic.ts';

const [file, rad, ...pts] = process.argv.slice(2);
if (!file || !pts.length) throw new Error('usage: peak-max.mts <file.topo> <radius arcsec> lon,lat,label ...');
const reg = new Region('peak', new Uint8Array(readFileSync(file)), true);
const R = +rad;
for (const p of pts) {
  const [lo, la, ...lab] = p.split(',');
  const lon0 = Math.round(+lo * 3600) / 3600, lat0 = Math.round(+la * 3600) / 3600;
  let best = -Infinity, bl = 0, bt = 0;
  for (let dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) {
    const e = reg.elevation(lon0 + dx / 3600, lat0 + dy / 3600);
    if (e != null && e > best) { best = e; bl = lon0 + dx / 3600; bt = lat0 + dy / 3600; }
  }
  const g = inverse(+la, +lo, bt, bl);
  console.log(`${lab.join(',')}: DEM at point ${reg.elevation(+lo, +la)?.toFixed(1)} m; highest post within ±${R}″ ${best.toFixed(1)} m at ${bl.toFixed(5)},${bt.toFixed(5)} (${Math.round(g.s12)} m away, bearing ${Math.round((g.azi1 + 360) % 360)}°)`);
}
