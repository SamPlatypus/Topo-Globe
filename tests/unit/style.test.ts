import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validateStyleMin } from '@maplibre/maplibre-gl-style-spec';
import { buildStyle } from '../../src/map/style';

test('the map style is valid', () => {
  for (const bounds of [null, [141, -39, 148, -34]] as const) {
    const errors = validateStyleMin(buildStyle({ bounds: bounds as [number, number, number, number] | null }) as never);
    assert.deepEqual(errors.map((e) => e.message), [], `bounds ${bounds}`);
  }
});

test('lakes are drawn over the watercourses, river areas and wetlands under them', () => {
  const style = buildStyle({ bounds: [141, -39, 148, -34] });
  const ids = style.layers.map((l) => l.id);
  const at = (id: string) => {
    assert.ok(ids.includes(id), `layer ${id}`);
    return ids.indexOf(id);
  };
  assert.ok(at('water-area') < at('water-line') && at('water-line') < at('lake-area'), ids.join(' '));
  const filter = (id: string) => JSON.stringify((style.layers[at(id)] as { filter?: unknown }).filter);
  assert.equal(filter('lake-area'), JSON.stringify(['==', ['get', 'cls'], 0]));
  assert.equal(filter('water-area'), JSON.stringify(['match', ['get', 'cls'], [2, 3], true, false]));
});
