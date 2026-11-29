// usage: npx tsx tools/checks/edge-joins.mts <A.topo> <B.topo>
// Do roads, tracks and paths join across the shared edge of two neighbouring region files? Where a way leaves
// a region, the file keeps its first node outside, and the router joins files by exact grid-coordinate
// equality. A crossing joins when the A chain that runs out of A's cell into B's cell shares at least one
// vertex with any B chain: either A's outside end is a vertex in B, or A kept the inside node that B's stub
// ends on. Prints, from each side, the crossings and the ones that share no vertex (the first few by position).
import { readFileSync } from 'node:fs';
import { readRegion } from '../../src/shared/regionfile.ts';
import { decodeChunk } from '../../src/shared/vectorcodec.ts';

type Chain = { xs: number[]; ys: number[]; cls: number };

function load(file: string) {
  const buf = new Uint8Array(readFileSync(file));
  const meta = readRegion(buf, true);
  const sc = meta.vec.scale;
  const [w, s, e, n] = meta.bounds.map((v) => v * sc);
  const chains: Chain[] = [];
  const verts = new Set<string>();
  for (const ref of meta.vec.chunks) {
    const off = meta.sections.vec.offset + ref.offset;
    const L = decodeChunk(buf, off, off + ref.length).roads;
    for (let k = 0; k < L.n; k++) {
      const c: Chain = { xs: [], ys: [], cls: L.a0[k] };
      for (let q = L.offsets[k]; q < L.offsets[k + 1]; q++) {
        c.xs.push(L.coords[2 * q]);
        c.ys.push(L.coords[2 * q + 1]);
        verts.add(`${L.coords[2 * q]},${L.coords[2 * q + 1]}`);
      }
      chains.push(c);
    }
  }
  return { id: meta.id, sc, w, s, e, n, chains, verts };
}

const [fa, fb] = process.argv.slice(2);
if (!fa || !fb) throw new Error('usage: edge-joins.mts <A.topo> <B.topo>');
const A = load(fa), B = load(fb);
for (const [P, Q] of [[A, B], [B, A]] as const) {
  const inQ = (x: number, y: number) => x >= Q.w && x <= Q.e && y >= Q.s && y <= Q.n;
  let total = 0;
  const fails: string[] = [];
  for (const c of P.chains) {
    const m = c.xs.length - 1;
    for (const end of [0, m]) {
      const x = c.xs[end], y = c.ys[end];
      if (!inQ(x, y) || (x >= P.w && x <= P.e && y >= P.s && y <= P.n)) continue; // only ends that stick out of P into Q
      total++;
      let shared = false;
      for (let k = 0; k <= m && !shared; k++) shared = Q.verts.has(`${c.xs[k]},${c.ys[k]}`);
      if (!shared) fails.push(`${(x / P.sc).toFixed(5)},${(y / P.sc).toFixed(5)} cls ${c.cls}`);
    }
  }
  console.log(`${P.id} chains running into ${Q.id}: ${total}, joined ${total - fails.length}, NOT joined ${fails.length}${fails.length ? ' -> ' + fails.slice(0, 6).join(' | ') : ''}`);
}
