import { test } from 'node:test';
import assert from 'node:assert/strict';
import { deflateSync } from 'fflate';
import { VectorTile } from '@mapbox/vector-tile';
import { PbfReader as Pbf } from 'pbf';
import { PoiThinning, THINNING, THIN_ALL_FROM_Z, World, vectorTile, labelPoint, labelMinZoom, LABEL_MIN_Z, LABEL_MIN_PX2 } from '../../src/worker/tiles';
import { Region } from '../../src/worker/region';
import { EXTENT } from '../../src/shared/mvt';
import { PT, AC, COORD_SCALE, encodeChunk } from '../../src/shared/vectorcodec';
import { encodeDem, DEM_UNIT_M } from '../../src/shared/demcodec';
import { writeRegion } from '../../src/shared/regionfile';

const px = (p: number) => (p / 512) * EXTENT; // pixels of a 512 px tile -> tile coordinates

test('crowded toilets show from later zooms, isolated ones from zoom 14', () => {
  const cells = THINNING[PT.TOILETS]!;
  const th = new PoiThinning(14, cells);
  assert.equal(th.minZoom(px(10), px(10)), 14, 'first in its 128 px cell');
  assert.equal(th.minZoom(px(20), px(10)), 16, 'same zoom-14 and zoom-15 cell');
  assert.equal(th.minZoom(px(70), px(10)), 15, 'same zoom-14 cell, next zoom-15 cell');
  assert.equal(th.minZoom(px(75), px(12)), 16, 'that zoom-15 cell is taken now');
  assert.equal(th.minZoom(px(300), px(300)), 14, 'another zoom-14 cell');
  assert.equal(THIN_ALL_FROM_Z, 16);
  // an isolated toilet shows from zoom 14 wherever it is in the tile, edges included
  for (const [x, y] of [[0, 0], [511.9, 511.9], [256, 3]]) assert.equal(new PoiThinning(14, cells).minZoom(px(x), px(y)), 14);
  // grids of a zoom-14 tile: 4 x 4 cells at zoom 14, 12 x 12 (about 85 px on screen) at zoom 15
  const dense = new PoiThinning(14, cells);
  const count = { 14: 0, 15: 0, 16: 0 } as Record<number, number>;
  for (let y = 2; y < 512; y += 4) for (let x = 2; x < 512; x += 4) count[dense.minZoom(px(x), px(y))]++;
  assert.equal(count[14], 16);
  assert.equal(count[15], 144 - 16);
  assert.equal(count[14] + count[15] + count[16], 128 * 128);
});

test('crowded drinking fountains show from later zooms, isolated ones from zoom 13', () => {
  const cells = THINNING[PT.WATER]!;
  // a zoom-13 tile: one per 128 px cell (about 1.2 km) is drawn at 13; zoom 14 has its own tiles
  const t13 = new PoiThinning(13, cells);
  assert.equal(t13.minZoom(px(10), px(10)), 13);
  assert.ok(t13.minZoom(px(20), px(10)) > 13, 'same zoom-13 cell: not drawn at 13');
  assert.equal(t13.minZoom(px(300), px(10)), 13, 'another zoom-13 cell');
  const grid13 = new PoiThinning(13, cells);
  let shown13 = 0;
  for (let y = 2; y < 512; y += 4) for (let x = 2; x < 512; x += 4) if (grid13.minZoom(px(x), px(y)) === 13) shown13++;
  assert.equal(shown13, 16, '4 x 4 cells at zoom 13');
  // a zoom-14 tile (also enlarged for 15 and up): 14, 15 or 16, as for toilets
  const t14 = new PoiThinning(14, cells);
  assert.equal(t14.minZoom(px(10), px(10)), 14);
  assert.equal(t14.minZoom(px(70), px(10)), 15);
  assert.equal(t14.minZoom(px(20), px(10)), 16);
  // isolated fountains: from 13 in a zoom-13 tile, from 14 in a zoom-14 tile
  assert.equal(new PoiThinning(13, cells).minZoom(px(511.9), px(0)), 13);
  assert.equal(new PoiThinning(14, cells).minZoom(px(0), px(511.9)), 14);
});

