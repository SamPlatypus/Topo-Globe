/** Tile generators (run inside the worker). */
import type { Region } from './region';
import { marchingSquares, simplifyLine, contourIntervals } from '../shared/calc/contours';
import { encodeTile, clipLine, clipRing, ringArea, EXTENT, type MvtFeature, type MvtLayer } from '../shared/mvt';
import { RC, WC, PT, AC, type AreaSet } from '../shared/vectorcodec';

export const TILE = 256;
const BUF = 64; // tile buffer in extent units

export function lonOf(x: number, z: number): number {
  return (x / 2 ** z) * 360 - 180;
}
export function latOf(y: number, z: number): number {
  const n = Math.PI - (2 * Math.PI * y) / 2 ** z;
  return (180 / Math.PI) * Math.atan(Math.sinh(n));
}
function mercY(lat: number): number {
  const s = Math.sin((lat * Math.PI) / 180);
  return 0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI);
}

export class World {
  regions: Region[] = [];

  regionAt(lon: number, lat: number): Region | null {
    for (const r of this.regions) if (r.contains(lon, lat)) return r;
    return null;
  }

  elevation(lon: number, lat: number, lod: 1 | 4 | 8 = 1): number {
    const r = this.regionAt(lon, lat);
    if (!r) return NaN;
    return lod === 1 ? r.elevation(lon, lat) : r.elevationLod(lon, lat, lod);
  }

  intersecting(w: number, s: number, e: number, n: number): Region[] {
    return this.regions.filter((r) => !(r.east < w || r.west > e || r.north < s || r.south > n));
  }
}

function tileBounds(z: number, x: number, y: number) {
  return { w: lonOf(x, z), e: lonOf(x + 1, z), n: latOf(y, z), s: latOf(y + 1, z) };
}

function demLod(z: number): 1 | 4 | 8 {
  return z >= 11 ? 1 : z === 10 ? 4 : 8;
}

/** Terrarium-encoded elevation tile (RGBA). Outside loaded regions: 0 m. */
export function demTile(world: World, z: number, x: number, y: number): Uint8ClampedArray {
  const px = new Uint8ClampedArray(TILE * TILE * 4);
  const b = tileBounds(z, x, y);
  const regs = world.intersecting(b.w, b.s, b.e, b.n);
  const lod = demLod(z);
  const lons = new Float64Array(TILE);
  const lats = new Float64Array(TILE);
  for (let i = 0; i < TILE; i++) {
    lons[i] = lonOf(x + (i + 0.5) / TILE, z);
    lats[i] = latOf(y + (i + 0.5) / TILE, z);
  }
  for (let j = 0; j < TILE; j++) {
    const lat = lats[j];
    for (let i = 0; i < TILE; i++) {
      const lon = lons[i];
      let e = 0;
      for (const r of regs) {
        if (r.contains(lon, lat)) {
          const v = lod === 1 ? r.elevation(lon, lat) : r.elevationLod(lon, lat, lod);
          if (v === v) e = v;
          break;
        }
      }
      const v = e + 32768;
      const k = (j * TILE + i) * 4;
      const fl = Math.floor(v);
      px[k] = fl >> 8;
      px[k + 1] = fl & 255;
      px[k + 2] = Math.floor((v - fl) * 256);
      px[k + 3] = 255;
    }
  }
  return px;
}

// slope classes (degrees) and colours: steep-ground shading
export const SLOPE_CLASSES: { min: number; rgba: [number, number, number, number]; label: string }[] = [
  { min: 15, rgba: [255, 240, 120, 70], label: '15–20°' },
  { min: 20, rgba: [250, 214, 0, 110], label: '20–25°' },
  { min: 25, rgba: [255, 140, 0, 130], label: '25–30°' },
  { min: 30, rgba: [244, 67, 0, 150], label: '30–35°' },
  { min: 35, rgba: [205, 0, 30, 165], label: '35–40°' },
  { min: 40, rgba: [120, 0, 150, 175], label: '≥ 40°' },
];

const A_ = 6378137.0, F_ = 1 / 298.257223563, E2_ = F_ * (2 - F_);
export function spacing(lat: number, dLat: number, dLon: number): [number, number] {
  const p = (lat * Math.PI) / 180;
  const s = Math.sin(p);
  const w = Math.sqrt(1 - E2_ * s * s);
  const N = A_ / w;
  const M = (A_ * (1 - E2_)) / (w * w * w);
  return [N * Math.cos(p) * ((dLon * Math.PI) / 180), M * ((dLat * Math.PI) / 180)];
}

