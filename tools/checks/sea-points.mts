// usage: npx tsx tools/checks/sea-points.mts <file.topo> lon,lat,land|sea[,label] ...
// Land or sea in the region file as built: is each point inside one of the file's sea areas (class 1, in a file
// whose header says it carries its own coastline)? Also prints how much of the cell is sea. This checks what ships,
// whatever OSM extract is at hand: osm_sea.py rebuilds the sea from an extract, and a state extract cuts the
// coastline at the border (see there). Exits 1 on a BAD.
import { readFileSync } from 'node:fs';
import { Region } from '../../src/worker/region.ts';
import { AC } from '../../src/shared/vectorcodec.ts';

const [file, ...pts] = process.argv.slice(2);
if (!file || !pts.length) throw new Error('usage: sea-points.mts <file.topo> lon,lat,land|sea[,label] ...');
const reg = new Region('sea', new Uint8Array(readFileSync(file)), true);
if (!reg.meta.vec.sea) throw new Error(`${reg.meta.id}: this file does not carry its own coastline`);
const sc = reg.meta.vec.scale;

/** even-odd over all rings of area i */
function inArea(A: ReturnType<Region['chunk']>['areas'], i: number, x: number, y: number): boolean {
  let inside = false;
  for (let rr = A.featRings[i]; rr < A.featRings[i + 1]; rr++) {
    const a = A.ringOffsets[rr], b = A.ringOffsets[rr + 1];
    for (let k = a, j = b - 1; k < b; j = k++) {
      const xk = A.coords[2 * k], yk = A.coords[2 * k + 1], xj = A.coords[2 * j], yj = A.coords[2 * j + 1];
      if (yk > y !== yj > y && x < ((xj - xk) * (y - yk)) / (yj - yk) + xk) inside = !inside;
    }
  }
  return inside;
}

function atSea(lon: number, lat: number): boolean {
  const x = lon * sc, y = lat * sc;
  for (const ci of reg.chunksIn(lon, lat, lon, lat)) {
    const A = reg.chunk(ci).areas;
    for (let i = 0; i < A.n; i++) {
      if (A.cls[i] !== AC.SEA) continue;
      if (x < A.bbox[4 * i] || x > A.bbox[4 * i + 2] || y < A.bbox[4 * i + 1] || y > A.bbox[4 * i + 3]) continue;
      if (inArea(A, i, x, y)) return true;
    }
  }
  return false;
}

// share of the cell that is sea (shoelace over the sea pieces' rings, outer minus holes)
let sea = 0, pieces = 0;
reg.meta.vec.chunks.forEach((_, ci) => {
  const A = reg.chunk(ci).areas;
  for (let i = 0; i < A.n; i++) {
    if (A.cls[i] !== AC.SEA) continue;
    pieces++;
    for (let rr = A.featRings[i]; rr < A.featRings[i + 1]; rr++) {
      const a = A.ringOffsets[rr], b = A.ringOffsets[rr + 1];
      let s = 0;
      for (let k = a, j = b - 1; k < b; j = k++) s += (A.coords[2 * j] - A.coords[2 * k]) * (A.coords[2 * j + 1] + A.coords[2 * k + 1]);
      sea += (rr === A.featRings[i] ? 1 : -1) * Math.abs(s / 2);
    }
  }
});
const [w, s, e, n] = reg.meta.bounds;
console.log(`${reg.meta.id} ${reg.meta.name}: sea ${(sea / ((e - w) * (n - s) * sc * sc)).toFixed(3)} of the cell, ${pieces} pieces`);
let bad = 0;
for (const p of pts) {
  const [lon, lat, want, ...label] = p.split(',');
  const got = atSea(+lon, +lat) ? 'sea' : 'land';
  if (got !== want) bad++;
  console.log(`   ${got === want ? 'ok ' : 'BAD'} ${label.join(',') || `${lon},${lat}`}: ${got}`);
}
process.exit(bad ? 1 : 0);