test('lake names sit inside the lake, away from its shores', () => {
  // a U: its centroid (15, 13.6) and the middle of its bounding box (15, 15) are both in the gap
  const u = [0, 0, 30, 0, 30, 30, 20, 30, 20, 10, 10, 10, 10, 30, 0, 30];
  const [x, y, d] = labelPoint([u], 0.1);
  assert.ok(!(x > 10 && x < 20 && y > 10), `label at ${x}, ${y} is in the gap`);
  assert.ok(d > 5.7 && d < 5.9, `distance to shore ${d}`); // best: 5.86, in a corner of the bend
  // a square lake with a square island: on the water, in a corner (best distance 17.6)
  const [ix, iy, id] = labelPoint([[0, 0, 100, 0, 100, 100, 0, 100], [30, 30, 70, 30, 70, 70, 30, 70]], 0.5);
  assert.ok(!(ix > 30 && ix < 70 && iy > 30 && iy < 70), `label at ${ix}, ${iy} is on the island`);
  assert.ok(id > 17 && id < 17.6, `distance to shore ${id}`);
  assert.deepEqual(labelPoint([[5, 5, 5, 5, 5, 5]], 1), [5, 5, 0]);
});

test('a lake is named from the zoom at which it covers 3000 square pixels', () => {
  const px2 = (areaM2: number, lat: number, z: number) => areaM2 / ((40075016.686 * Math.cos((lat * Math.PI) / 180)) / (512 * 2 ** z)) ** 2;
  for (const area of [2e4, 3e5, 1e6, 7e6, 2e7]) {
    const z = labelMinZoom(area, -37);
    assert.ok(px2(area, -37, z) >= LABEL_MIN_PX2, `${area} m² at zoom ${z}`);
    assert.ok(z === LABEL_MIN_Z || px2(area, -37, z - 1) < LABEL_MIN_PX2, `${area} m² is big enough at zoom ${z - 1}`);
  }
  assert.equal(labelMinZoom(1e6, -37), 12); // 1 km²: 4300 px² at zoom 12, 1100 at 11
  assert.equal(labelMinZoom(1e9, -37), LABEL_MIN_Z); // the biggest lakes not before the floor
  assert.equal(labelMinZoom(0, -37), Infinity);
});

/** A 0.1° region with a flat DEM and three lakes, the first listed as salt in its header (if `salt`). */
function lakeRegion(key: string, salt: boolean): Region {
  const W = 143.5, N = -35.5, step = 0.1 / 36, n = 37;
  const res = encodeDem(new Float32Array(n * n).fill(70), n, n, { northLat: N, dLat: step, dLon: step, blockSize: 120 });
  const blockOffsets = [0];
  for (const b of res.blocks) blockOffsets.push(blockOffsets[blockOffsets.length - 1] + b.length);
  const dem = new Uint8Array(blockOffsets[blockOffsets.length - 1]);
  res.blocks.forEach((b, i) => dem.set(b, blockOffsets[i]));
  const g = (v: number) => Math.round(v * COORD_SCALE);
  const box = (w: number, s: number, e: number, n: number) => [g(w), g(s), g(e), g(s), g(e), g(n), g(w), g(n)];
  const vec = encodeChunk({ roads: [], water: [], pois: [], areas: [
    { cls: AC.LAKE, name: 0, rings: [box(143.52, -35.58, 143.56, -35.54)] }, // Lake Salty, 3.6 x 4.5 km: named from zoom 10
    { cls: AC.LAKE, name: 1, rings: [box(143.57, -35.58, 143.59, -35.56)] }, // Fresh Lake, 1.8 x 2.2 km: from zoom 11
    { cls: AC.LAKE, name: -1, rings: [box(143.51, -35.52, 143.53, -35.51)] }, // no name
  ] });
  const file = writeRegion({
    format: 1, id: 'S36E143', name: 'Lakes', bounds: [W, N - 0.1, W + 0.1, N], created: '2026-12-02', sources: {}, credits: [],
    dem: { north: N, west: W, dLat: step, dLon: step, unit: DEM_UNIT_M, minElev: 70, maxElev: 70, params: res.params, blockOffsets, maxErrorM: res.maxErrorM },
    vec: { scale: COORD_SCALE, chunksX: 1, chunksY: 1, nameCount: 2, counts: { roads: 0, water: 0, areas: 3, pois: 0, points: 12 },
      chunks: [{ offset: 0, length: vec.length, ext: [g(143.51), g(-35.58), g(143.59), g(-35.51)], roads: 0, water: 0, areas: 3, pois: 0, ...(salt ? { salt: [0] } : {}) }] },
  }, dem, deflateSync(new TextEncoder().encode('Lake Salty\nFresh Lake')), vec);
  return new Region(key, file, true);
}