/** Slope (degrees) and aspect at a point: central differences one grid cell either side, ellipsoidal spacing. */
export function slopeAt(world: World, lon: number, lat: number): { slope: number; aspect: number } {
  const r = world.regionAt(lon, lat);
  if (!r) return { slope: NaN, aspect: NaN };
  const [dx, dy] = spacing(lat, r.dLat, r.dLon);
  const ew = world.elevation(lon - r.dLon, lat), ee = world.elevation(lon + r.dLon, lat);
  const en = world.elevation(lon, lat + r.dLat), es = world.elevation(lon, lat - r.dLat);
  if (!(ew === ew && ee === ee && en === en && es === es)) return { slope: NaN, aspect: NaN };
  const gx = (ee - ew) / (2 * dx);
  const gy = (en - es) / (2 * dy);
  const slope = (Math.atan(Math.hypot(gx, gy)) * 180) / Math.PI;
  // aspect: direction the slope faces (downhill), degrees clockwise from north
  let aspect = (Math.atan2(-gx, -gy) * 180) / Math.PI;
  if (aspect < 0) aspect += 360;
  return { slope, aspect };
}

export function slopeTile(world: World, z: number, x: number, y: number): Uint8ClampedArray {
  const px = new Uint8ClampedArray(TILE * TILE * 4);
  const b = tileBounds(z, x, y);
  const regs = world.intersecting(b.w, b.s, b.e, b.n);
  if (!regs.length) return px;
  const lod = z >= 12 ? 1 : 4;
  for (let j = 0; j < TILE; j++) {
    const lat = latOf(y + (j + 0.5) / TILE, z);
    const reg0 = regs[0];
    const [dx, dy] = spacing(lat, reg0.dLat * lod, reg0.dLon * lod);
    const dLon = reg0.dLon * lod, dLat = reg0.dLat * lod;
    for (let i = 0; i < TILE; i++) {
      const lon = lonOf(x + (i + 0.5) / TILE, z);
      const ew = world.elevation(lon - dLon, lat, lod), ee = world.elevation(lon + dLon, lat, lod);
      const en = world.elevation(lon, lat + dLat, lod), es = world.elevation(lon, lat - dLat, lod);
      if (!(ew === ew && ee === ee && en === en && es === es)) continue;
      const g = Math.hypot((ee - ew) / (2 * dx), (en - es) / (2 * dy));
      const deg = (Math.atan(g) * 180) / Math.PI;
      let cls = -1;
      for (let k = SLOPE_CLASSES.length - 1; k >= 0; k--) if (deg >= SLOPE_CLASSES[k].min) { cls = k; break; }
      if (cls < 0) continue;
      const c = SLOPE_CLASSES[cls].rgba;
      const o = (j * TILE + i) * 4;
      px[o] = c[0]; px[o + 1] = c[1]; px[o + 2] = c[2]; px[o + 3] = c[3];
    }
  }
  return px;
}

