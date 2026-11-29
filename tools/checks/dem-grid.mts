// usage: npx tsx tools/checks/dem-grid.mts <file.topo> <lon> <lat> <half-width in arc-seconds>
// The grid-post heights around a point, north up, 1″ apart; * marks the post nearest the point.
import { readFileSync } from 'node:fs';
import { Region } from '../../src/worker/region.ts';

const [file, lo, la, h] = process.argv.slice(2);
if (!file || !h) throw new Error('usage: dem-grid.mts <file.topo> <lon> <lat> <half-width arcsec>');
const reg = new Region('grid', new Uint8Array(readFileSync(file)), true);
const lon0 = Math.round(+lo * 3600) / 3600, lat0 = Math.round(+la * 3600) / 3600, H = +h;
for (let dy = H; dy >= -H; dy--) {
  let row = '';
  for (let dx = -H; dx <= H; dx++) row += (reg.elevation(lon0 + dx / 3600, lat0 + dy / 3600) ?? NaN).toFixed(0).padStart(5) + (dx === 0 && dy === 0 ? '*' : ' ');
  console.log(row);
}
