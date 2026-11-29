import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ToiletThinning, TOILETS_ALL_FROM_Z } from '../../src/worker/tiles';
import { EXTENT } from '../../src/shared/mvt';

test('crowded toilets show from later zooms, isolated ones from zoom 14', () => {
  const px = (p: number) => (p / 512) * EXTENT; // pixels of a zoom-14 tile -> tile coordinates
  const th = new ToiletThinning(14);
  assert.equal(th.minZoom(px(10), px(10)), 14, 'first in its 128 px cell');
  assert.equal(th.minZoom(px(20), px(10)), 16, 'same zoom-14 and zoom-15 cell');
  assert.equal(th.minZoom(px(70), px(10)), 15, 'same zoom-14 cell, next zoom-15 cell');
  assert.equal(th.minZoom(px(75), px(12)), 16, 'that zoom-15 cell is taken now');
  assert.equal(th.minZoom(px(300), px(300)), 14, 'another zoom-14 cell');
  assert.equal(TOILETS_ALL_FROM_Z, 16);
  // an isolated toilet shows from zoom 14 wherever it is in the tile, edges included
  for (const [x, y] of [[0, 0], [511.9, 511.9], [256, 3]]) assert.equal(new ToiletThinning(14).minZoom(px(x), px(y)), 14);
  // grids of a zoom-14 tile: 4 x 4 cells at zoom 14, 12 x 12 (about 85 px on screen) at zoom 15
  const dense = new ToiletThinning(14);
  const count = { 14: 0, 15: 0, 16: 0 } as Record<number, number>;
  for (let y = 2; y < 512; y += 4) for (let x = 2; x < 512; x += 4) count[dense.minZoom(px(x), px(y))]++;
  assert.equal(count[14], 16);
  assert.equal(count[15], 144 - 16);
  assert.equal(count[14] + count[15] + count[16], 128 * 128);
});