/** Contour MVT tile: marching squares on the native 1" lattice (or a stride lattice at low zoom). */
export function contourTile(world: World, z: number, x: number, y: number): Uint8Array {
  const iv = contourIntervals(z);
  if (!iv) return new Uint8Array(0);
  const b = tileBounds(z, x, y);
  const regs = world.intersecting(b.w, b.s, b.e, b.n);
  if (!regs.length) return new Uint8Array(0);
  const stride: 1 | 2 | 4 = z >= 12 ? 1 : z === 11 ? 2 : 4;
  const P = 3600 / stride; // lattice points per degree
  // global lattice indices (row increases southward)
  const pad = (BUF / EXTENT) * (b.e - b.w);
  const R0 = Math.floor((90 - (b.n + pad)) * P) - 1;
  const R1 = Math.ceil((90 - (b.s - pad)) * P) + 1;
  const C0 = Math.floor((b.w - pad + 180) * P) - 1;
  const C1 = Math.ceil((b.e + pad + 180) * P) + 1;
  const w = C1 - C0 + 1, h = R1 - R0 + 1;
  const grid = new Float32Array(w * h).fill(NaN);
  let mn = Infinity, mx = -Infinity;
  for (const r of regs) {
    // region lattice offsets
    const rr0 = Math.round((90 - r.north) * P);
    const cc0 = Math.round((r.west + 180) * P);
    const rmax = (r.rows - 1) / stride, cmax = (r.cols - 1) / stride;
    for (let R = Math.max(R0, rr0); R <= Math.min(R1, rr0 + rmax); R++) {
      for (let C = Math.max(C0, cc0); C <= Math.min(C1, cc0 + cmax); C++) {
        const k = (R - R0) * w + (C - C0);
        if (grid[k] === grid[k]) continue;
        const v = r.latticeValue((R - rr0) * stride, (C - cc0) * stride, stride);
        grid[k] = v;
        if (v < mn) mn = v;
        if (v > mx) mx = v;
      }
    }
  }
  if (!Number.isFinite(mn)) return new Uint8Array(0);
  const levels: number[] = [];
  for (let l = Math.ceil(mn / iv.minor) * iv.minor; l <= mx; l += iv.minor) levels.push(l);
  const lines = marchingSquares(grid, w, h, levels);
  const n2 = 2 ** z;
  const ty0 = mercY(b.n), ty1 = mercY(b.s);
  const feats: MvtFeature[] = [];
  for (const line of lines) {
    const pts: number[] = [];
    for (let i = 0; i < line.pts.length; i += 2) {
      const lon = (C0 + line.pts[i]) / P - 180;
      const lat = 90 - (R0 + line.pts[i + 1]) / P;
      pts.push(((lon - b.w) / (b.e - b.w)) * EXTENT, ((mercY(lat) - ty0) / (ty1 - ty0)) * EXTENT);
    }
    const simp = simplifyLine(pts, 3);
    const parts = clipLine(simp, -BUF, -BUF, EXTENT + BUF, EXTENT + BUF);
    if (!parts.length) continue;
    const idx = Math.round(line.level) % iv.major === 0 ? 1 : 0;
    feats.push({ type: 2, geom: parts, props: { ele: Math.round(line.level), idx } });
  }
  void n2;
  return encodeTile([{ name: 'contours', features: feats }]);
}

// ---------------------------------------------------------------- vector features
// minimum zooms per road class
const ROAD_MINZ = [6, 6, 7, 8, 9, 11, 13, 10, 12, 12, 12, 12, 13];
const POI_MINZ: Record<number, number> = { [PT.PEAK]: 11, [PT.SADDLE]: 13, [PT.CAVE]: 13, [PT.HUT]: 11, [PT.SHELTER]: 13, [PT.CAMP]: 12, [PT.WATER]: 13, [PT.VIEWPOINT]: 13, [PT.TOILETS]: 13, [PT.WATERFALL]: 12, [PT.RAPID]: 14, [PT.SPRING]: 13 };

/** From this zoom every thinned point (toilets, drinking fountains) is shown. */
export const THIN_ALL_FROM_Z = 16;
/**
 * Point types thinned where they crowd, with the screen size of a thinning cell at each display
 * zoom below THIN_ALL_FROM_Z.  At Victoria's latitudes (34-39° S) 256 px is about 2 km at zoom 13,
 * 128 px about 1 km at 13 and 500 m at 14, and 85 px about 160 m at 15 (a pixel is 40075 km x
 * cos(latitude) / (512 x 2^zoom): 1.2 km, 600 m and 200 m would be the sizes at the equator).
 * Within 1 km of Melbourne's CBD there are 51 mapped toilets, and a zoom-13 view of it holds 217
 * drinking fountains.  Toilets get the coarser cell at zoom 13, the overview a day walk is planned
 * at: the ones at trailheads, campgrounds and lookouts are mostly far apart and show, while towns
 * stay quiet.
 */
export const THINNING: Partial<Record<number, Record<number, number>>> = {
  [PT.TOILETS]: { 13: 256, 14: 128, 15: 85 }, // shown from zoom 13
  [PT.WATER]: { 13: 128, 14: 128, 15: 85 }, // drinking fountains, shown from zoom 13
};

/**
 * Thinning of one point type in one tile.  Vector tiles are made up to zoom 14 and enlarged
 * beyond it, so every point stays in its tile and gets the display zoom from which it shows ("tz",
 * filtered on in the style): the first point in each cell of the first zoom's grid shows from that
 * zoom, the first of the rest in each cell of the next zoom's grid from the next, and so on; every
 * other point from THIN_ALL_FROM_Z.  The grids follow the tile edges (no cell is split between
 * tiles), and an isolated point always shows from the type's first zoom.
 */
