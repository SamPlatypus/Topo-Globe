// usage: npx tsx tools/checks/find-names.mts <file.topo> <regex>
// Lists the named POIs, roads/tracks/paths and waterways whose name matches (case-insensitive) and where they
// are: a POI's position (and height, if mapped); for a line, how many pieces, their total length and the first
// point. DUMP=1 also prints each piece's ends, length and (for tracks and paths) its sac_scale code.
// Use it to find coordinates for views and route ends.
import { readFileSync } from 'node:fs';
import { Region } from '../../src/worker/region.ts';
import { PT, RC, WC } from '../../src/shared/vectorcodec.ts';

const byValue = (o: Record<string, number>) => Object.fromEntries(Object.entries(o).map(([k, v]) => [v, k.toLowerCase()])) as Record<number, string>;
const PTN = byValue(PT), RCN = byValue(RC), WCN = byValue(WC);

const [file, pat] = process.argv.slice(2);
if (!file || !pat) throw new Error('usage: find-names.mts <file.topo> <regex>');
const re = new RegExp(pat, 'i');
const reg = new Region('find', new Uint8Array(readFileSync(file)), true);
const meta = reg.meta;
const names = reg.nameTable();
const sc = meta.vec.scale;
const lat0 = (meta.bounds[1] + meta.bounds[3]) / 2;
const kx = 111320 * Math.cos((lat0 * Math.PI) / 180), ky = 110950; // metres per degree, near enough for lengths
const at = (x: number, y: number) => `${(x / sc).toFixed(5)},${(y / sc).toFixed(5)}`;
const seen = new Map<string, { n: number; len: number; at: string }>();
for (let i = 0; i < meta.vec.chunks.length; i++) {
  const ch = reg.chunk(i);
  const P = ch.pois;
  for (let k = 0; k < P.n; k++) {
    const nm = P.name[k] >= 0 ? names[P.name[k]] : '';
    if (re.test(nm)) console.log(`poi ${PTN[P.type[k]]} "${nm}" ${at(P.x[k], P.y[k])}${Number.isFinite(P.ele[k]) && P.ele[k] ? ' ' + P.ele[k] + ' m' : ''}`);
  }
  for (const [kind, L] of [['road', ch.roads], ['water', ch.water]] as const) {
    for (let k = 0; k < L.n; k++) {
      const nm = L.name[k] >= 0 ? names[L.name[k]] : '';
      if (!re.test(nm)) continue;
      const a = L.offsets[k], b = L.offsets[k + 1];
      let len = 0;
      for (let q = a + 1; q < b; q++) len += Math.hypot(((L.coords[2 * q] - L.coords[2 * q - 2]) / sc) * kx, ((L.coords[2 * q + 1] - L.coords[2 * q - 1]) / sc) * ky);
      const key = `${kind} ${kind === 'road' ? RCN[L.a0[k]] : WCN[L.a0[k]]} "${nm}"`;
      const e = seen.get(key) ?? { n: 0, len: 0, at: at(L.coords[2 * a], L.coords[2 * a + 1]) };
      e.n++;
      e.len += len;
      seen.set(key, e);
      if (process.env.DUMP) console.log(`  piece ${key} ${at(L.coords[2 * a], L.coords[2 * a + 1])} -> ${at(L.coords[2 * b - 2], L.coords[2 * b - 1])} ${Math.round(len)} m${kind === 'road' && L.a0[k] >= RC.TRACK ? ' sac=' + ch.roads.a2[k] : ''}`);
    }
  }
}
for (const [k, v] of seen) console.log(`${k} pieces=${v.n} ${(v.len / 1000).toFixed(2)} km first@${v.at}`);
