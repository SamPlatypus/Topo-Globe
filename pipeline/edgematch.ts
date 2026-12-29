/**
 * Edge matching (docs/BUILD_BLUEPRINT.md 11.3): the rules that fit a new cell to a published neighbour.
 *
 * Pure functions on grid coordinates (integers, COORD_SCALE units per degree, as in the vectors JSON and the
 * region files). pipeline/edge_match.ts runs them on a cell's vectors JSON and its neighbours' files. Only the
 * new cell's chains ever move: a published neighbour never changes (rule 2 of 11.2).
 *
 * - Roads: a chain that runs out of the cell into the neighbour joins it when the two share a vertex (the file
 *   keeps a way's first node outside, so both cells hold the two nodes either side of the edge). One that shares
 *   none takes the neighbour's two vertices at the same crossing, within ROAD_TOL_M, so the router joins them.
 *   One with no counterpart stays as it is, and is reported.
 * - Water lines: lines are cut at the cell edge, so their ends lie on it. An end that meets no line of the
 *   neighbour's moves to the neighbour's nearest end on the same edge when it is within the source's tolerance,
 *   and is reported otherwise.
 * - Terrain: both cells read the same Copernicus tiles, so the new cell's edge posts must agree with the
 *   neighbour's (decoded) posts within the neighbour's DEM error (at most 1 m).
 */
import { COORD_SCALE } from '../src/shared/vectorcodec';

export type Pt = [number, number];
export interface Box { w: number; s: number; e: number; n: number }
export type Side = 'east' | 'west' | 'north' | 'south';
export interface Chain { c: number; p: Pt[] }

/** how far apart (along the edge) two crossings of the same way may be and still be matched */
export const ROAD_TOL_M = 25;

/** metres per grid unit along x and y at latitude lat (WGS84; same as pipeline/vecgeom.py m_per_deg) */
export function unitMetres(lat: number): { mx: number; my: number } {
  const a = 6378137.0, f = 1 / 298.257223563, e2 = f * (2 - f);
  const p = (lat * Math.PI) / 180;
  const w = Math.sqrt(1 - e2 * Math.sin(p) ** 2);
  const rad = Math.PI / 180;
  return { mx: (rad * (a / w) * Math.cos(p)) / COORD_SCALE, my: (rad * ((a * (1 - e2)) / w ** 3)) / COORD_SCALE };
}

/** a cell's box in grid units from its bounds in degrees */
export function boxOf([w, s, e, n]: readonly number[]): Box {
  return { w: Math.round(w * COORD_SCALE), s: Math.round(s * COORD_SCALE), e: Math.round(e * COORD_SCALE), n: Math.round(n * COORD_SCALE) };
}

/** which side of the cell the other box lies on, if the two share an edge */
export function sideOf(cell: Box, nb: Box): Side | null {
  if (nb.s === cell.s && nb.n === cell.n && nb.w === cell.e) return 'east';
  if (nb.s === cell.s && nb.n === cell.n && nb.e === cell.w) return 'west';
  if (nb.w === cell.w && nb.e === cell.e && nb.s === cell.n) return 'north';
  if (nb.w === cell.w && nb.e === cell.e && nb.n === cell.s) return 'south';
  return null;
}

const inBox = (b: Box, p: Pt) => p[0] >= b.w && p[0] <= b.e && p[1] >= b.s && p[1] <= b.n;
const key = (p: Pt) => `${p[0]},${p[1]}`;
const vertical = (side: Side) => side === 'east' || side === 'west';
/** the grid line the two cells share */
function edgeLine(cell: Box, side: Side): number {
  return side === 'east' ? cell.e : side === 'west' ? cell.w : side === 'north' ? cell.n : cell.s;
}
/** where segment a-b crosses the shared edge: its coordinate along the edge (y on an east or west edge, else x) */
function crossingAt(cell: Box, side: Side, a: Pt, b: Pt): number {
  const L = edgeLine(cell, side);
  const [i, j] = vertical(side) ? [0, 1] : [1, 0];
  const t = b[i] === a[i] ? 0 : (L - a[i]) / (b[i] - a[i]);
  return a[j] + t * (b[j] - a[j]);
}
/** metres per grid unit along the shared edge */
function alongMetres(side: Side, lat: number): number {
  const { mx, my } = unitMetres(lat);
  return vertical(side) ? my : mx;
}