export class PoiThinning {
  private readonly used = new Set<number>();
  private readonly firstZ: number;
  /** z: the zoom the tile is made at; cellPx: THINNING[type] */
  constructor(private readonly z: number, private readonly cellPx: Record<number, number>) {
    this.firstZ = Math.min(...Object.keys(cellPx).map(Number));
  }

  private cell(Z: number, ex: number, ey: number): number {
    const k = Math.max(1, Math.round((512 * 2 ** (Z - this.z)) / this.cellPx[Z]));
    const cx = Math.min(k - 1, Math.max(0, Math.floor((ex * k) / EXTENT)));
    const cy = Math.min(k - 1, Math.max(0, Math.floor((ey * k) / EXTENT)));
    return (Z * 4096 + cy) * 4096 + cx;
  }

  /** Display zoom from which the point at tile coordinates ex, ey (0..EXTENT) is shown. */
  minZoom(ex: number, ey: number): number {
    for (let Z = Math.max(this.z, this.firstZ); Z < THIN_ALL_FROM_Z; Z++) {
      if (this.used.has(this.cell(Z, ex, ey))) continue;
      // shown from Z, so it also takes its cell at every higher thinned zoom
      for (let Z2 = Z; Z2 < THIN_ALL_FROM_Z; Z2++) this.used.add(this.cell(Z2, ex, ey));
      return Z;
    }
    return THIN_ALL_FROM_Z;
  }
}

function waterMinZ(cls: number, hier: number): number {
  if (cls === WC.RIVER) return hier >= 1 ? 7 : 9;
  if (cls === WC.CONNECTOR) return hier >= 2 ? 7 : 9;
  if (cls === WC.CHANNEL) return 12;
  return hier >= 2 ? 9 : hier === 1 ? 10 : 12; // streams
}

// ---------------------------------------------------------------- lake labels
/** Lakes and wetlands are named from this display zoom at the earliest... */
export const LABEL_MIN_Z = 8;
/** ...and only up to this one: anything smaller is a pond too small to name. */
export const LABEL_MAX_Z = 18;
/** A lake is named from the zoom at which it covers this many square pixels (about 55 x 55). */
export const LABEL_MIN_PX2 = 3000;
const EARTH_CIRCUMFERENCE_M = 40075016.686;

/** Display zoom (512 px tiles) from which a water body of this area (m²) at this latitude is named. */
export function labelMinZoom(areaM2: number, lat: number): number {
  if (!(areaM2 > 0)) return Infinity;
  const metresPerPxAtZ0 = (EARTH_CIRCUMFERENCE_M * Math.cos((lat * Math.PI) / 180)) / 512;
  const z = Math.log2(metresPerPxAtZ0 * Math.sqrt(LABEL_MIN_PX2 / areaM2));
  return Math.max(LABEL_MIN_Z, Math.ceil(z - 1e-9));
}

/** Signed distance from a point to a polygon's edges: positive inside, negative outside (even-odd rule). */
function edgeDistance(x: number, y: number, rings: ArrayLike<number>[]): number {
  let inside = false;
  let min = Infinity;
  for (const r of rings) {
    for (let i = 0, j = r.length - 2; i < r.length; j = i, i += 2) {
      const ax = r[i], ay = r[i + 1], bx = r[j], by = r[j + 1];
      if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) inside = !inside;
      let dx = bx - ax, dy = by - ay, px = ax, py = ay;
      const len2 = dx * dx + dy * dy;
      if (len2 > 0) {
        const t = ((x - ax) * dx + (y - ay) * dy) / len2;
        if (t >= 1) { px = bx; py = by; } else if (t > 0) { px += dx * t; py += dy * t; }
      }
      dx = x - px; dy = y - py;
      const d = dx * dx + dy * dy;
      if (d < min) min = d;
    }
  }
  return (inside ? 1 : -1) * Math.sqrt(min);
}

interface LabelCell { x: number; y: number; h: number; d: number; max: number }

/**
 * Where to put a water body's name: the point inside it farthest from its shores (the pole of
 * inaccessibility, found to within `precision` by repeatedly splitting the most promising square),
 * so a U-shaped or ring-shaped lake is not named over dry land.  Rings are flat x,y arrays in
 * planar coordinates, the outline first and then its islands.  Returns [x, y, distance to shore].
 */
