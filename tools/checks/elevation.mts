// usage: npx tsx tools/checks/elevation.mts <file.topo> lon,lat[,label] ...
// The height at each point exactly as the app computes it (bilinear on the 30 m grid), and the highest value
// within ±1″ of it, which shows how much a narrow summit is under-sampled at 30 m.
import { readFileSync } from 'node:fs';
import { Region } from '../../src/worker/region.ts';

const [file, ...pts] = process.argv.slice(2);
if (!file || !pts.length) throw new Error('usage: elevation.mts <file.topo> lon,lat[,label] ...');
const reg = new Region('elev', new Uint8Array(readFileSync(file)), true);
for (const p of pts) {
  const [lo, la, ...lab] = p.split(',');
  const lon = +lo, lat = +la;
  let mx = -Infinity;
  for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) mx = Math.max(mx, reg.elevation(lon + dx / 3600, lat + dy / 3600) ?? -Infinity);
  console.log(`${lab.join(',') || p}: ${reg.elevation(lon, lat)?.toFixed(1)} m (max within ±1″: ${mx.toFixed(1)} m)`);
}