export type How = 'built' | 'matched' | 'unmatched';
export interface Crossing { at: Pt; cls: number; how: How; movedM?: number }
export interface RoadResult {
  /** this cell's chains that run into the neighbour */
  ours: Crossing[];
  /** the neighbour's chains that run into this cell and share no vertex with it (after matching) */
  theirsUnjoined: Crossing[];
  changed: number;
}

/**
 * Match this cell's road chains (changed in place) to a neighbour's. cell, nbBox: grid boxes; side: where the
 * neighbour lies; lat: for metres.
 */
export function matchRoads(roads: Chain[], cell: Box, nbBox: Box, nbRoads: Chain[], side: Side, lat: number, tolM = ROAD_TOL_M): RoadResult {
  const nbVerts = new Set<string>();
  for (const r of nbRoads) for (const p of r.p) nbVerts.add(key(p));
  // the neighbour's crossings into this cell: its end e (in this cell) and the vertex f next to it (in its cell)
  const theirs: { chain: Chain; e: Pt; f: Pt; at: number }[] = [];
  for (const r of nbRoads) {
    const m = r.p.length - 1;
    if (m < 1) continue;
    for (const end of [0, m]) {
      const e = r.p[end];
      if (!inBox(cell, e) || inBox(nbBox, e)) continue;
      const f = r.p[end === 0 ? 1 : m - 1];
      theirs.push({ chain: r, e, f, at: crossingAt(cell, side, f, e) });
    }
  }
  const along = alongMetres(side, lat);
  const ours: Crossing[] = [];
  let changed = 0;
  for (const r of roads) {
    if (r.p.length < 2) continue;
    const joined = r.p.some((p) => nbVerts.has(key(p)));
    // the last end first, so that a change at the start does not move it
    for (const end of [r.p.length - 1, 0]) {
      const b = r.p[end];
      if (!inBox(nbBox, b) || inBox(cell, b)) continue; // only ends that stick out of this cell into the neighbour
      if (joined) {
        ours.push({ at: [b[0], b[1]], cls: r.c, how: 'built' });
        continue;
      }
      const a = r.p[end === 0 ? 1 : end - 1];
      const at = crossingAt(cell, side, a, b);
      let best: (typeof theirs)[number] | null = null;
      let bestD = Infinity;
      for (const t of theirs) {
        const d = Math.abs(t.at - at) * along;
        if (d < bestD || (d === bestD && best && t.chain.c === r.c && best.chain.c !== r.c)) {
          best = t;
          bestD = d;
        }
      }
      if (!best || bestD > tolM) {
        ours.push({ at: [b[0], b[1]], cls: r.c, how: 'unmatched' });
        continue;
      }
      // take the neighbour's two vertices at the crossing, in place of the end outside the cell
      const e: Pt = [best.e[0], best.e[1]], f: Pt = [best.f[0], best.f[1]];
      if (end === 0) r.p.splice(0, 1, f, e);
      else r.p.splice(end, 1, e, f);
      changed++;
      ours.push({ at: [b[0], b[1]], cls: r.c, how: 'matched', movedM: Math.round(bestD * 10) / 10 });
    }
  }
  const ourVerts = new Set<string>();
  for (const r of roads) for (const p of r.p) ourVerts.add(key(p));
  const theirsUnjoined = theirs
    .filter((t) => !t.chain.p.some((p) => ourVerts.has(key(p))))
    .map((t) => ({ at: [t.e[0], t.e[1]] as Pt, cls: t.chain.c, how: 'unmatched' as How }));
  return { ours, theirsUnjoined, changed };
}

export interface End { at: Pt; how: How; movedM?: number }
export interface WaterResult { ours: End[]; theirsUnmatched: End[]; changed: number }

/**
 * Match this cell's water lines (changed in place) to the neighbour's at the shared edge. A crossing is a line end
 * on the edge whose next vertex is inside the cell. It is joined as built when the neighbour's lines touch the edge
 * at the same point, or at a point that pieces of line lying along the edge (in either cell) connect it to. Such
 * pieces, a metre or two long, are left where a line runs within a grid step of the edge; they are not crossings.
 * An unjoined crossing moves to the nearest crossing of the neighbour's within tolM, and is reported otherwise.
 */
