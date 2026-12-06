/**
 * Android done-check on an emulator (run by GitHub Actions with KVM).
 *
 *   node tests/e2e/android-donecheck.mjs <app-debug.apk> <vic_S38E145.topo> <out-dir>
 *
 * With the phone in AIRPLANE MODE: the app opens to the globe, the region file
 * is chosen in the real Android file picker and loads, terrain and 10 m
 * contours show, GPS gets a fix (emulator GNSS), a waypoint drops, a measured
 * line shows its elevation profile (with Undo point and Done on screen), a
 * walking route plans, and after a full `adb reboot` the waypoint is still
 * there.  Real touch input is sent with `adb shell input tap`; the app state
 * is read through the WebView's DevTools protocol (debug build).  Screenshots
 * are taken with screencap.
 *
 * The software-rendered emulator is slow and sometimes unwell: just after boot it
 * can show Android's own "Pixel Launcher isn't responding" box over the app, and it
 * can deliver a tap many seconds late.  The box is answered with Wait, as a person
 * would; every tap on the page is confirmed to have landed before the next one, and
 * a tap that never reaches the app is repeated once (a tap that reached the app and
 * did nothing still fails).
 */
import { execFileSync, spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join, basename } from 'node:path';

const require = createRequire(process.env.PLAYWRIGHT_REQUIRE_FROM || import.meta.url);
const { _android: android } = require('playwright');
const [apk, region, outDir = 'donecheck-android'] = process.argv.slice(2);
const PKG = 'au.topoglobe.app';
mkdirSync(outDir, { recursive: true });
// whole-run watchdog: report what we have instead of hanging until the CI job timeout
setTimeout(() => {
  results.push({ name: 'done-check finished within 55 minutes', ok: false, detail: 'watchdog' });
  try { writeFileSync(join(outDir, 'results.json'), JSON.stringify({ results, when: new Date().toISOString() }, null, 2)); } catch { /* ignore */ }
  console.log('WATCHDOG: giving up after 55 minutes');
  process.exit(1);
}, 55 * 60 * 1000).unref();

