/**
 * The national catalogue of 1 x 1 degree cells (catalogue.json; docs/BUILD_BLUEPRINT.md 4 and 12.4).
 * Cells are aligned with the Copernicus GLO-30 tiles and named by their south-west corner like the DEM
 * tiles (S38E145 covers 38-37 S, 145-146 E). The app draws the cells that have been built, and the
 * outlines of the states that have been built.
 */
import data from './catalogue.json';
import { OUTLINES } from './outlines';

export interface StateInfo { code: string; name: string; prefix: string; hydro: string | null; built: boolean; credit?: string }
/** include: states that share the cell whatever their land, by the owner's decision (Lord Howe Island). */
export interface Cell { id: string; name: string; file: string; builtBy: string | null; land: Record<string, number>; include?: string[]; west: number; south: number }

interface CatalogueJson { states: StateInfo[]; cells: Omit<Cell, 'west' | 'south'>[]; sample: string; shareMinKm2: number }
const raw = data as unknown as CatalogueJson;

/** West and south edge of a cell from its id: S38E145 -> 145, -38. */
export function cellCorner(id: string): { west: number; south: number } {
  const m = /^([NS])(\d\d)([EW])(\d\d\d)$/.exec(id);
  if (!m) throw new Error(`not a cell id: ${id}`);
  return { south: (m[1] === 'S' ? -1 : 1) * Number(m[2]), west: (m[3] === 'W' ? -1 : 1) * Number(m[4]) };
}

export const STATES: StateInfo[] = raw.states;
export const CELLS: Cell[] = raw.cells.map((c) => ({ ...c, ...cellCorner(c.id) }));
/** The cells that have been built: the grid on the globe and the "not loaded yet" sheet. */
export const BUILT_CELLS: Cell[] = CELLS.filter((c) => c.builtBy);
export const BUILT_STATES: StateInfo[] = STATES.filter((s) => s.built);
export const SAMPLE_REGION: string = raw.sample;
export const SHARE_MIN_KM2: number = raw.shareMinKm2;

export function cellBounds(c: { west: number; south: number }): [number, number, number, number] {
  return [c.west, c.south, c.west + 1, c.south + 1];
}

/** The built cell that holds a point, if any. */
export function builtCellAt(lon: number, lat: number): Cell | undefined {
  return BUILT_CELLS.find((c) => lon >= c.west && lon < c.west + 1 && lat >= c.south && lat < c.south + 1);
}

/** "Victoria"; "Victoria and New South Wales"; "Victoria, New South Wales and Queensland". */
export function builtStatesText(): string {
  const names = BUILT_STATES.map((s) => s.name);
  return names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}` : (names[0] ?? 'Australia');
}

/** Outline rings of the built states, for the globe highlight. */
export function builtOutlines(): [number, number][][] {
  return BUILT_STATES.flatMap((s) => OUTLINES[s.code] ?? []);
}