/** Every feature of one layer in the tiles of zoom z over the 0.1° region, with its tile and properties. */
function layerAt(world: World, z: number, layer: string) {
  const tx = (lon: number) => Math.floor(((lon + 180) / 360) * 2 ** z);
  const ty = (lat: number) => { const r = (lat * Math.PI) / 180; return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * 2 ** z); };
  const out: { x: number; y: number; props: Record<string, unknown>; geom: { x: number; y: number }[][] }[] = [];
  for (let x = tx(143.5); x <= tx(143.6); x++) for (let y = ty(-35.5); y <= ty(-35.6); y++) {
    const bytes = vectorTile(world, z, x, y);
    const l = bytes.length ? new VectorTile(new Pbf(bytes)).layers[layer] : undefined;
    for (let i = 0; l && i < l.length; i++) { const f = l.feature(i); out.push({ x, y, props: f.properties, geom: f.loadGeometry() }); }
  }
  return out;
}

test('salt lakes are marked, and each named lake is labelled once, from the zoom it is big enough', () => {
  const world = new World();
  world.regions = [lakeRegion('lakes-salt', true)];
  for (let z = LABEL_MIN_Z - 1; z <= 14; z++) {
    const labels = layerAt(world, z, 'water_labels');
    const want = [...(z >= 10 ? ['Lake Salty'] : []), ...(z >= 11 ? ['Fresh Lake'] : [])];
    assert.deepEqual(labels.map((l) => l.props.name).sort(), want.sort(), `labels at zoom ${z}`);
    for (const l of labels) {
      assert.equal(l.props.lz, l.props.name === 'Lake Salty' ? 10 : 11);
      assert.equal(l.props.salt, l.props.name === 'Lake Salty' ? true : undefined);
    }
  }
  // at zoom 14 the salt lake's label is near its middle (lon 143.54, lat -35.58 to -35.54)
  const [lab] = layerAt(world, 14, 'water_labels').filter((l) => l.props.name === 'Lake Salty');
  const p = lab.geom[0][0];
  const lon = ((lab.x + p.x / EXTENT) / 2 ** 14) * 360 - 180;
  const lat = (Math.atan(Math.sinh(Math.PI - (2 * Math.PI * (lab.y + p.y / EXTENT)) / 2 ** 14)) * 180) / Math.PI;
  assert.ok(Math.abs(lon - 143.54) < 0.002 && lat > -35.575 && lat < -35.545, `label at ${lon}, ${lat}`);
  // the lakes themselves: the salt one marked in every tile it is drawn in, the others never
  const areas = layerAt(world, 14, 'water_areas');
  assert.ok(areas.length >= 3);
  for (const a of areas) assert.equal(a.props.salt, a.props.name === 'Lake Salty' ? true : undefined, `${a.props.name} in tile ${a.x}/${a.y}`);
});

test('region files without a salt list draw every lake fresh', () => {
  const world = new World();
  world.regions = [lakeRegion('lakes-old', false)];
  const feats = [...layerAt(world, 14, 'water_areas'), ...layerAt(world, 14, 'water_labels')];
  assert.ok(feats.some((f) => f.props.name === 'Lake Salty'));
  assert.ok(feats.every((f) => f.props.salt === undefined));
});
