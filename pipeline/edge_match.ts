/**
 * Fit a new cell to its published neighbours before it is encoded (docs/BUILD_BLUEPRINT.md 11.3).
 *
 *   tsx pipeline/edge_match.ts --vectors work/S36E146/S36E146_vectors.json --dem work/S36E146/S36E146.f32 \
 *       --neighbours work/neighbours --out work/S36E146/S36E146_matched.json --report work/S36E146/S36E146_edges.json \
 *       [--water-tol-m 4] [--road-tol-m 25]
 *
 * --neighbours: a folder of published region files. The ones that share an edge with the cell are used, the rest
 * are ignored. The rules are in pipeline/edgematch.ts. With nothing to change, --out is a copy of --vectors, byte
 * for byte. Exit 2, without writing --out, when the terrain does not agree: the Copernicus tiles have changed, and
 * the build must stop (11.3).
 */
import { readFileSync, readdirSync, writeFileSync, copyFileSync } from 'node:fs';
import { join } from 'node:path';
import { Region } from '../src/worker/region';
import { COORD_SCALE } from '../src/shared/vectorcodec';
import type { LineSet } from '../src/shared/vectorcodec';
import { boxOf, compareTerrain, edgePosts, matchRoads, matchWater, opposite, ROAD_TOL_M, sideOf, type Chain, type Pt } from './edgematch';

function arg(name: string, fallback?: string): string {
  const i = process.argv.indexOf(`--${name}`);
  if (i < 0 || i + 1 >= process.argv.length) {
    if (fallback !== undefined) return fallback;
    throw new Error(`missing --${name}`);
  }
  return process.argv[i + 1];
}

function chains(set: LineSet): Chain[] {
  const out: Chain[] = [];
  for (let k = 0; k < set.n; k++) {
    const p: Pt[] = [];
    for (let q = set.offsets[k]; q < set.offsets[k + 1]; q++) p.push([set.coords[2 * q], set.coords[2 * q + 1]]);
    out.push({ c: set.a0[k], p });
  }
  return out;
}

const vecPath = arg('vectors');
const vecText = readFileSync(vecPath, 'utf8');
const vec = JSON.parse(vecText) as { bbox: number[]; roads: Chain[]; waterLines: Chain[] };
const [W, S, E, N] = vec.bbox;
const cell = boxOf(vec.bbox);
const lat = (S + N) / 2;
const demBuf = readFileSync(arg('dem'));
const dem = new Float32Array(demBuf.buffer, demBuf.byteOffset, demBuf.byteLength / 4);
const side = Math.round(Math.sqrt(dem.length));
if (side * side !== dem.length) throw new Error(`the DEM is not square: ${dem.length} posts`);
const waterTolM = Number(arg('water-tol-m', '4'));
const roadTolM = Number(arg('road-tol-m', String(ROAD_TOL_M)));
const dir = arg('neighbours');
const deg = (p: Pt) => `${(p[0] / COORD_SCALE).toFixed(5)},${(p[1] / COORD_SCALE).toFixed(5)}`;