export function labelPoint(rings: ArrayLike<number>[], precision: number): [number, number, number] {
  const outer = rings[0];
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (let k = 0; k < outer.length; k += 2) {
    const x = outer[k], y = outer[k + 1];
    if (x < x0) x0 = x;
    if (x > x1) x1 = x;
    if (y < y0) y0 = y;
    if (y > y1) y1 = y;
  }
  const size = Math.min(x1 - x0, y1 - y0);
  if (!(size > 0)) return [x0, y0, 0];
  const cell = (x: number, y: number, h: number): LabelCell => {
    const d = edgeDistance(x, y, rings);
    return { x, y, h, d, max: d + h * Math.SQRT2 };
  };
  // max-heap on the best distance a cell could still hold
  const heap: LabelCell[] = [];
  const push = (c: LabelCell) => {
    let i = heap.push(c) - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (heap[p].max >= c.max) break;
      heap[i] = heap[p];
      i = p;
    }
    heap[i] = c;
  };
  const pop = (): LabelCell => {
    const top = heap[0], last = heap.pop()!;
    if (heap.length) {
      let i = 0;
      for (;;) {
        const l = 2 * i + 1;
        if (l >= heap.length) break;
        const c = l + 1 < heap.length && heap[l + 1].max > heap[l].max ? l + 1 : l;
        if (heap[c].max <= last.max) break;
        heap[i] = heap[c];
        i = c;
      }
      heap[i] = last;
    }
    return top;
  };
  // first guesses: the outline's centroid and the middle of its bounding box
  let a = 0, cx = 0, cy = 0;
  for (let i = 0, j = outer.length - 2; i < outer.length; j = i, i += 2) {
    const f = outer[i] * outer[j + 1] - outer[j] * outer[i + 1];
    cx += (outer[i] + outer[j]) * f;
    cy += (outer[i + 1] + outer[j + 1]) * f;
    a += 3 * f;
  }
  let best = a ? cell(cx / a, cy / a, 0) : cell(outer[0], outer[1], 0);
  const mid = cell((x0 + x1) / 2, (y0 + y1) / 2, 0);
  if (mid.d > best.d) best = mid;
  for (let x = x0; x < x1; x += size) for (let y = y0; y < y1; y += size) push(cell(x + size / 2, y + size / 2, size / 2));
  while (heap.length) {
    const c = pop();
    if (c.d > best.d) best = c;
    if (c.max - best.d <= precision) break; // no cell left can beat the best by more than the precision
    const h = c.h / 2;
    push(cell(c.x - h, c.y - h, h));
    push(cell(c.x + h, c.y - h, h));
    push(cell(c.x - h, c.y + h, h));
    push(cell(c.x + h, c.y + h, h));
  }
  return [best.x, best.y, best.d];
}

/** Pieces of one water body (the same name, within this distance of each other) share one label. */
export const LABEL_GROUP_M = 2000;

/** A label: the display zoom it shows from, and where (worked out when first needed). */
export interface LakeLabel { lz: number; lon?: number; lat?: number }

/** Label bookkeeping for one region's named lakes and wetlands; pieces keyed chunk * 2^20 + area index. */
interface RegionLabels {
  /** the regions loaded when the labels were worked out: a label can go to a piece in a neighbouring region */
  loaded: string;
  /** null: no label (too small, or a bigger piece nearby carries it) */
  labels: Map<number, LakeLabel | null>;
  /** water area in m² */
  areas: Map<number, number>;
  /** name -> index in the region's name table, when another region asks */
  nameIndex: Map<string, number> | null;
}
const regionLabels = new WeakMap<Region, RegionLabels>();

function labelsOf(world: World, reg: Region): RegionLabels {
  const loaded = world.regions.map((r) => r.meta.id).join(' ');
  let st = regionLabels.get(reg);
  if (!st) regionLabels.set(reg, (st = { loaded, labels: new Map(), areas: new Map(), nameIndex: null }));
  else if (st.loaded !== loaded) {
    st.loaded = loaded;
    st.labels.clear();
  }
  return st;
}

/** Area i's outline in planar coordinates: grid units from its bounding box's corner, east-west shrunk by cos(latitude). */
function planarRings(reg: Region, A: AreaSet, i: number): { rings: number[][]; x0: number; y0: number; kx: number } {
  const x0 = A.bbox[4 * i], y0 = A.bbox[4 * i + 1];
  const kx = Math.cos((((y0 + A.bbox[4 * i + 3]) / 2 / reg.meta.vec.scale) * Math.PI) / 180);
  const rings: number[][] = [];
  for (let rr = A.featRings[i]; rr < A.featRings[i + 1]; rr++) {
    const from = A.ringOffsets[rr], to = A.ringOffsets[rr + 1];
    const ring = new Array<number>((to - from) * 2);
    for (let k = from, o = 0; k < to; k++) {
      ring[o++] = (A.coords[2 * k] - x0) * kx;
      ring[o++] = A.coords[2 * k + 1] - y0;
    }
    rings.push(ring);
  }
  return { rings, x0, y0, kx };
}

