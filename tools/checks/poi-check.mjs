// usage: node tools/checks/poi-check.mjs <out-prefix | -> <spec>
//   spec, as JSON inline or a .json file:
//     { "files": ["work/regions/vic_S38E144.topo"], "views": [{ "name": "cbd14", "lon": 144.9631, "lat": -37.8136, "z": 14 }] }
// For each view (flat, north up): toilets and drinking fountains in the view's tile data against the number
// drawn, and how many street names are drawn. The zoom thinning may hide crowded ones but must never drop
// them from the data, and from zoom 16 it hides none (a label can still give way where it would overlap
// another). Saves a screenshot (<out-prefix>-<name>.png) unless the prefix is '-'. Needs the built app
// served on 127.0.0.1:4173 (see README.md).
import { openApp, loadRegions, showView, screenshot } from './lib/app.mjs';
import { readSpec } from './lib/spec.mjs';

const TOILETS = 9, WATER = 7; // PT.TOILETS and PT.WATER in src/shared/vectorcodec.ts

const [prefix, specArg] = process.argv.slice(2);
const spec = readSpec(specArg);
const { browser, page, external } = await openApp({ dsf: +(process.env.DSF || 2) });
console.log('loaded', (await loadRegions(page, spec.files)).join(' | '));

for (const v of spec.views) {
  await showView(page, { ...v, pitch: 0, bearing: 0 });
  if (prefix !== '-') await screenshot(page, `${prefix}-${v.name}.png`);
  const n = await page.evaluate(([T, W]) => {
    const m = window.__map, bb = m.getBounds();
    const inView = (f) => { const [x, y] = f.geometry.coordinates; return x >= bb.getWest() && x <= bb.getEast() && y >= bb.getSouth() && y <= bb.getNorth(); };
    // the same POI can be in several tiles, so count distinct positions
    const inData = (t) => new Set(m.querySourceFeatures('vec', { sourceLayer: 'pois' }).filter((f) => f.properties.t === t && inView(f)).map((f) => f.geometry.coordinates.map((c) => c.toFixed(5)).join(','))).size;
    const drawn = m.queryRenderedFeatures({ layers: ['poi', 'poi-toilets'].filter((id) => m.getLayer(id)) });
    const streets = new Set(m.queryRenderedFeatures({ layers: ['road-label'] }).map((f) => f.properties.name)).size;
    return {
      toiletsInData: inData(T), toiletsDrawn: drawn.filter((f) => f.properties.t === T).length,
      fountainsInData: inData(W), fountainsDrawn: drawn.filter((f) => f.properties.t === W).length,
      streetNames: streets,
    };
  }, [TOILETS, WATER]);
  console.log(v.name, JSON.stringify(n));
}

console.log('external requests', external.length);
await browser.close();
