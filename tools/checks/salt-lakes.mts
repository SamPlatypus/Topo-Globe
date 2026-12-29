// usage: npx tsx tools/checks/salt-lakes.mts <file.topo> ...
// Loads the files together, as the app would. For each: the salt lakes and salt pans its header lists
// (ChunkRef.salt) and how many are named; each named piece with the display zoom its label shows from and
// where, or why it has none (the pieces of one lake share a label, on the biggest; tiny ones get none). Then,
// with the app's own tile code, the zoom-14 tile at each label point must carry that one label, marked salt,
// and draw the water body marked salt (for an unlabelled piece, the tile at the middle of its bounding box
// must draw it marked salt). The same for the lakes and river areas that are mainly dry (ChunkRef.dry), in a
// file that lists any; a river area has no label, and is looked for at a point of its bank. Exits 1 on a BAD.
import { readFileSync } from 'node:fs';
import { VectorTile } from '@mapbox/vector-tile';
import { PbfReader as Pbf } from 'pbf';
import { Region } from '../../src/worker/region.ts';
import { World, vectorTile, lakeLabel, LABEL_MAX_Z } from '../../src/worker/tiles.ts';
import { AC } from '../../src/shared/vectorcodec.ts';

const files = process.argv.slice(2);
if (!files.length) throw new Error('usage: salt-lakes.mts <file.topo> ...');
const Z = 14;
const tileX = (lon: number) => Math.floor(((lon + 180) / 360) * 2 ** Z);
const tileY = (lat: number) => {
  const r = (lat * Math.PI) / 180;
  return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * 2 ** Z);
};
let bad = 0;
const world = new World();
world.regions = files.map((file) => new Region(file, new Uint8Array(readFileSync(file)), true));
const MARKS = [['salt', 'salt lakes and pans'], ['dry', 'mainly dry lakes and river areas']] as const;
for (const reg of world.regions) for (const [mark, what] of MARKS) {
  if (mark === 'dry' && !reg.meta.vec.chunks.some((c) => c.dry)) continue;
  const names = reg.nameTable();
  const sc = reg.meta.vec.scale;
  const tiles = new Map<string, VectorTile | null>();
  const tileAt = (lon: number, lat: number) => {
    const x = tileX(lon), y = tileY(lat), k = `${x}/${y}`;
    if (!tiles.has(k)) {
      const b = vectorTile(world, Z, x, y);
      tiles.set(k, b.length ? new VectorTile(new Pbf(b)) : null);
    }
    return tiles.get(k);
  };
  const feats = (vt: VectorTile | null | undefined, layer: string) => {
    const l = vt?.layers[layer];
    return l ? Array.from({ length: l.length }, (_, i) => l.feature(i).properties) : [];
  };
  let listed = 0, rivers = 0, named = 0, labelled = 0, badHere = 0;
  const lines: string[] = [];
  reg.meta.vec.chunks.forEach((c, ci) => {
    const A = reg.chunk(ci).areas;
    for (const i of c[mark] ?? []) {
      listed++;
      const nm = A.name[i] >= 0 ? names[A.name[i]] : '';
      const river = A.cls[i] === AC.RIVER;
      if (river) rivers++;
      if (nm) named++;
      const lab = nm && !river ? lakeLabel(world, reg, ci, A, i, LABEL_MAX_Z) : null;
      const bank = 2 * A.ringOffsets[A.featRings[i]];   // the first point of its outer ring
      const [lon, lat] = lab ? [lab.lon!, lab.lat!] : river ? [A.coords[bank] / sc, A.coords[bank + 1] / sc]
        : [(A.bbox[4 * i] + A.bbox[4 * i + 2]) / 2 / sc, (A.bbox[4 * i + 1] + A.bbox[4 * i + 3]) / 2 / sc];
      const vt = tileAt(lon, lat);
      const drawn = feats(vt, 'water_areas').some((p) => p[mark] === true && p.cls === A.cls[i] && (p.name ?? '') === nm);
      const problems: string[] = [];
      if (!drawn) problems.push(`not drawn marked ${mark}`);
      if (nm && lab) {
        labelled++;
        const l = feats(vt, 'water_labels').filter((p) => p.name === nm);
        if (l.length !== 1) problems.push(`${l.length} labels in its tile`);
        else if (l[0][mark] !== true || l[0].lz !== lab.lz) problems.push(`label ${mark}=${l[0][mark]} lz=${l[0].lz}`);
      }
      if (problems.length) { bad++; badHere++; }
      if (nm || problems.length) {
        const where = `${lon.toFixed(5)},${lat.toFixed(5)}`;
        lines.push(`   ${problems.length ? 'BAD' : 'ok '} ${nm || '(no name)'}: ${lab ? `labelled from zoom ${lab.lz} at ${where}` : `no label of its own (${river ? 'a river area' : nm ? 'shares one with a bigger piece, or too small' : 'no name'}), at ${where}`}${problems.length ? ' - ' + problems.join('; ') : ''}`);
      }
    }
  });
  console.log(`${reg.meta.id} ${reg.meta.name}: ${listed} ${what}${rivers ? ` (${rivers} river areas)` : ''}, ${named} named, ${labelled} labelled${badHere ? `, ${badHere} BAD` : ''}`);
  for (const l of lines) console.log(l);
}
process.exit(bad ? 1 : 0);
