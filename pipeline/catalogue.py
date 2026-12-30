"""The national catalogue of cells (src/shared/catalogue.json), for the pipeline and the workflows.

  python pipeline/catalogue.py ids all        every cell that has been built, in catalogue order
  python pipeline/catalogue.py ids VIC        the cells a state session built
  python pipeline/catalogue.py ids S38E145 S39E144
  python pipeline/catalogue.py neighbours S36E146 S36E147   published neighbours of the run, outside it
  python pipeline/catalogue.py file S38E145   the cell's file name
  python pipeline/catalogue.py check          the catalogue is consistent (also a unit test)
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'src', 'shared', 'catalogue.json')
ID_RE = re.compile(r'^([NS])(\d\d)([EW])(\d\d\d)$')


def load(path=PATH):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def bounds(cell_id):
    """(W, S, E, N) in whole degrees of a cell named by its south-west corner: S38E145 -> (145, -38, 146, -37)."""
    m = ID_RE.match(cell_id)
    if not m:
        raise ValueError(f'not a cell id: {cell_id!r}')
    lat = int(m.group(2)) * (-1 if m.group(1) == 'S' else 1)
    lon = int(m.group(4)) * (-1 if m.group(3) == 'W' else 1)
    return lon, lat, lon + 1, lat + 1


def cell(cell_id, cat=None):
    cat = cat or load()
    for c in cat['cells']:
        if c['id'] == cell_id:
            return c
    raise SystemExit(f'{cell_id} is not in the catalogue (src/shared/catalogue.json)')


def state(code, cat=None):
    cat = cat or load()
    for s in cat['states']:
        if s['code'] == code:
            return s
    raise SystemExit(f'state {code} is not in the catalogue')


def states_in(c, cat=None):
    """The states that share cell c: those with at least shareMinKm2 of land in it (the sliver rule, core 12.2),
    and those the cell names in 'include', whatever their land (the owner's exceptions, e.g. Lord Howe Island).
    The state that built the cell comes first, then the others in the order the cell lists them."""
    cat = cat or load()
    least = cat['shareMinKm2']
    include = c.get('include', [])
    codes = [code for code, km2 in c['land'].items() if km2 >= least or code in include]
    first = c.get('builtBy')
    return sorted(codes, key=lambda code: (code != first, codes.index(code)))


def hydro_sources(c, cat=None):
    """[(state, source id)] for every state that shares cell c and has a hydro adapter. One entry: that source
    covers the whole cell. Two or more: the cell is shared by built states, and each source is cut to its
    state's zone (core 12.2; the zones file pipeline/zones/<ID>.geojson)."""
    cat = cat or load()
    out = []
    for code in states_in(c, cat):
        src = state(code, cat).get('hydro')
        if src:
            out.append((code, src))
    return out


def ids(spec, cat=None):
    """Cell ids for a Regions run: 'all' (every built cell), a state code (the cells it built), or ids."""
    cat = cat or load()
    words = spec.split()
    if words == ['all']:
        return [c['id'] for c in cat['cells'] if c.get('builtBy')]
    codes = {s['code'] for s in cat['states']}
    if len(words) == 1 and words[0] in codes:
        return [c['id'] for c in cat['cells'] if c.get('builtBy') == words[0]]
    known = {c['id'] for c in cat['cells']}
    missing = [w for w in words if w not in known]
    if missing:
        raise SystemExit(f'not in the catalogue: {" ".join(missing)}')
    return words


def neighbours(run_ids, cat=None):
    """Files of the built cells that share an edge with a cell of this run and are not in it: the published
    neighbours a run fits its cells to (edge matching, core 11.3)."""
    cat = cat or load()
    run = set(run_ids)
    by_corner = {catalogue_corner(c['id']): c for c in cat['cells'] if c.get('builtBy')}
    out = []
    for rid in run_ids:
        w, s, _, _ = bounds(rid)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = by_corner.get((w + dx, s + dy))
            if c and c['id'] not in run and c['file'] not in out:
                out.append(c['file'])
    return out


def catalogue_corner(cell_id):
    w, s, _, _ = bounds(cell_id)
    return w, s


def problems(cat=None):
    """What is wrong with the catalogue, as a list of sentences (empty when it is consistent)."""
    cat = cat or load()
    out = []
    codes = [s['code'] for s in cat['states']]
    if len(set(codes)) != len(codes):
        out.append('a state is listed twice')
    prefixes = [s['prefix'] for s in cat['states']]
    try:
        from hydro import ADAPTERS
    except ImportError:  # shapely missing: the workflows' id lists need no adapters
        ADAPTERS = None
    for st in cat['states']:
        if st.get('hydro') and ADAPTERS is not None and st['hydro'] not in ADAPTERS:
            out.append(f"{st['code']}: hydro adapter {st['hydro']!r} is not in pipeline/hydro.py ADAPTERS")
        if st.get('built') and not st.get('hydro'):
            out.append(f"{st['code']}: built, but has no hydro adapter")
    if len(set(prefixes)) != len(prefixes):
        out.append('two states have the same file prefix')
    seen, files = set(), set()
    for c in cat['cells']:
        cid = c.get('id', '?')
        if not ID_RE.match(cid):
            out.append(f'{cid}: not a cell id')
            continue
        if cid in seen:
            out.append(f'{cid}: listed twice')
        seen.add(cid)
        if not c.get('name'):
            out.append(f'{cid}: no name')
        f = c.get('file', '')
        if not (f.endswith(f'_{cid}.topo') and f.split('_')[0] in prefixes):
            out.append(f'{cid}: file {f!r} is not <state prefix>_{cid}.topo')
        if f in files:
            out.append(f'{cid}: file {f} used twice')
        files.add(f)
        for code, km2 in c.get('land', {}).items():
            if code not in codes:
                out.append(f'{cid}: land of unknown state {code}')
            if not km2 > 0:
                out.append(f'{cid}: land of {code} is not positive')
        inc = c.get('include', [])
        if not isinstance(inc, list) or any(code not in c.get('land', {}) for code in inc):
            out.append(f'{cid}: include must list states that have land in the cell')
        own = c.get('heights')
        if own and not os.path.exists(os.path.join(ROOT, 'pipeline', f'heights_{own}.py')):
            out.append(f'{cid}: heights from {own!r}, but there is no pipeline/heights_{own}.py')
        b = c.get('builtBy')
        if b is not None:
            if b not in codes:
                out.append(f'{cid}: built by unknown state {b}')
            elif not state(b, cat).get('hydro'):
                out.append(f'{cid}: built by {b}, which has no hydro adapter')
            elif b not in states_in(c, cat):
                out.append(f'{cid}: built by {b}, which holds less than {cat["shareMinKm2"]} km2 of it '
                           f'and is not in its include list')
    if cat.get('sample') not in seen:
        out.append('the sample cell is not in the catalogue')
    return out


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == 'ids':
        print(' '.join(ids(' '.join(sys.argv[2:]))))
    elif len(sys.argv) >= 3 and sys.argv[1] == 'neighbours':
        print(' '.join(neighbours(ids(' '.join(sys.argv[2:])))))
    elif len(sys.argv) >= 3 and sys.argv[1] == 'file':
        print(cell(sys.argv[2])['file'])
    elif sys.argv[1:] == ['check']:
        bad = problems()
        for b in bad:
            print(b)
        sys.exit(1 if bad else 0)
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
