// Shared Playwright helpers for the checks that run the real app in Chromium (phone-sized, touch).
// The app is the built bundle served by tests/e2e/serve.mjs. Every request that would leave that server is
// blocked and counted, so each check also shows that the app made no network calls.
import { createRequire } from 'node:module';

// Same switch as tests/e2e/browser-donecheck.mjs: PLAYWRIGHT_REQUIRE_FROM picks a Playwright install other
// than the repo's, for a machine whose pre-installed browser belongs to another Playwright version.
const require = createRequire(process.env.PLAYWRIGHT_REQUIRE_FROM || import.meta.url);
const { chromium } = require('playwright');

export const APP_URL = process.env.APP_URL || 'http://127.0.0.1:4173/';
const ORIGIN = new URL(APP_URL).origin + '/';

/** Open the app and fold the welcome menu with the first tap. Returns { browser, page, external }. */
export async function openApp({ dsf = 1 } = {}) {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ viewport: { width: 412, height: 860 }, deviceScaleFactor: dsf, isMobile: true, hasTouch: true });
  const external = [];
  await ctx.route('**/*', (r) => {
    const u = r.request().url();
    if (u.startsWith(ORIGIN) || u.startsWith('blob:') || u.startsWith('data:')) return r.continue();
    external.push(u);
    return r.abort();
  });
  const page = await ctx.newPage();
  page.on('pageerror', (e) => console.log('[pageerror]', e.message));
  page.on('console', (m) => { if (m.type() === 'error') console.log('[console error]', m.text().slice(0, 200)); });
  await page.goto(APP_URL);
  await page.waitForTimeout(2500);
  await page.mouse.click(206, 200); // the first tap anywhere folds the welcome menu to the dots
  await page.waitForTimeout(1200);
  return { browser, page, external };
}

/** Load region files through the app's own "Add region" menu item and file picker. Returns "id name" per region. */
export async function loadRegions(page, files) {
  for (const f of files) {
    const before = await page.evaluate(() => window.__topo.regions.size);
    await page.click('#dots');
    const [chooser] = await Promise.all([page.waitForEvent('filechooser'), page.click('[data-action="add-region"]')]);
    await chooser.setFiles(f);
    await page.waitForFunction((n) => window.__topo.regions.size > n, before, { timeout: 90000 });
    await page.waitForTimeout(800);
    if (await page.evaluate(() => document.querySelector('#menu').classList.contains('open'))) await page.click('#dots').catch(() => {});
  }
  await page.waitForTimeout(3000);
  return page.evaluate(() => [...window.__topo.regions.values()].map((r) => `${r.id} ${r.name}`));
}

/** Wait until the map has stopped moving and all its tiles are drawn (at most maxMs). */
export function waitIdle(page, maxMs = 60000, settleMs = 600) {
  return page.evaluate(([t, s]) => new Promise((res) => {
    const m = window.__map;
    const done = () => res(1);
    if (m.areTilesLoaded() && !m.isMoving()) setTimeout(done, s); else m.once('idle', done);
    setTimeout(done, t);
  }), [maxMs, settleMs]);
}

/** Pin the frame-rate governor's quality level, so a slow software-rendered browser can't step it down mid-check. */
export function pinQuality(page, level = 2) {
  return page.evaluate((l) => window.__gov.pin(l), level);
}

/** Save a screenshot. The browser here draws the map in software (no GPU), which on a busy machine can take
 *  tens of seconds for one frame of a full view, so allow far more than Playwright's default 30 s. */
export function screenshot(page, path) {
  return page.screenshot({ path, timeout: 180000 });
}

/** Jump to a view { lon, lat, z, pitch?, bearing? } and wait until it is drawn. */
export async function showView(page, v) {
  await pinQuality(page);
  await page.evaluate((c) => window.__map.jumpTo(c), { center: [v.lon, v.lat], zoom: v.z, pitch: v.pitch ?? 0, bearing: v.bearing ?? 0 });
  await waitIdle(page);
  await page.waitForTimeout(800);
}