const results = [];
const t0 = Date.now();
const stamp = () => `[${((Date.now() - t0) / 1000).toFixed(0).padStart(4)} s]`;
const check = (name, ok, detail = '') => {
  results.push({ name, ok: !!ok, detail });
  console.log(`${stamp()} ${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? ' – ' + detail : ''}`);
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// every adb call is bounded so a hung command fails the step instead of stalling the job
const adb = (...args) => execFileSync('adb', args, { encoding: 'utf8', maxBuffer: 64 << 20, timeout: 180000 }).trim();
const sh = (cmd) => adb('shell', cmd);
const log = (...a) => console.log(stamp(), '·', ...a);

function screencap(name) {
  try {
    const png = execFileSync('adb', ['exec-out', 'screencap', '-p'], { maxBuffer: 64 << 20, timeout: 60000 });
    writeFileSync(join(outDir, name), png);
  } catch (e) {
    log('screencap failed', e.message);
  }
}

function uiDump() {
  try {
    sh('rm -f /sdcard/ui.xml; timeout 30 uiautomator dump /sdcard/ui.xml >/dev/null 2>&1 || true');
    return sh('cat /sdcard/ui.xml 2>/dev/null || true');
  } catch {
    return '';
  }
}
function findNode(xml, pred) {
  const re = /<node [^>]*?>/g;
  let m;
  while ((m = re.exec(xml))) {
    const n = m[0];
    const attr = (k) => (new RegExp(`${k}="([^"]*)"`).exec(n) || [])[1] ?? '';
    const node = { text: attr('text'), desc: attr('content-desc'), cls: attr('class'), id: attr('resource-id'), pkg: attr('package'), bounds: attr('bounds') };
    if (pred(node)) {
      const b = /\[(\d+),(\d+)\]\[(\d+),(\d+)\]/.exec(node.bounds);
      if (b) return { ...node, x: (+b[1] + +b[3]) / 2, y: (+b[2] + +b[4]) / 2, l: +b[1], t: +b[2], r: +b[3], b: +b[4] };
    }
  }
  return null;
}
const tapXY = (x, y) => sh(`input tap ${Math.round(x)} ${Math.round(y)}`);

/** Android's own "<app> isn't responding" box (seen here for the emulator's home-screen app, still busy
 *  just after boot) sits over our app and takes every tap.  Answer it as a person would, with Wait. */
async function clearSystemDialogs() {
  for (let i = 0; i < 4; i++) {
    const xml = uiDump();
    const wait = findNode(xml, (n) => n.id === 'android:id/aerr_wait');
    if (!wait) return;
    log('system dialog', JSON.stringify(findNode(xml, (n) => n.id === 'android:id/alertTitle')?.text ?? ''), '– tapping Wait');
    tapXY(wait.x, wait.y);
    await sleep(2000);
  }
}
/** Poll fn until it is true or ms have passed (plain page.evaluate calls, as everywhere else here). */
async function waitFor(fn, ms) {
  for (const end = Date.now() + ms; ; await sleep(500)) {
    if (await fn()) return true;
    if (Date.now() > end) return false;
  }
}

const getprop = (k) => { try { return execFileSync('adb', ['shell', 'getprop', k], { encoding: 'utf8', timeout: 10000 }).trim(); } catch { return ''; } };
const bootId = () => { try { return execFileSync('adb', ['shell', 'cat /proc/sys/kernel/random/boot_id'], { encoding: 'utf8', timeout: 10000 }).trim(); } catch { return ''; } };

async function waitBoot(ms = 10 * 60 * 1000, notBootId = '') {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    if (getprop('sys.boot_completed') === '1') {
      const id = bootId();
      if (id && id !== notBootId) return id;
    }
    await sleep(3000);
  }
  return '';
}

/** Restart the phone; returns how it was restarted.  Proof of a real restart: the kernel boot id changes. */
async function rebootDevice(beforeId) {
  let avd = 'test';
  try { avd = execFileSync('adb', ['emu', 'avd', 'name'], { encoding: 'utf8', timeout: 10000 }).split(/\r?\n/)[0].trim() || avd; } catch { /* keep default */ }
  log('adb reboot (avd', avd + ')');
  try { execFileSync('adb', ['reboot'], { timeout: 60000 }); } catch (e) { log('adb reboot returned', e.message.split('\n')[0]); }
  let id = await waitBoot(7 * 60 * 1000, beforeId);
  if (id) return { how: 'adb reboot', id };
  // some emulator images never come back from a guest reboot: power-cycle the virtual device instead
  log('no boot after adb reboot – power-cycling the emulator (kill + cold boot)');
  try { execFileSync('adb', ['emu', 'kill'], { timeout: 30000 }); } catch { /* already gone */ }
  await sleep(15000);
  const sdk = process.env.ANDROID_HOME || process.env.ANDROID_SDK_ROOT || '/usr/local/lib/android/sdk';
  const emu = spawn(`${sdk}/emulator/emulator`, ['-avd', avd, '-no-window', '-gpu', 'swiftshader_indirect', '-noaudio', '-no-boot-anim', '-no-snapshot'], { detached: true, stdio: 'ignore' });
  emu.unref();
  id = await waitBoot(12 * 60 * 1000, beforeId);
  if (id) return { how: 'emulator power cycle (cold boot)', id };
  throw new Error('the device did not boot again');
}