export function matchWater(lines: { p: Pt[] }[], cell: Box, nbLines: { p: Pt[] }[], side: Side, lat: number, tolM: number): WaterResult {
  const L = edgeLine(cell, side);
  const [fixed, free] = vertical(side) ? [0, 1] : [1, 0];
  const onEdge = (p: Pt) => p[fixed] === L;
  // points on the edge (by their coordinate along it), grouped where pieces along the edge connect them
  const parent = new Map<number, number>();
  const find = (v: number): number => {
    let r = v;
    while (parent.get(r)! !== r) r = parent.get(r)!;
    while (parent.get(v)! !== r) { const nx = parent.get(v)!; parent.set(v, r); v = nx; }
    return r;
  };
  const add = (v: number) => { if (!parent.has(v)) parent.set(v, v); };
  const union = (a: number, b: number) => { add(a); add(b); const ra = find(a), rb = find(b); if (ra !== rb) parent.set(ra, rb); };
  const scan = (ls: { p: Pt[] }[]) => {
    const points: number[] = [];
    const crossings: Pt[] = [];
    for (const l of ls) {
      const m = l.p.length - 1;
      if (m < 1) continue;
      for (let k = 0; k <= m; k++) {
        if (!onEdge(l.p[k])) continue;
        add(l.p[k][free]);
        points.push(l.p[k][free]);
        if (k < m && onEdge(l.p[k + 1])) union(l.p[k][free], l.p[k + 1][free]);
      }
      for (const end of [0, m]) if (onEdge(l.p[end]) && !onEdge(l.p[end === 0 ? 1 : m - 1])) crossings.push(l.p[end]);
    }
    return { points, crossings };
  };
  const mine = scan(lines), nb = scan(nbLines);
  const theirGroups = new Set(nb.points.map(find));
  const theirs = nb.crossings.map((p) => p[free]).sort((a, b) => a - b);
  const nearest = (v: number) => {
    let lo = 0, hi = theirs.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (theirs[mid] < v) lo = mid + 1; else hi = mid; }
    let best: number | null = null;
    for (const k of [lo - 1, lo]) if (k >= 0 && k < theirs.length && (best === null || Math.abs(theirs[k] - v) < Math.abs(best - v))) best = theirs[k];
    return best;
  };
  const along = alongMetres(side, lat);
  const ours: End[] = [];
  let changed = 0;
  for (const p of mine.crossings) {
    const at: Pt = [p[0], p[1]];
    if (theirGroups.has(find(p[free]))) { ours.push({ at, how: 'built' }); continue; }
    const t = nearest(p[free]);
    const d = t === null ? Infinity : Math.abs(t - p[free]) * along;
    if (t === null || d > tolM) { ours.push({ at, how: 'unmatched' }); continue; }
    p[free] = t;
    union(at[free], t);
    changed++;
    ours.push({ at, how: 'matched', movedM: Math.round(d * 10) / 10 });
  }
  const myGroups = new Set(mine.points.map(find));
  const theirsUnmatched = nb.crossings
    .filter((p) => !myGroups.has(find(p[free])))
    .map((p) => ({ at: [p[0], p[1]] as Pt, how: 'unmatched' as How }));
  return { ours, theirsUnmatched, changed };
}

/** posts along the cell's edge on the given side, from a row-major grid (north row first) */
export function edgePosts(get: (r: number, c: number) => number, rows: number, cols: number, side: Side): Float64Array {
  const n = vertical(side) ? rows : cols;
  const out = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    out[i] = side === 'east' ? get(i, cols - 1) : side === 'west' ? get(i, 0) : side === 'north' ? get(0, i) : get(rows - 1, i);
  }
  return out;
}

const OPPOSITE: Record<Side, Side> = { east: 'west', west: 'east', north: 'south', south: 'north' };
export const opposite = (s: Side) => OPPOSITE[s];

/** compare the edge posts: how many differ by more than tolM, and the largest difference */
export function compareTerrain(ours: Float64Array, theirs: Float64Array, tolM: number): { posts: number; over: number; maxM: number; firstOver: number } {
  let over = 0, maxM = 0, firstOver = -1;
  const n = Math.min(ours.length, theirs.length);
  for (let i = 0; i < n; i++) {
    const d = Math.abs(ours[i] - theirs[i]);
    if (d > maxM) maxM = d;
    if (d > tolM) { over++; if (firstOver < 0) firstOver = i; }
  }
  return { posts: n, over: over + Math.abs(ours.length - theirs.length), maxM, firstOver };
}