/** Water area of piece i of chunk ci in m² (islands taken off). */
function pieceArea(st: RegionLabels, reg: Region, ci: number, A: AreaSet, i: number): number {
  const key = ci * 1048576 + i;
  let a = st.areas.get(key);
  if (a === undefined) {
    const unitM = EARTH_CIRCUMFERENCE_M / 360 / reg.meta.vec.scale; // metres per grid unit (north-south)
    let sum = 0;
    planarRings(reg, A, i).rings.forEach((r, k) => { sum += (k ? -1 : 1) * Math.abs(ringArea(r)); });
    a = Math.max(0, sum) * unitM * unitM;
    st.areas.set(key, a);
  }
  return a;
}

/**
 * The label of piece i of chunk ci, a named lake or wetland, if it shows at or below display zoom maxZ.
 * The pieces of one water body - the same name, within LABEL_GROUP_M of each other, in this region or a
 * neighbouring one - share one label, on the biggest piece, from the zoom at which they are big enough
 * together; the other pieces get none.  Worked out once (again if the loaded regions change); also used
 * by tools/checks.
 */
export function lakeLabel(world: World, reg: Region, ci: number, A: AreaSet, i: number, maxZ: number): LakeLabel | null {
  const st = labelsOf(world, reg);
  const key = ci * 1048576 + i;
  let lab = st.labels.get(key);
  if (lab === undefined) {
    const sc = reg.meta.vec.scale;
    const name = reg.nameTable()[A.name[i]];
    const own = pieceArea(st, reg, ci, A, i);
    const lat = (A.bbox[4 * i + 1] + A.bbox[4 * i + 3]) / 2 / sc;
    const dLat = LABEL_GROUP_M / (EARTH_CIRCUMFERENCE_M / 360), dLon = dLat / Math.cos((lat * Math.PI) / 180);
    const w = A.bbox[4 * i] / sc - dLon, s = A.bbox[4 * i + 1] / sc - dLat, e = A.bbox[4 * i + 2] / sc + dLon, n = A.bbox[4 * i + 3] / sc + dLat;
    let total = own, biggest = true;
    for (const r of world.intersecting(w, s, e, n)) {
      const rst = r === reg ? st : labelsOf(world, r);
      let nameIdx: number | undefined = A.name[i];
      if (r !== reg) {
        if (!rst.nameIndex) rst.nameIndex = new Map(r.nameTable().map((nm, k) => [nm, k]));
        nameIdx = rst.nameIndex.get(name);
        if (nameIdx === undefined) continue;
      }
      const rsc = r.meta.vec.scale;
      const bx0 = w * rsc, bx1 = e * rsc, by0 = s * rsc, by1 = n * rsc;
      for (const cj of r.chunksIn(w, s, e, n)) {
        const B = r.chunk(cj).areas;
        for (let k = 0; k < B.n; k++) {
          if (B.name[k] !== nameIdx || (B.cls[k] !== AC.LAKE && B.cls[k] !== AC.WETLAND) || (r === reg && cj === ci && k === i)) continue;
          if (B.bbox[4 * k + 2] < bx0 || B.bbox[4 * k] > bx1 || B.bbox[4 * k + 3] < by0 || B.bbox[4 * k + 1] > by1) continue;
          const a = pieceArea(rst, r, cj, B, k);
          total += a;
          // the biggest piece carries the label; equal ones go by region, chunk and index
          if (a > own || (a === own && (r.meta.id < reg.meta.id || (r === reg && (cj < ci || (cj === ci && k < i)))))) biggest = false;
        }
      }
    }
    const lz = labelMinZoom(total, lat);
    lab = biggest && lz <= LABEL_MAX_Z ? { lz } : null;
    st.labels.set(key, lab);
  }
  if (!lab || lab.lz > maxZ) return null;
  if (lab.lon === undefined) {
    const { rings, x0, y0, kx } = planarRings(reg, A, i);
    const sc = reg.meta.vec.scale;
    const size = Math.max((A.bbox[4 * i + 2] - x0) * kx, A.bbox[4 * i + 3] - y0);
    const [x, y] = labelPoint(rings, Math.max(1, size / 100));
    lab.lon = (x / kx + x0) / sc;
    lab.lat = (y + y0) / sc;
  }
  return lab;
}

