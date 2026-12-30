// usage: node tools/checks/region-check.mjs <out-prefix> <spec>
//   spec, as JSON inline or a .json file:
//     { "files":  ["work/regions/vic_S38E142.topo", ...],
//       "views":  [{ "name": "hallsgap", "lon": 142.52, "lat": -37.14, "z": 14, "pitch": 0, "bearing": 0 }],
//       "routes": [{ "name": "pinnacle", "from": [lon, lat], "to": [lon, lat] }] }
// Loads the region files through the app's "Add region" file picker. For each view it saves a screenshot
// (<out-prefix>-<name>.png) and prints what is drawn there: contours, roads, waterways, named POIs, 3D terrain.
// For each route it opens Route in the menu and taps both ends on the map, as a person would, and prints the
// result: length, time, ascent/descent, height range, the main legs, and the note if a tap was moved onto
// the connected network. Ends with the number of requests that tried to leave the machine, which must be 0.
// Needs the built app served on 127.0.0.1:4173 (see README.md). DSF=2 gives sharper screenshots.
import { openApp, loadRegions, waitIdle, pinQuality, showView, screenshot } from './lib/app.mjs';
import { readSpec } from './lib/spec.mjs';

const [prefix, specArg] = process.argv.slice(2);
const spec = readSpec(specArg);
const { browser, page, external } = await openApp({ dsf: +(process.env.DSF || 1) });
console.log('loaded', (await loadRegions(page, spec.files)).join(' | '));

const describe = () => page.evaluate(() => {
  const m = window.__map;
  const c = m.querySourceFeatures('contours', { sourceLayer: 'contours' });
  const roads = m.querySourceFeatures('vec', { sourceLayer: 'roads' });
  const water = m.querySourceFeatures('vec', { sourceLayer: 'water_lines' }).map((f) => f.properties.name).filter(Boolean);
  const pois = m.querySourceFeatures('vec', { sourceLayer: 'pois' }).map((f) => f.properties.name + (f.properties.ele ? ` ${f.properties.ele} m` : '')).filter((s) => !s.startsWith('undefined'));
  // lake and wetland names placed on screen (after collisions), and the salt lakes and pans and the dry lakes and river areas drawn
  const lakes = m.queryRenderedFeatures({ layers: ['lake-label'] }).map((f) => f.properties.name + (f.properties.salt ? ' (salt)' : f.properties.dry ? ' (dry)' : ''));
  const marked = (mark) => [...new Set(m.queryRenderedFeatures({ layers: ['lake-area', 'water-area'] }).filter((f) => f.properties[mark]).map((f) => f.properties.name || '(no name)'))].slice(0, 8);
  return { contours: c.length, roads: roads.length, roadNames: [...new Set(roads.map((f) => f.properties.name).filter(Boolean))].slice(0, 6), water: [...new Set(water)].slice(0, 5), lakes: [...new Set(lakes)].slice(0, 8), saltAreas: marked('salt'), dryAreas: marked('dry'), pois: [...new Set(pois)].slice(0, 6), terrain: !!m.getTerrain() };
});

for (const v of spec.views ?? []) {
  await showView(page, v);
  await screenshot(page, `${prefix}-${v.name}.png`);
  console.log(v.name, JSON.stringify(await describe()));
}

for (const r of spec.routes ?? []) {
  const w = Math.min(r.from[0], r.to[0]), e = Math.max(r.from[0], r.to[0]), s = Math.min(r.from[1], r.to[1]), n = Math.max(r.from[1], r.to[1]);
  await pinQuality(page);
  await page.evaluate((b) => window.__map.fitBounds(b, { padding: { top: 110, bottom: 430, left: 60, right: 60 }, animate: false, pitch: 0, bearing: 0 }), [[w, s], [e, n]]);
  await waitIdle(page);
  await page.click('#dots');
  await page.click('[data-action="route"]');
  await page.waitForTimeout(600);
  for (const p of [r.from, r.to]) {
    const q = await page.evaluate((ll) => { const z = window.__map.project(ll); return { x: z.x, y: z.y }; }, p);
    await page.mouse.click(q.x, q.y);
    await page.waitForTimeout(700);
  }
  await page.waitForFunction(() => window.__topo.route.result || document.querySelector('#sheet h2')?.textContent?.includes('No route'), null, { timeout: 180000 });
  await waitIdle(page, 20000);
  const out = await page.evaluate(() => {
    const t = window.__topo.route, res = t.result;
    if (!res) return { heading: document.querySelector('#sheet h2')?.textContent, text: document.querySelector('#sheet p')?.textContent };
    const st = res.profile.stats;
    return {
      note: [...document.querySelectorAll('#sheet p.note')].map((p) => p.textContent).find((x) => x.startsWith('The route')) || '',
      heading: document.querySelector('#sheet h2')?.textContent, from: t.from, to: t.to,
      km: +(st.distance / 1000).toFixed(2), minutes: Math.round(res.seconds / 60), up: Math.round(st.ascent), down: Math.round(st.descent), min: Math.round(st.min), max: Math.round(st.max),
      legs: res.legs.filter((l) => l.metres >= 30).slice(0, 10).map((l) => `${l.name || 'cls' + l.cls} ${Math.round(l.metres)} m`),
    };
  });
  await screenshot(page, `${prefix}-${r.name}.png`);
  console.log(r.name, JSON.stringify(out));
  await page.click('[data-action="r-done"]').catch(() => {});
  await page.waitForTimeout(500);
}

console.log('external requests', external.length, external.slice(0, 3).join(' '));
await browser.close();