const report: Record<string, unknown>[] = [];
let changed = 0;
let terrainBad = 0;
const files = readdirSync(dir).filter((f) => f.endsWith('.topo')).sort();
for (const f of files) {
  const reg = new Region(f, new Uint8Array(readFileSync(join(dir, f))), true);
  const nbBox = boxOf(reg.meta.bounds);
  const where = sideOf(cell, nbBox);
  if (!where) continue;
  // terrain: our raw posts against the neighbour's decoded posts, within its DEM error
  const tol = reg.meta.dem.maxErrorM + 1e-3;
  const terrain = compareTerrain(
    edgePosts((r, c) => dem[r * side + c], side, side, where),
    edgePosts((r, c) => reg.sample(r, c), reg.rows, reg.cols, opposite(where)),
    tol,
  );
  if (terrain.over) terrainBad++;
  const nbRoads: Chain[] = [];
  const nbWater: Chain[] = [];
  for (let i = 0; i < reg.meta.vec.chunks.length; i++) {
    const ch = reg.chunk(i);
    nbRoads.push(...chains(ch.roads));
    nbWater.push(...chains(ch.water));
  }
  const roads = matchRoads(vec.roads, cell, nbBox, nbRoads, where, lat, roadTolM);
  const water = matchWater(vec.waterLines, cell, nbWater, where, lat, waterTolM);
  changed += roads.changed + water.changed;
  const count = (xs: { how: string }[], how: string) => xs.filter((x) => x.how === how).length;
  const entry = {
    neighbour: reg.meta.id, file: f, side: where,
    terrain: { posts: terrain.posts, maxDiffM: Math.round(terrain.maxM * 1000) / 1000, toleranceM: Math.round(tol * 1000) / 1000, over: terrain.over },
    roads: {
      crossings: roads.ours.length, joinedAsBuilt: count(roads.ours, 'built'), joinedByMatching: count(roads.ours, 'matched'),
      notMatched: roads.ours.filter((x) => x.how === 'unmatched').map((x) => ({ at: deg(x.at), cls: x.cls })),
      matched: roads.ours.filter((x) => x.how === 'matched').map((x) => ({ at: deg(x.at), cls: x.cls, movedM: x.movedM })),
      neighbourNotJoined: roads.theirsUnjoined.map((x) => ({ at: deg(x.at), cls: x.cls })),
    },
    water: {
      endsOnEdge: water.ours.length, joinedAsBuilt: count(water.ours, 'built'), joinedByMatching: count(water.ours, 'matched'),
      notMatched: water.ours.filter((x) => x.how === 'unmatched').map((x) => deg(x.at)),
      matched: water.ours.filter((x) => x.how === 'matched').map((x) => ({ at: deg(x.at), movedM: x.movedM })),
      neighbourNotMatched: water.theirsUnmatched.map((x) => deg(x.at)),
    },
  };
  report.push(entry);
  const r = entry.roads, w = entry.water;
  console.error(
    `Edge ${where} ${reg.meta.id}: terrain ${terrain.posts} posts, max ${entry.terrain.maxDiffM} m${terrain.over ? `, ${terrain.over} OVER ${entry.terrain.toleranceM} m` : ''}; ` +
    `roads ${r.crossings} crossings: ${r.joinedAsBuilt} joined as built, ${r.joinedByMatching} by matching, ${r.notMatched.length} not matched` +
    `${r.neighbourNotJoined.length ? `, ${r.neighbourNotJoined.length} of the neighbour's not joined` : ''}; ` +
    `water ${w.endsOnEdge} ends: ${w.joinedAsBuilt} as built, ${w.joinedByMatching} by matching, ${w.notMatched.length} not matched` +
    `${w.neighbourNotMatched.length ? `, ${w.neighbourNotMatched.length} of the neighbour's not matched` : ''}`,
  );
  for (const x of r.notMatched.slice(0, 8)) console.error(`  road not matched at ${x.at} (class ${x.cls})`);
  for (const x of r.neighbourNotJoined.slice(0, 8)) console.error(`  neighbour's road not joined at ${x.at} (class ${x.cls})`);
  for (const x of w.notMatched.slice(0, 8)) console.error(`  water end not matched at ${x}`);
}
writeFileSync(arg('report'), JSON.stringify({ cell: vec.bbox, neighbours: report, changed, terrainOver: terrainBad }, null, 1) + '\n');
if (!report.length) console.error('Edge matching: no published neighbour shares an edge with this cell');
if (terrainBad) {
  console.error(`Edge matching: the terrain disagrees with ${terrainBad} neighbour(s): the Copernicus tiles may have changed. Stopped (11.3).`);
  process.exit(2);
}
if (changed) writeFileSync(arg('out'), JSON.stringify(vec));
else copyFileSync(vecPath, arg('out'));
console.error(`Edge matching: ${changed} change(s) against ${report.length} neighbour(s)`);
