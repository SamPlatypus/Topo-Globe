// usage: npx tsx tools/checks/roads-near.mts <file.topo> <lon> <lat> <radius_m>
// Every road/track/path chain in the file with a vertex within the radius of the point: its class, name and
// vertices (long chains shortened). Use it to see why a route snaps or joins where it does.
import { readFileSync } from 'node:fs';
import { Region } from '../../src/worker/region.ts';
import { RC } from '../../src/shared/vectorcodec.ts';

const RCN = Object.fromEntries(Object.entries(RC).map(([k, v]) => [v, k.toLowerCase()])) as Record<number, string>;
const [file, lo, la, rad] = process.argv.slice(2);
if (!file || !rad) throw new Error('usage: roads-near.mts <file.topo> <lon> <lat> <radius_m>');
const reg = new Region('near', new Uint8Array(readFileSync(file)), true);
const names = reg.nameTable();
const sc = reg.meta.vec.scale, lon0 = +lo, lat0 = +la, R = +rad;
const kx = 111320 * Math.cos((lat0 * Math.PI) / 180), ky = 110950;
for (let i = 0; i < reg.meta.vec.chunks.length; i++) {
  const L = reg.chunk(i).roads;
  for (let k = 0; k < L.n; k++) {
    const pts: string[] = [];
    let hit = false;
    for (let q = L.offsets[k]; q < L.offsets[k + 1]; q++) {
      const x = L.coords[2 * q] / sc, y = L.coords[2 * q + 1] / sc;
      if (Math.hypot((x - lon0) * kx, (y - lat0) * ky) <= R) hit = true;
      pts.push(`${x.toFixed(5)},${y.toFixed(5)}`);
    }
    if (hit) console.log(`${RCN[L.a0[k]]} "${L.name[k] >= 0 ? names[L.name[k]] : ''}" ${pts.length} pts: ${pts.length > 12 ? pts.slice(0, 3).join(' ') + ' ... ' + pts.slice(-4).join(' ') : pts.join(' ')}`);
  }
}
