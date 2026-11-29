// A check's spec is JSON, given inline ('{"files": [...]}') or as the path of a .json file.
import { readFileSync } from 'node:fs';

export function readSpec(arg) {
  if (!arg) throw new Error('give the spec as JSON, inline or as the path of a .json file');
  return JSON.parse(arg.trim().startsWith('{') ? arg : readFileSync(arg, 'utf8'));
}
