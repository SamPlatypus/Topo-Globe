import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validateStyleMin, featureFilter, createExpression, latest } from '@maplibre/maplibre-gl-style-spec';
import { buildStyle, poiFilter } from '../../src/map/style';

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

test('salt lakes and mainly dry lakes have their own look, and say so after the name', () => {
  const style = buildStyle({ bounds: [141, -39, 148, -34] });
  const spec = latest as unknown as Record<string, Record<string, never>>;
  const value = (id: string, kind: 'paint' | 'layout', prop: string, properties: Record<string, unknown>): string => {
    const layer = style.layers.find((l) => l.id === id) as unknown as { type: string; paint: Record<string, unknown>; layout: Record<string, unknown> };
    const e = createExpression(layer[kind][prop], spec[`${kind}_${layer.type}`][prop]);
    assert.ok(e.result === 'success', `${id} ${prop}`);
    return String(e.value.evaluate({ zoom: 12 } as never, { type: 1, properties } as never));
  };
  const text = (name: string, marks = {}) => value('lake-label', 'layout', 'text-field', { name, ...marks });
  assert.equal(text('Lake Hume'), 'Lake Hume');
  assert.equal(text('Lake Tyrrell', { salt: true }), 'Lake Tyrrell (salt)');
  assert.equal(text('Bailey Plain Salt Pan', { salt: true }), 'Bailey Plain Salt Pan');
  assert.equal(text('Lake Mungo', { dry: true }), 'Lake Mungo (dry)');
  for (const name of ['Dry Lake', 'The Dry Lake', 'Lake Dry']) assert.equal(text(name, { dry: true }), name, 'the name says so already');
  for (const name of ['Drysdale Lake', 'Wollundry Lagoon']) assert.equal(text(name, { dry: true }), `${name} (dry)`, '"dry" inside a word does not');
  assert.equal(text('Pimpara Lake', { salt: true, dry: true }), 'Pimpara Lake (salt)', 'a dry salt lake is a salt lake');
  for (const [id, kind, prop] of [['lake-area', 'paint', 'fill-color'], ['lake-area', 'paint', 'fill-outline-color']] as const) {
    const [fresh, salt, dry, both] = [{}, { salt: true }, { dry: true }, { salt: true, dry: true }].map((m) => value(id, kind, prop, { cls: 0, ...m }));
    assert.ok(fresh !== salt && fresh !== dry, `${prop}: ${fresh} ${salt} ${dry}`);
    assert.equal(both, salt);
    if (prop === 'fill-color') assert.notEqual(salt, dry);
    // a mainly dry river area looks like a dry lake; any other looks as before, and so do the wetlands
    const river = (m = {}) => value('water-area', kind, prop, { cls: 2, ...m });
    assert.equal(river({ dry: true }), dry);
    assert.equal(river(), fresh);
    if (prop === 'fill-color') assert.ok(![fresh, salt, dry].includes(value('water-area', kind, prop, { cls: 3 })), 'wetlands have their own');
  }
});

test('the Facilities switch takes the drinking fountains out of the point layer, and nothing else', () => {
  const style = buildStyle({ bounds: [141, -39, 148, -34] });
  const poi = style.layers.find((l) => l.id === 'poi') as { filter?: unknown };
  assert.deepEqual(poi.filter, poiFilter(true), 'the style starts with the switch on');
  const off = { ...style, layers: style.layers.map((l) => (l.id === 'poi' ? { ...l, filter: poiFilter(false) } : l)) };
  assert.deepEqual(validateStyleMin(off as never).map((e) => e.message), [], 'and is valid with it off');
  // t: 1 peak, 4 hut, 6 camp, 7 drinking water, 9 toilets (own layer); tz: the zoom a thinned point shows from
  const drawn = (on: boolean, zoom: number, t: number, tz?: number) =>
    featureFilter(poiFilter(on), 'layers[0].filter').filter({ zoom }, { type: 1, properties: { t, ...(tz ? { tz } : {}) } } as never);
  for (const t of [1, 4, 6]) for (const on of [true, false]) assert.equal(drawn(on, 13, t), true, `type ${t}, switch ${on ? 'on' : 'off'}`);
  assert.equal(drawn(true, 13, 7, 13), true, 'a fountain from its zoom');
  assert.equal(drawn(true, 13, 7, 15), false, 'not before it');
  assert.equal(drawn(true, 16, 7, 16), true);
  for (const zoom of [13, 16, 18]) assert.equal(drawn(false, zoom, 7, 13), false, `no fountain at ${zoom} with the switch off`);
  for (const on of [true, false]) assert.equal(drawn(on, 16, 9, 13), false, 'toilets are not in this layer');
});

test('a WC sits on its spot if there is room, else just beside it, and still gives way to the other labels', () => {
  const style = buildStyle({ bounds: [141, -39, 148, -34] });
  const wc = style.layers.find((l) => l.id === 'poi-toilets') as { layout: Record<string, unknown> };
  const anchors = wc.layout['text-variable-anchor'] as string[];
  assert.equal(anchors[0], 'center', 'on its spot first');
  assert.deepEqual([...anchors].sort(), ['bottom', 'bottom-left', 'bottom-right', 'center', 'left', 'right', 'top', 'top-left', 'top-right']);
  const offset = wc.layout['text-radial-offset'] as number;
  assert.ok(offset > 0 && offset <= 1, `beside it, at most 1 em away (${offset})`);
  // labels higher in the style are placed first: the street names, lake names and other map symbols win
  const ids = style.layers.map((l) => l.id);
  for (const id of ['road-label', 'lake-label', 'poi']) assert.ok(ids.indexOf('poi-toilets') < ids.indexOf(id), `below ${id}`);
});