let device, page, view;
async function attach() {
  sh(`am start -W -n ${PKG}/.MainActivity`);
  [device] = await android.devices({ omitDriverInstall: true });
  const webview = await device.webView({ pkg: PKG }, { timeout: 180000 });
  page = await webview.page();
  page.setDefaultTimeout(120000);
  await page.waitForFunction(() => !!window.__topo, null, { timeout: 180000 });
  // WebView placement on screen (from the native side), to convert CSS px to touch coordinates
  const dpr = await page.evaluate(() => window.devicePixelRatio);
  const vp = await page.evaluate(() => window.__topoNative?.viewportInfo()).catch(() => null);
  if (vp) view = { dpr, left: vp.left, top: vp.top };
  else {
    const wv = findNode(uiDump(), (n) => n.cls === 'android.webkit.WebView');
    view = { dpr, left: wv ? wv.l : 0, top: wv ? wv.t : 0 };
  }
  log('webview', JSON.stringify({ ...view, vp }));
  await installTapRecorder();
}
/** Count the touches that reach the page, so a tap that never arrived can be told from one the app ignored. */
async function installTapRecorder() {
  await page.evaluate(() => {
    if (window.__taps) return;
    window.__taps = { down: 0 };
    window.addEventListener('pointerdown', () => { window.__taps.down++; }, true);
  });
}
const tapCss = (x, y) => tapXY(view.left + x * view.dpr, view.top + y * view.dpr);
/** Tap an element of the page and wait until the click lands on it, so the next tap cannot overtake a
 *  late one.  A tap that never reaches the app is repeated once; a click that lands elsewhere fails.
 *  Like a person, first bring the element into view (the measure panel scrolls: after a few points its
 *  buttons sit below the fold) and wait, at most 10 s, until it has stopped moving (the menu slides
 *  open) and nothing covers it (a passing notice such as "Slow phone detected"). */
async function tapSel(sel) {
  for (let attempt = 1; ; attempt++) {
    const r = await page.evaluate(async (s) => {
      const e = document.querySelector(s);
      if (!e) return null;
      e.scrollIntoView({ block: 'nearest', inline: 'nearest' });
      const free = (c) => { const at = document.elementFromPoint(c.x + c.width / 2, c.y + c.height / 2); return !!at && e.contains(at); };
      let b = e.getBoundingClientRect();
      for (let i = 0; i < 40; i++) {
        await new Promise((res) => setTimeout(res, 250));
        const c = e.getBoundingClientRect();
        const still = c.x === b.x && c.y === b.y && c.width === b.width && c.height === b.height;
        b = c;
        if (still && free(c)) break;
      }
      const id = (window.__tapSeq = (window.__tapSeq || 0) + 1);
      (window.__tapHit = window.__tapHit || {})[id] = '';
      const h = (ev) => {
        const t = ev.target instanceof Element ? ev.target : null;
        const a = t && t.closest('[data-action]');
        window.__tapHit[id] = t && t.closest(s) ? 'hit' : a ? `[data-action="${a.dataset.action}"]` : t ? (t.id ? `#${t.id}` : t.tagName.toLowerCase()) : 'nothing';
        window.removeEventListener('click', h, true);
      };
      window.addEventListener('click', h, true);
      return { id, x: b.x + b.width / 2, y: b.y + b.height / 2 };
    }, sel);
    if (!r) throw new Error('no element ' + sel);
    tapCss(r.x, r.y);
    let got = '';
    await waitFor(async () => (got = await page.evaluate((id) => window.__tapHit[id], r.id)) !== '', 30000);
    if (got === 'hit') return;
    if (got) throw new Error(`tap on ${sel} landed on ${got}`);
    if (attempt >= 2) throw new Error(`tap on ${sel} did not reach the app after 2 attempts`);
    log(`tap on ${sel} did not reach the app in 30 s, tapping again`);
    await clearSystemDialogs();
  }
}
/** Open the menu with the dots and choose an item, each tap confirmed before the next. */
async function menuItem(action) {
  await tapSel('#dots');
  if (!(await waitFor(() => page.evaluate(() => !!document.querySelector('.menu.open')), 10000))) throw new Error('the menu did not open');
  await tapSel(`[data-action="${action}"]`);
}
/** Wait until the app is in the given mode ('browse', 'measure' or 'route'). */
async function expectMode(mode) {
  if (!(await waitFor(() => page.evaluate((m) => window.__topo.mode === m, mode), 20000))) {
    throw new Error(`the app is in ${await page.evaluate(() => window.__topo.mode)} mode, expected ${mode}`);
  }
}
/** The first tap anywhere folds the welcome menu.  Repeated once only if it never reached the page. */
async function firstTap() {
  for (let attempt = 1; attempt <= 2; attempt++) {
    const n0 = await page.evaluate(() => window.__taps.down);
    tapCss(200, 200);
    if (await waitFor(async () => (await page.evaluate(() => window.__taps.down)) > n0, 30000)) {
      return waitFor(() => page.evaluate(() => !document.querySelector('.menu.open')), 5000);
    }
    log(`first tap did not reach the app in 30 s${attempt < 2 ? ', tapping again' : ''}`);
    await clearSystemDialogs();
  }
  return false;
}
async function tapMap(lon, lat) {
  const p = await page.evaluate(([lo, la]) => { const q = window.__map.project([lo, la]); return { x: q.x, y: q.y }; }, [lon, lat]);
  tapCss(p.x, p.y);
}
/** Tap the map and wait until the tap shows up in the app state ('measure': one more measure
 *  point; 'route': the route destination set).  The software-rendered emulator can take many
 *  seconds to deliver a tap, so poll patiently (plain page.evaluate, as everywhere else here);
 *  only a tap that never arrives (an `input tap` delivered as a long press) is repeated, once. */
