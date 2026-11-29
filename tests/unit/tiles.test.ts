import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PoiThinning, THINNING, THIN_ALL_FROM_Z } from '../../src/worker/tiles';
import { EXTENT } from '../../src/shared/mvt';
import { PT } from '../../src/shared/vectorcodec';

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
