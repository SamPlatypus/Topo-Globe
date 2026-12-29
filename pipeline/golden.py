#!/usr/bin/env python3
"""The golden test: Victorian cells built from saved inputs must come out byte-identical (core 10, rule 3 of 9.4).

  python pipeline/golden.py            fetch the saved inputs (once), rebuild every golden cell, compare
  python pipeline/golden.py --update   write the new hashes to pipeline/golden.json: only with the owner's
                                       approval of a change to what Victoria's files hold

The inputs (an OSM cut and the raw Vicmap layers per cell) are a release asset, not in git: pipeline/golden.json
names the release, the file and its SHA-256. Each cell's <ID>_vectors.json is rebuilt with the same command the
build uses (build_region.vectors_cmd) and its SHA-256 compared with the one in golden.json. A change to shared
code (the core pipeline, the hydro brick, a codec) must leave every hash unchanged, unless the owner agreed to
the change in Victoria's files that it makes.
"""
import argparse, concurrent.futures, hashlib, json, os, subprocess, sys, tarfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import build_region  # noqa: E402
import catalogue  # noqa: E402

SPEC = os.path.join(HERE, 'golden.json')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for block in iter(lambda: fh.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def fetch_inputs(spec, work):
    """Download and unpack the saved inputs into work/ unless they are there. Returns the inputs folder."""
    inp = spec['inputs']
    folder = os.path.join(work, inp['folder'])
    if os.path.isdir(folder):
        return folder
    os.makedirs(work, exist_ok=True)
    archive = os.path.join(work, inp['asset'])
    if not (os.path.exists(archive) and sha256(archive) == inp['sha256']):
        repo = os.environ.get('GITHUB_REPOSITORY', spec['repo'])
        url = f'https://github.com/{repo}/releases/download/{inp["release"]}/{inp["asset"]}'
        print(f'Downloading {url}', file=sys.stderr, flush=True)
        req = urllib.request.Request(url, headers={'User-Agent': 'topo-globe-golden-test'})
        for i in range(4):
            try:
                with urllib.request.urlopen(req, timeout=300) as r, open(archive, 'wb') as fh:
                    while True:
                        block = r.read(1 << 20)
                        if not block:
                            break
                        fh.write(block)
                break
            except OSError as e:
                if i == 3:
                    raise
                print(f'  retry in {2 ** (i + 1)}s after {e}', file=sys.stderr)
                time.sleep(2 ** (i + 1))
        got = sha256(archive)
        if got != inp['sha256']:
            raise SystemExit(f'{inp["asset"]}: SHA-256 {got}, expected {inp["sha256"]}')
    with tarfile.open(archive) as tf:
        tf.extractall(work, filter='data')
    return folder


def build(folder, out_dir, cell_id):
    """Rebuild one golden cell's vectors JSON: (cell id, sha256, bytes, seconds, counts, log)."""
    bbox = catalogue.bounds(cell_id)
    cin = os.path.join(folder, 'cells', cell_id)
    out = os.path.join(out_dir, f'{cell_id}_vectors.json')
    cmd = build_region.vectors_cmd(os.path.join(cin, f'{cell_id}.osm.pbf'), [('vicmap', os.path.join(cin, f'{cell_id}_'))],
                                   bbox, out)
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f'{cell_id}: prepare_vectors.py failed\n{p.stderr[-3000:]}')
    with open(out) as fh:
        v = json.load(fh)
    counts = {k: len(v[k]) for k in ('roads', 'waterLines', 'waterAreas', 'pois')}
    return cell_id, sha256(out), os.path.getsize(out), time.time() - t0, counts, p.stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default=os.path.join(ROOT, 'work', 'golden'))
    ap.add_argument('--inputs', help='an unpacked inputs folder to use instead of the release asset')
    ap.add_argument('--cells', nargs='*', help='only these cells')
    ap.add_argument('--update', action='store_true', help='write the new hashes to golden.json (owner-approved changes only)')
    a = ap.parse_args()
    with open(SPEC) as fh:
        spec = json.load(fh)
    folder = a.inputs or fetch_inputs(spec, a.work)
    out_dir = os.path.join(a.work, 'out')
    os.makedirs(out_dir, exist_ok=True)
    cells = a.cells or list(spec['cells'])
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(cells), os.cpu_count() or 2)) as ex:
        results = list(ex.map(lambda c: build(folder, out_dir, c), cells))
    changed = 0
    print(f'{"cell":8} {"result":9} {"bytes":>10} {"roads":>7} {"lines":>6} {"areas":>6} {"points":>6} {"time":>5}')
    for cell_id, digest, size, secs, n, _ in results:
        want = spec['cells'][cell_id]
        same = digest == want['sha256']
        changed += not same
        print(f'{cell_id:8} {"identical" if same else "CHANGED":9} {size:>10,} {n["roads"]:>7,} {n["waterLines"]:>6,} '
              f'{n["waterAreas"]:>6,} {n["pois"]:>6,} {secs:>4.0f}s')
        if not same:
            print(f'         expected {want["sha256"]} ({want["bytes"]:,} bytes)\n         got      {digest}')
    if a.update:
        for cell_id, digest, size, _, n, _ in results:
            spec['cells'][cell_id].update({'sha256': digest, 'bytes': size, 'counts': n})
        with open(SPEC, 'w') as fh:
            json.dump(spec, fh, indent=2, ensure_ascii=False)
            fh.write('\n')
        print(f'golden.json updated for {len(results)} cells')
        return
    if changed:
        print(f'\nGOLDEN TEST FAILED: {changed} of {len(results)} cells changed. A change to shared code must leave '
              f"Victoria's files identical, unless the owner agreed to the change (then run with --update).")
        sys.exit(1)
    print(f'\nGolden test passed: {len(results)} of {len(results)} cells identical.')


if __name__ == '__main__':
    main()