async function tapMapCounted(lon, lat, kind) {
  const count = () => page.evaluate((k) => (k === 'measure' ? window.__topo.measure.pts.length : (window.__topo.route.to ? 1 : 0)), kind);
  const before = await count();
  const grew = async (ms) => {
    for (const end = Date.now() + ms; Date.now() < end; await sleep(500)) if ((await count()) > before) return true;
    return false;
  };
  await tapMap(lon, lat);
  if (await grew(45000)) return;
  log(`map tap at ${lon}, ${lat} not registered after 45 s, tapping again`);
  await clearSystemDialogs();
  await tapMap(lon, lat);
  if (!(await grew(45000))) throw new Error(`map tap at ${lon}, ${lat} not registered after 2 attempts`);
}
async function idle(ms = 60000) {
  await page.evaluate((t) => new Promise((res) => {
    const m = window.__map;
    const done = () => res(true);
    if (m.areTilesLoaded() && !m.isMoving()) setTimeout(done, 500); else m.once('idle', done);
    setTimeout(done, t);
  }), ms).catch(() => undefined);
}

let geoTimer = null;
function startFakeGnss(lon, lat, alt) {
  // emulator GNSS: one NMEA fix per second, like a real receiver
  const send = () => { try { execFileSync('adb', ['emu', 'geo', 'fix', String(lon), String(lat), String(alt), '9'], { timeout: 10000 }); } catch { /* ignore */ } };
  send();
  geoTimer = setInterval(send, 1000);
}