export function vectorTile(world: World, z: number, x: number, y: number): Uint8Array {
  if (z < 6) return new Uint8Array(0);
  const b = tileBounds(z, x, y);
  const pad = ((BUF / EXTENT) * (b.e - b.w));
  const regs = world.intersecting(b.w - pad, b.s - pad, b.e + pad, b.n + pad);
  if (!regs.length) return new Uint8Array(0);
  const ty0 = mercY(b.n), ty1 = mercY(b.s);
  const kx = EXTENT / (b.e - b.w), ky = EXTENT / (ty1 - ty0);
  const tol = z >= 15 ? 1 : z >= 13 ? 3 : 6;
  const roads: MvtFeature[] = [], water: MvtFeature[] = [], areas: MvtFeature[] = [], pois: MvtFeature[] = [], labels: MvtFeature[] = [];
  // a tile is shown from its own zoom up to the next, except the last (14), enlarged up to the map's
  // highest zoom; so it carries the names that show from its zoom ("lz"), the last one every name
  const labelMaxZ = z >= 14 ? LABEL_MAX_Z : z;
  const thinning = new Map<number, PoiThinning>(); // per point type, see PoiThinning
  const minArea = z >= 13 ? 0 : (EXTENT / 256) ** 2 * (z >= 11 ? 4 : 16); // in extent units^2
  for (const reg of regs) {
    const sc = reg.meta.vec.scale;
    const names = reg.nameTable();
    const bx0 = (b.w - pad) * sc, bx1 = (b.e + pad) * sc, by0 = (b.s - pad) * sc, by1 = (b.n + pad) * sc;
    const project = (coords: Int32Array, from: number, to: number): number[] => {
      const out: number[] = new Array((to - from) * 2);
      let o = 0;
      for (let k = from; k < to; k++) {
        out[o++] = (coords[2 * k] / sc - b.w) * kx;
        out[o++] = (mercY(coords[2 * k + 1] / sc) - ty0) * ky;
      }
      return out;
    };
    for (const ci of reg.chunksIn(b.w - pad, b.s - pad, b.e + pad, b.n + pad)) {
      const ch = reg.chunk(ci);
      const R = ch.roads;
      for (let i = 0; i < R.n; i++) {
        if (z < ROAD_MINZ[R.a0[i]]) continue;
        const bb = i * 4;
        if (R.bbox[bb + 2] < bx0 || R.bbox[bb] > bx1 || R.bbox[bb + 3] < by0 || R.bbox[bb + 1] > by1) continue;
        const pts = simplifyLine(project(R.coords, R.offsets[i], R.offsets[i + 1]), tol);
        const parts = clipLine(pts, -BUF, -BUF, EXTENT + BUF, EXTENT + BUF);
        if (!parts.length) continue;
        const props: Record<string, string | number | boolean> = { cls: R.a0[i], f: R.a1[i] };
        if (R.a2[i]) props.sac = R.a2[i];
        if (R.name[i] >= 0 && z >= 13) props.name = names[R.name[i]];
        roads.push({ type: 2, geom: parts, props });
      }
      const Wt = ch.water;
      for (let i = 0; i < Wt.n; i++) {
        const cls = Wt.a0[i], hier = Wt.a1[i];
        if (z < waterMinZ(cls, hier) || (cls === WC.CONNECTOR && z >= 13)) continue;
        const bb = i * 4;
        if (Wt.bbox[bb + 2] < bx0 || Wt.bbox[bb] > bx1 || Wt.bbox[bb + 3] < by0 || Wt.bbox[bb + 1] > by1) continue;
        const pts = simplifyLine(project(Wt.coords, Wt.offsets[i], Wt.offsets[i + 1]), tol);
        const parts = clipLine(pts, -BUF, -BUF, EXTENT + BUF, EXTENT + BUF);
        if (!parts.length) continue;
        const props: Record<string, string | number | boolean> = { cls, h: hier };
        if (Wt.name[i] >= 0 && z >= 12) props.name = names[Wt.name[i]];
        water.push({ type: 2, geom: parts, props });
      }
      const A = ch.areas;
      // salt lakes and pans, and mainly dry lakes and river areas (not listed in older files)
      const { salt: saltList, dry: dryList } = reg.meta.vec.chunks[ci];
      const salt = saltList ? new Set(saltList) : null, dry = dryList ? new Set(dryList) : null;
      for (let i = 0; i < A.n; i++) {
        const bb = i * 4;
        if (A.bbox[bb + 2] < bx0 || A.bbox[bb] > bx1 || A.bbox[bb + 3] < by0 || A.bbox[bb + 1] > by1) continue;
        // class 1 is the sea only in files that carry their own coastline; earlier it was a pondage
        const cls = A.cls[i] === AC.SEA && !reg.meta.vec.sea ? AC.LAKE : A.cls[i];
        const isSalt = !!salt?.has(i), isDry = !!dry?.has(i);
        // the name of a lake or wetland: once, in the tile that holds its label point (lakeLabel)
        if (A.name[i] >= 0 && (cls === AC.LAKE || cls === AC.WETLAND) && z >= LABEL_MIN_Z) {
          const lab = lakeLabel(world, reg, ci, A, i, labelMaxZ);
          if (lab && lab.lon! >= b.w && lab.lon! < b.e && lab.lat! > b.s && lab.lat! <= b.n) {
            const props: Record<string, string | number | boolean> = { name: names[A.name[i]], lz: lab.lz, cls };
            if (isSalt) props.salt = true;
            if (isDry) props.dry = true;
            labels.push({ type: 1, geom: [[(lab.lon! - b.w) * kx, (mercY(lab.lat!) - ty0) * ky]], props });
          }
        }
        const rings: number[][] = [];
        for (let rr = A.featRings[i]; rr < A.featRings[i + 1]; rr++) {
          let ring = project(A.coords, A.ringOffsets[rr], A.ringOffsets[rr + 1]);
          ring = clipRing(ring, -BUF, -BUF, EXTENT + BUF, EXTENT + BUF);
          if (ring.length < 6) { if (rr === A.featRings[i]) break; continue; }
          const ar = ringArea(ring);
          const outer = rr === A.featRings[i];
          // small water bodies drop out at low zoom; sea pieces never do (they tile the sea)
          if (outer && cls !== AC.SEA && Math.abs(ar) < minArea) break;
          // MVT: exterior rings clockwise in screen space (positive area), holes negative
          if ((outer && ar < 0) || (!outer && ar > 0)) {
            const rev: number[] = [];
            for (let k = ring.length - 2; k >= 0; k -= 2) rev.push(ring[k], ring[k + 1]);
            ring = rev;
          }
          rings.push(ring);
        }
        if (!rings.length) continue;
        const props: Record<string, string | number | boolean> = { cls };
        if (A.name[i] >= 0) props.name = names[A.name[i]];
        if (isSalt) props.salt = true;
        if (isDry) props.dry = true;
        areas.push({ type: 3, geom: rings, props });
      }
      const P = ch.pois;
      for (let i = 0; i < P.n; i++) {
        const t = P.type[i];
        if (z < (POI_MINZ[t] ?? 14)) continue;
        if (t === PT.PEAK && z < 13 && P.name[i] < 0) continue;
        const lon = P.x[i] / sc, lat = P.y[i] / sc;
        if (lon < b.w || lon > b.e || lat < b.s || lat > b.n) continue;
        const ex = (lon - b.w) * kx, ey = (mercY(lat) - ty0) * ky;
        const props: Record<string, string | number | boolean> = { t };
        const cells = THINNING[t];
        if (cells) {
          let th = thinning.get(t);
          if (!th) thinning.set(t, (th = new PoiThinning(z, cells)));
          props.tz = th.minZoom(ex, ey);
        }
        // toilet names ("Toilet 146", "Public Toilets") add clutter, not information: the symbol only
        if (P.name[i] >= 0 && t !== PT.TOILETS) props.name = names[P.name[i]];
        if (P.ele[i] === P.ele[i]) props.ele = P.ele[i];
        pois.push({ type: 1, geom: [[ex, ey]], props });
      }
    }
  }
  const layers: MvtLayer[] = [
    { name: 'water_areas', features: areas },
    { name: 'water_lines', features: water },
    { name: 'roads', features: roads },
    { name: 'pois', features: pois },
    { name: 'water_labels', features: labels },
  ];
  void RC;
  return encodeTile(layers);
}
