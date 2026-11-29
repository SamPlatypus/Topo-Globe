// usage: npx tsx tools/checks/highest.mts <file.topo> <west> <south> <east> <north>
// The six highest separate high points in a box (scanned every 3″; picks at least about 0.02° apart).
import { readFileSync } from 'node:fs';
import { Region } from '../../src/worker/region.ts';

const [file, w, s, e, n] = process.argv.slice(2);
if (!file || !n) throw new Error('usage: highest.mts <file.topo> <west> <south> <east> <north>');
const reg = new Region('highest', new Uint8Array(readFileSync(file)), true);
const top: [number, number, number][] = [];
for (let lat = +s; lat <= +n; lat += 3 / 3600) for (let lon = +w; lon <= +e; lon += 3 / 3600) {
  const v = reg.elevation(lon, lat);
  if (v != null) top.push([v, lon, lat]);
}
top.sort((a, b) => b[0] - a[0]);
const picked: [number, number, number][] = [];
for (const t of top) {
  if (picked.every((p) => Math.hypot((p[1] - t[1]) * 0.8, p[2] - t[2]) > 0.02)) picked.push(t);
  if (picked.length >= 6) break;
}
for (const p of picked) console.log(`${p[0].toFixed(0)} m at ${p[1].toFixed(4)},${p[2].toFixed(4)}`);