try {
  // ------------------------------------------------------------ setup: airplane mode, install, region file in Downloads
  await waitBoot(5 * 60 * 1000);
  adb('install', '-r', '-g', apk);
  const perms = sh(`dumpsys package ${PKG}`);
  check('APK has no INTERNET permission', !/android\.permission\.INTERNET/.test(perms), 'requested: ' + (perms.match(/android\.permission\.[A-Z_]+/g) || []).filter((v, i, a) => a.indexOf(v) === i).join(', '));
  try { sh('cmd connectivity airplane-mode enable'); } catch { sh('settings put global airplane_mode_on 1'); }
  try { sh('cmd location set-location-enabled true'); } catch { /* older images */ }
  await sleep(3000);
  check('phone is in airplane mode', sh('settings get global airplane_mode_on') === '1');
  adb('push', region, `/sdcard/Download/${basename(region)}`);
  try { sh('content call --method scan_volume --uri content://media --arg external_primary'); } catch { /* best effort */ }

  // ------------------------------------------------------------ 1. opens to the globe
  await attach();
  await sleep(6000);
  await clearSystemDialogs();
  screencap('01-launch-welcome-menu.png');
  check('menu open at launch with welcome line', await page.isVisible('.menu.open .welcome'));
  check('first tap folds the menu to the dots', await firstTap());
  const globe = await page.evaluate(() => ({ p: window.__map?.getProjection()?.type, z: window.__map?.getZoom() }));
  check('app opens to the globe', globe.p === 'globe' && globe.z < 3, JSON.stringify(globe));
  screencap('02-globe.png');

  // ------------------------------------------------------------ 2. region file via the phone's file picker
  await menuItem('add-region');
  const want = basename(region);
  let picked = false;
  for (let attempt = 0; attempt < 14 && !picked; attempt++) {
    await sleep(2500);
    const xml = uiDump();
    const sysWait = findNode(xml, (n) => n.id === 'android:id/aerr_wait');
    if (sysWait) { log('system dialog over the file picker – tapping Wait'); tapXY(sysWait.x, sysWait.y); continue; }
    const file = findNode(xml, (n) => n.text === want);
    if (file) { tapXY(file.x, file.y); picked = true; break; }
    if (attempt === 0) writeFileSync(join(outDir, 'picker-ui.xml'), xml);
    const roots = findNode(xml, (n) => /show roots/i.test(n.desc));
    // root list entries live in the navigation drawer (resource-id .../roots_list or a TextView titled Downloads)
    const downloads = findNode(xml, (n) => /^Downloads$/.test(n.text) && !/toolbar|title/i.test(n.id));
    // the phone's own storage (named after the device); not text in a system dialog ("Pixel Launcher isn't responding")
    const internal = findNode(xml, (n) => /sdk_gphone|Internal storage|^Pixel/i.test(n.text) && n.pkg !== 'android');
    const dlFolder = findNode(xml, (n) => n.text === 'Download');
    log('picker', JSON.stringify({ attempt, downloads: !!downloads, roots: !!roots, internal: !!internal, dlFolder: !!dlFolder }));
    if (dlFolder) tapXY(dlFolder.x, dlFolder.y);
    else if (attempt >= 6 && internal) tapXY(internal.x, internal.y);
    else if (downloads && attempt < 6) tapXY(downloads.x, downloads.y);
    else if (roots) tapXY(roots.x, roots.y);
  }
  screencap('03-file-picker.png');
  check('region chosen in the Android file picker', picked);
  await page.waitForFunction(() => window.__topo.regions.size > 0, null, { timeout: 240000 });
  const reg = await page.evaluate(() => [...window.__topo.regions.values()].map((r) => `${r.id} ${r.name} ${(r.size / 1048576).toFixed(2)} MiB`));
  check('region file loads', reg.length === 1, reg.join(', '));
  await sleep(4000);
  screencap('04-region-loaded.png');

  // ------------------------------------------------------------ 3. tap region on globe view -> 3D terrain + contours
  await page.evaluate(() => { window.__gov.pin(1); window.__map.jumpTo({ center: [145.5, -37.5], zoom: 6.5, pitch: 0, bearing: 0 }); });
  await idle(30000);
  await tapMap(145.5, -37.5);
  if (!(await waitFor(() => page.evaluate(() => window.__map.isMoving() || window.__map.getZoom() > 10.5), 45000))) {
    log('tap on the region not registered after 45 s, tapping again');
    await clearSystemDialogs();
    await tapMap(145.5, -37.5);
  }
  await page.waitForFunction(() => window.__map.getZoom() > 10.5 && !window.__map.isMoving(), null, { timeout: 120000 });
  check('tapping the region flies into the 3D map', (await page.evaluate(() => window.__map.getPitch())) > 40);
  await page.evaluate(() => window.__map.jumpTo({ center: [145.355, -37.86], zoom: 14.2, pitch: 60, bearing: 30 }));
  await idle(120000);
  const t = await page.evaluate(() => {
    const m = window.__map;
    const c = m.querySourceFeatures('contours', { sourceLayer: 'contours' });
    const lv = [...new Set(c.map((f) => f.properties.ele))].sort((a, b) => a - b);
    return { terrain: !!m.getTerrain(), pitch: m.getPitch(), contours: c.length, levels: lv.slice(0, 12), roads: m.querySourceFeatures('vec', { sourceLayer: 'roads' }).length };
  });
  check('3D terrain shows', t.terrain && t.pitch > 40, `pitch ${Math.round(t.pitch)}`);
  check('10 m contours show', t.levels.length > 3 && t.levels.every((l) => l % 10 === 0) && t.levels.some((l) => l % 50 !== 0), `${t.contours} features, levels ${t.levels.join(',')}`);
  screencap('05-terrain-contours.png');

  // ------------------------------------------------------------ 4. GPS fix (no network: GNSS only)
  startFakeGnss(145.3557, -37.8571, 590);
  await page.evaluate(() => window.__map.jumpTo({ center: [145.355, -37.86], zoom: 13.5, pitch: 0, bearing: 0 }));
  await menuItem('gps');
  await sleep(3000);
  const dlg = findNode(uiDump(), (n) => /While using the app|Only this time|Allow/i.test(n.text));
  if (dlg) tapXY(dlg.x, dlg.y);
  await page.waitForFunction(() => window.__topo.gps.fix && window.__topo.gps.fix.provider !== 'last-known', null, { timeout: 240000 });
  const fix = await page.evaluate(() => window.__topo.gps.fix);
  check('GPS gets a fix', !!fix, `±${Math.round(fix.accuracy)} m at ${fix.lat.toFixed(5)}, ${fix.lon.toFixed(5)} (${fix.provider})`);
  await sleep(4000);
  screencap('06-gps-fix.png');

  // ------------------------------------------------------------ 5. waypoint
  await menuItem('waypoint');
  await page.waitForFunction(() => window.__topo.waypoints.length === 1, null, { timeout: 60000 });
  const wp = await page.evaluate(() => window.__topo.waypoints[0]);
  check('waypoint drops', !!wp, `${wp.name} at ${wp.lat.toFixed(5)}, ${wp.lon.toFixed(5)}, ${wp.elev} m (${wp.source})`);
  await sleep(1500);
  screencap('07-waypoint.png');

  // ------------------------------------------------------------ 6. measured line with elevation profile
  await page.evaluate(() => window.__map.jumpTo({ center: [145.355, -37.875], zoom: 12.6, pitch: 0, bearing: 0 }));
  await idle(60000);
  await menuItem('measure');
  await expectMode('measure');
  await sleep(1000);
  await tapMapCounted(145.343, -37.858, 'measure');
  await sleep(1000);
  await tapMapCounted(145.355, -37.866, 'measure');
  await sleep(2000);
  await tapMapCounted(145.367, -37.858, 'measure');
  await page.waitForFunction(() => { const m = window.__topo.measure; return m.pts.length === 3 && m.profile && m.profile.stats.distance > 2000; }, null, { timeout: 120000 });
  const pr = await page.evaluate(() => ({ n: window.__topo.measure.profile.dist.length, st: window.__topo.measure.profile.stats, h: document.querySelector('#sheet h2')?.textContent }));
  check('measured line shows its elevation profile', pr.n > 50 && (await page.isVisible('#profile')), `${pr.h}; ↑${Math.round(pr.st.ascent)} m ↓${Math.round(pr.st.descent)} m`);
  screencap('08-measure-profile.png');
  // the panel is kept low while measuring, so it scrolls: Undo point and Done must show without scrolling it
  // (look before tapping, as tapSel scrolls to a button first)
  const foot = await page.evaluate(() => ['m-undo', 'm-done'].map((a) => {
    const e = document.querySelector(`#sheet [data-action="${a}"]`);
    const r = e?.getBoundingClientRect();
    const at = r && document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
    return { a, ok: !!r && r.top >= 0 && r.left >= 0 && r.bottom <= innerHeight && r.right <= innerWidth && !!at && e.contains(at), y: r ? `${Math.round(r.top)}–${Math.round(r.bottom)}` : 'missing', h: innerHeight };
  }));
  check('measure panel shows Undo point and Done without scrolling', foot.every((b) => b.ok), `${foot.map((b) => `${b.a} at y ${b.y}`).join(', ')} of ${foot[0].h} px`);
  await tapSel('[data-action="m-done"]');
  await expectMode('browse');
  await sleep(800);

  // ------------------------------------------------------------ 7. walking route
  await menuItem('route');
  await expectMode('route');
  await sleep(1500);
  await tapMapCounted(145.3745, -37.8722, 'route');
  await page.waitForFunction(() => window.__topo.route.result || /No route/.test(document.querySelector('#sheet h2')?.textContent || ''), null, { timeout: 300000 });
  const rt = await page.evaluate(() => ({ ok: !!window.__topo.route.result, h: document.querySelector('#sheet h2')?.textContent, legs: window.__topo.route.result?.legs.slice(0, 5).map((l) => l.name) }));
  check('walking route plans', rt.ok, `${rt.h}; via ${(rt.legs || []).join(' → ')}`);
  await sleep(3000); // let the software-rendered emulator repaint the result panel
  screencap('09-route.png');

  // ------------------------------------------------------------ 8. reboot, waypoint still there
  clearInterval(geoTimer);
  try { await device.close(); } catch { /* ignore */ }
  const before = bootId();
  const rb = await rebootDevice(before);
  check('phone restarted', rb.id && rb.id !== before, `${rb.how}; kernel boot id ${before.slice(0, 8)}… → ${rb.id.slice(0, 8)}…`);
  await sleep(15000);
  // a freshly booted phone shows the (non-secure) lock screen: dismiss it like a user would
  try { sh('input keyevent 82'); sh('wm dismiss-keyguard'); } catch { /* best effort */ }
  await sleep(2000);
  check('still in airplane mode after reboot', sh('settings get global airplane_mode_on') === '1');
  await attach();
  await sleep(6000);
  await clearSystemDialogs();
  const after = await page.evaluate(() => ({ wps: window.__topo.waypoints.map((w) => w.name), regions: [...window.__topo.regions.keys()] }));
  check('after a reboot the waypoint is still there', after.wps.includes(wp.name), `waypoints: ${after.wps.join(', ')}; regions: ${after.regions.join(', ')}`);
  await firstTap();
  await menuItem('waypoints');
  await sleep(1500);
  screencap('10-after-reboot-waypoints.png');
} catch (e) {
  check('done-check ran to completion', false, e.message.split('\n')[0]);
  screencap('99-failure.png');
  writeFileSync(join(outDir, 'failure-ui.xml'), uiDump());
} finally {
  clearInterval(geoTimer);
  writeFileSync(join(outDir, 'results.json'), JSON.stringify({ results, when: new Date().toISOString() }, null, 2));
  try {
    const lc = execFileSync('adb', ['logcat', '-d', '-t', '4000'], { maxBuffer: 64 << 20, timeout: 60000, encoding: 'utf8' });
    writeFileSync(join(outDir, 'logcat.txt'), lc);
  } catch { /* ignore */ }
}
const failed = results.filter((r) => !r.ok);
console.log(failed.length ? `\n${failed.length} check(s) FAILED` : '\nALL CHECKS PASSED');
process.exit(failed.length ? 1 : 0);
