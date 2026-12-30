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

test('crowded toilets show from later zooms, isolated ones from zoom 13', () => {
  const cells = THINNING[PT.TOILETS]!;
  // a zoom-13 tile: one per 256 px cell (about 2 km) is drawn at 13, a coarser grid than the fountains' 128 px
  const t13 = new PoiThinning(13, cells);
  assert.equal(t13.minZoom(px(10), px(10)), 13, 'first in its 256 px cell');
  assert.ok(t13.minZoom(px(200), px(10)) > 13, 'same 256 px cell, though another 128 px one: not drawn at 13');
  assert.equal(t13.minZoom(px(300), px(10)), 13, 'another 256 px cell');
  const grid13 = new PoiThinning(13, cells);
  let shown13 = 0;
  for (let y = 2; y < 512; y += 4) for (let x = 2; x < 512; x += 4) if (grid13.minZoom(px(x), px(y)) === 13) shown13++;
  assert.equal(shown13, 4, '2 x 2 cells at zoom 13');
  for (const [x, y] of [[0, 0], [511.9, 511.9], [256, 3]]) assert.equal(new PoiThinning(13, cells).minZoom(px(x), px(y)), 13, `isolated at ${x}, ${y}`);
  // a zoom-14 tile (also enlarged for 15 and up): its own grids, as before toilets started at 13
  const th = new PoiThinning(14, cells);
  assert.equal(th.minZoom(px(10), px(10)), 14, 'first in its 128 px cell');
  assert.equal(th.minZoom(px(20), px(10)), 16, 'same zoom-14 and zoom-15 cell');
  assert.equal(th.minZoom(px(70), px(10)), 15, 'same zoom-14 cell, next zoom-15 cell');
  assert.equal(th.minZoom(px(75), px(12)), 16, 'that zoom-15 cell is taken now');
  assert.equal(th.minZoom(px(300), px(300)), 14, 'another zoom-14 cell');
  assert.equal(THIN_ALL_FROM_Z, 16);
  // an isolated toilet is drawn at 14 wherever it is in a zoom-14 tile, edges included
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
  // a zoom-13 tile: one per 128 px cell (about 1 km) is drawn at 13; zoom 14 has its own tiles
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

interface TestArea { cls: number; name: string; box: [number, number, number, number]; salt?: boolean; dry?: boolean }
interface TestPoi { type: number; lon: number; lat: number }

/** A 0.1° region (west edge W, north edge N) with a flat DEM and the given water areas and points, in one chunk. */
function testRegion(key: string, id: string, W: number, N: number, areas: TestArea[], pois: TestPoi[] = []): Region {
  const step = 0.1 / 36, n = 37;
  const res = encodeDem(new Float32Array(n * n).fill(70), n, n, { northLat: N, dLat: step, dLon: step, blockSize: 120 });
  const blockOffsets = [0];
  for (const b of res.blocks) blockOffsets.push(blockOffsets[blockOffsets.length - 1] + b.length);
  const dem = new Uint8Array(blockOffsets[blockOffsets.length - 1]);
  res.blocks.forEach((b, i) => dem.set(b, blockOffsets[i]));
  const g = (v: number) => Math.round(v * COORD_SCALE);
  const names = [...new Set(areas.map((a) => a.name).filter(Boolean))];
  const vec = encodeChunk({ roads: [], water: [], pois: pois.map((p) => ({ type: p.type, name: -1, ele: null, x: g(p.lon), y: g(p.lat) })), areas: areas.map((a) => {
    const [w, s, e, nn] = a.box;
    return { cls: a.cls, name: a.name ? names.indexOf(a.name) : -1, rings: [[g(w), g(s), g(e), g(s), g(e), g(nn), g(w), g(nn)]] };
  }) });
  const salt = areas.flatMap((a, i) => (a.salt ? [i] : [])), dry = areas.flatMap((a, i) => (a.dry ? [i] : []));
  const xs = [...areas.flatMap((a) => [a.box[0], a.box[2]]), ...pois.map((p) => p.lon)];
  const ys = [...areas.flatMap((a) => [a.box[1], a.box[3]]), ...pois.map((p) => p.lat)];
  const ext: [number, number, number, number] = [g(Math.min(...xs)), g(Math.min(...ys)), g(Math.max(...xs)), g(Math.max(...ys))];
  const file = writeRegion({
    format: 1, id, name: id, bounds: [W, N - 0.1, W + 0.1, N], created: '2026-12-02', sources: {}, credits: [],
    dem: { north: N, west: W, dLat: step, dLon: step, unit: DEM_UNIT_M, minElev: 70, maxElev: 70, params: res.params, blockOffsets, maxErrorM: res.maxErrorM },
    vec: { scale: COORD_SCALE, chunksX: 1, chunksY: 1, nameCount: names.length, counts: { roads: 0, water: 0, areas: areas.length, pois: pois.length, points: 4 * areas.length },
      chunks: [{ offset: 0, length: vec.length, ext, roads: 0, water: 0, areas: areas.length, pois: pois.length, ...(salt.length ? { salt } : {}), ...(dry.length ? { dry } : {}) }] },
  }, dem, deflateSync(new TextEncoder().encode(names.join('\n'))), vec);
  return new Region(key, file, true);
}

const LAKES: TestArea[] = [
  { cls: AC.LAKE, name: 'Lake Salty', box: [143.52, -35.58, 143.56, -35.54], salt: true }, // 3.6 x 4.5 km: named from zoom 10
  { cls: AC.LAKE, name: 'Fresh Lake', box: [143.57, -35.58, 143.59, -35.56] }, // 1.8 x 2.2 km: from zoom 11
  { cls: AC.LAKE, name: '', box: [143.51, -35.52, 143.53, -35.51] },
];

/** Every feature of one layer in the zoom-z tiles over a box, with its tile and properties. */
function layerAt(world: World, z: number, layer: string, [w, s, e, n] = [143.5, -35.6, 143.6, -35.5]) {
  const tx = (lon: number) => Math.floor(((lon + 180) / 360) * 2 ** z);
  const ty = (lat: number) => { const r = (lat * Math.PI) / 180; return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * 2 ** z); };
  const out: { x: number; y: number; props: Record<string, unknown>; lon: number; lat: number }[] = [];
  for (let x = tx(w); x <= tx(e); x++) for (let y = ty(n); y <= ty(s); y++) {
    const bytes = vectorTile(world, z, x, y);
    const l = bytes.length ? new VectorTile(new Pbf(bytes)).layers[layer] : undefined;
    for (let i = 0; l && i < l.length; i++) {
      const f = l.feature(i), p = f.loadGeometry()[0][0];
      const lon = ((x + p.x / EXTENT) / 2 ** z) * 360 - 180;
      const lat = (Math.atan(Math.sinh(Math.PI - (2 * Math.PI * (y + p.y / EXTENT)) / 2 ** z)) * 180) / Math.PI;
      out.push({ x, y, props: f.properties, lon, lat });
    }
  }
  return out;
}

/** lon/lat of the point at fractions fx, fy across zoom-z tile x/y */
function tilePoint(z: number, x: number, y: number, fx: number, fy: number): [number, number] {
  return [((x + fx) / 2 ** z) * 360 - 180, (Math.atan(Math.sinh(Math.PI - (2 * Math.PI * (y + fy)) / 2 ** z)) * 180) / Math.PI];
}

test('toilets are in the tiles from zoom 13: one per 256 px cell drawn at 13, fountains one per 128 px', () => {
  // in zoom-13 tile 7362/4962 (lon 143.53 to 143.57, lat -35.58 to -35.55): three within 1.5 km of each
  // other in its north-west quarter (one 256 px cell, two 128 px cells), and one in its north-east quarter
  const at = [[0.1, 0.1], [0.2, 0.1], [0.4, 0.4], [0.75, 0.25]].map(([fx, fy]) => tilePoint(13, 7362, 4962, fx, fy));
  const world = new World();
  world.regions = [testRegion('wc', 'S36E143', 143.5, -35.5, [], [
    ...at.map(([lon, lat]) => ({ type: PT.TOILETS, lon, lat })),
    ...at.map(([lon, lat]) => ({ type: PT.WATER, lon, lat })),
  ])];
  const pois = (z: number, t: number) => layerAt(world, z, 'pois').filter((f) => f.props.t === t);
  assert.equal(pois(12, PT.TOILETS).length, 0, 'no toilets in zoom-12 tiles');
  const wc13 = pois(13, PT.TOILETS);
  assert.equal(wc13.length, 4, 'every toilet is in the zoom-13 tiles');
  assert.deepEqual(wc13.map((f) => f.props.tz === 13).filter(Boolean).length, 2, 'one per 256 px cell drawn at 13');
  assert.ok(wc13.every((f) => f.props.name === undefined), 'no names');
  assert.equal(pois(13, PT.WATER).filter((f) => f.props.tz === 13).length, 3, 'fountains: one per 128 px cell');
  // zoom 14 has tiles of its own: the four are in four different 128 px cells, so all are drawn at 14
  const wc14 = pois(14, PT.TOILETS);
  assert.equal(wc14.length, 4);
  assert.ok(wc14.every((f) => f.props.tz === 14));
});

test('salt lakes are marked, and each named lake is labelled once, from the zoom it is big enough', () => {
  const world = new World();
  world.regions = [testRegion('lakes-salt', 'S36E143', 143.5, -35.5, LAKES)];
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
  assert.ok(Math.abs(lab.lon - 143.54) < 0.002 && lab.lat > -35.575 && lab.lat < -35.545, `label at ${lab.lon}, ${lab.lat}`);
  // the lakes themselves: the salt one marked in every tile it is drawn in, the others never
  const areas = layerAt(world, 14, 'water_areas');
  assert.ok(areas.length >= 3);
  for (const a of areas) assert.equal(a.props.salt, a.props.name === 'Lake Salty' ? true : undefined, `${a.props.name} in tile ${a.x}/${a.y}`);
});

test('region files without a salt list draw every lake fresh', () => {
  const world = new World();
  world.regions = [testRegion('lakes-old', 'S36E143', 143.5, -35.5, LAKES.map(({ salt: _salt, ...a }) => a))];
  const feats = [...layerAt(world, 14, 'water_areas'), ...layerAt(world, 14, 'water_labels')];
  assert.ok(feats.some((f) => f.props.name === 'Lake Salty'));
  assert.ok(feats.every((f) => f.props.salt === undefined));
});

test('mainly dry lakes and river areas are marked, lakes on their name too, and older files mark none', () => {
  const lakes: TestArea[] = [
    { cls: AC.LAKE, name: 'Lake Mungo', box: [143.52, -35.58, 143.56, -35.54], dry: true },
    { cls: AC.LAKE, name: 'Pimpara Lake', box: [143.57, -35.58, 143.59, -35.56], dry: true, salt: true }, // both lists
    { cls: AC.LAKE, name: 'Fresh Lake', box: [143.51, -35.53, 143.53, -35.51] },
    { cls: AC.RIVER, name: 'Willandra Creek', box: [143.54, -35.53, 143.58, -35.51], dry: true },
    { cls: AC.RIVER, name: 'Murray River', box: [143.51, -35.595, 143.59, -35.585] },
  ];
  const marks = (list: TestArea[], layer: string) => {
    const world = new World();
    world.regions = [testRegion('lakes-dry', 'S36E143', 143.5, -35.5, list)];
    return Object.fromEntries(layerAt(world, 14, layer).map((f) => [f.props.name, [f.props.dry, f.props.salt]])) as Record<string, unknown[]>;
  };
  const names = { 'Lake Mungo': [true, undefined], 'Pimpara Lake': [true, true], 'Fresh Lake': [undefined, undefined] };
  const want = { water_labels: names, water_areas: { ...names, 'Willandra Creek': [true, undefined], 'Murray River': [undefined, undefined] } };
  for (const layer of ['water_areas', 'water_labels'] as const) {
    assert.deepEqual(marks(lakes, layer), want[layer], layer);
    const old = marks(lakes.map(({ dry: _dry, ...a }) => a), layer);
    assert.ok(Object.values(old).every(([dry]) => dry === undefined), `${layer} without a dry list`);
  }
});

test('the pieces of one lake share one label, also across a region edge', () => {
  // west region: a salt lake with a small piece 90 m off it, two lakes 8 km apart that share a name, and
  // the west piece of a lake that the region edge (143.6) cuts; east region: that lake's bigger east piece
  const west = testRegion('pieces-w', 'S36E143', 143.5, -35.5, [
    { cls: AC.LAKE, name: 'Lake Salty', box: [143.52, -35.58, 143.56, -35.54], salt: true },
    { cls: AC.LAKE, name: 'Lake Salty', box: [143.561, -35.57, 143.565, -35.56], salt: true },
    { cls: AC.LAKE, name: 'Twin Lake', box: [143.505, -35.595, 143.51, -35.59] },
    { cls: AC.LAKE, name: 'Twin Lake', box: [143.505, -35.52, 143.51, -35.515] },
    { cls: AC.WETLAND, name: 'Edge Lake', box: [143.58, -35.58, 143.6, -35.57] }, // 2.0 km²: alone, from zoom 12
  ]);
  const east = testRegion('pieces-e', 'S36E144', 143.6, -35.5, [
    { cls: AC.LAKE, name: 'Edge Lake', box: [143.6, -35.58, 143.625, -35.57] }, // 2.5 km²; together 4.5 km²: from zoom 11
  ]);
  const both: [number, number, number, number] = [143.5, -35.6, 143.7, -35.5];
  const named = (world: World, z: number) => layerAt(world, z, 'water_labels', both).map((l) => `${l.props.name} ${l.props.lz} ${l.lon > 143.6 ? 'east' : 'west'}`).sort();
  const world = new World();
  world.regions = [west];
  assert.deepEqual(named(world, 14), ['Edge Lake 12 west', 'Lake Salty 10 west', 'Twin Lake 13 west', 'Twin Lake 13 west']);
  world.regions = [west, east];
  assert.deepEqual(named(world, 14), ['Edge Lake 11 east', 'Lake Salty 10 west', 'Twin Lake 13 west', 'Twin Lake 13 west']);
  assert.deepEqual(named(world, 11), ['Edge Lake 11 east', 'Lake Salty 10 west']);
  world.regions = [west];
  assert.deepEqual(named(world, 14), ['Edge Lake 12 west', 'Lake Salty 10 west', 'Twin Lake 13 west', 'Twin Lake 13 west'], 'east region removed');
});
