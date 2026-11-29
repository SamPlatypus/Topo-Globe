"""Edge joins straight from OSM, before any region file is built.

Builds the road graph of each given cell the way the pipeline does (prepare_vectors.build_graph), then, for
every pair of neighbouring cells, counts the boundary crossings whose chain shares no vertex with the
neighbour's chains. The router joins region files by exact shared vertices, so every crossing should join.
--old also runs the edge rule from before the fix (no bbox), for comparison.

usage: python3 tools/checks/osm_edge_joins.py <extract.osm.pbf> CELL CELL ... [--old]   (cells like S38E142)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'pipeline'))
import osmium  # noqa: E402
from prepare_vectors import COORD_SCALE, build_graph, classify_way, cut_runs  # noqa: E402


def cell_box(cell):
    """'S38E142' -> (W, S, E, N) = (142, -38, 143, -37): the 1° cell whose south-west corner is 38°S 142°E."""
    m = re.fullmatch(r'S(\d\d)E(\d\d\d)', cell)
    if not m:
        sys.exit(f'not a cell name: {cell} (expected e.g. S38E142)')
    s, w = -int(m[1]), int(m[2])
    return (w, s, w + 1, s + 1)


args = [a for a in sys.argv[1:] if not a.startswith('--')]
if len(args) < 3:
    sys.exit(__doc__)
pbf, cells = args[0], args[1:]
CELLS = {c: cell_box(c) for c in cells}
PAIRS = [(a, b) for i, a in enumerate(cells) for b in cells[i + 1:]
         if abs(CELLS[a][0] - CELLS[b][0]) + abs(CELLS[a][1] - CELLS[b][1]) == 1]
if not PAIRS:
    sys.exit('none of the given cells are neighbours')
W0 = min(b[0] for b in CELLS.values()) - 0.1
S0 = min(b[1] for b in CELLS.values()) - 0.1
E0 = max(b[2] for b in CELLS.values()) + 0.1
N0 = max(b[3] for b in CELLS.values()) + 0.1

raw = []
fp = osmium.FileProcessor(pbf).with_locations().with_filter(osmium.filter.KeyFilter('highway'))
for o in fp:
    if not o.is_way():
        continue
    c = classify_way(o.tags)
    if c is None:
        continue
    try:
        nodes = [(n.ref, n.location.lon, n.location.lat) for n in o.nodes]
    except osmium.InvalidLocationError:
        continue
    if any(W0 <= x <= E0 and S0 <= y <= N0 for _, x, y in nodes):
        raw.append((c, nodes))
print('ways in the study area:', len(raw))


def build(cell, fixed):
    W, S, E, N = CELLS[cell]
    ways = [(c, run) for c, nodes in raw for run in cut_runs(nodes, W, S, E, N)]
    _, chains = build_graph(ways, (S + N) / 2, (W, S, E, N) if fixed else None)
    return chains


def check(a, b, ca, cb):
    """Crossings from a's chains that stick out into b's cell, and how many share no vertex with b."""
    sc = COORD_SCALE
    vb = set(p for ch in cb for p in ch['p'])
    W, S, E, N = (v * sc for v in CELLS[a])
    bW, bS, bE, bN = (v * sc for v in CELLS[b])
    total = fails = 0
    for ch in ca:
        for x, y in (ch['p'][0], ch['p'][-1]):
            if (W <= x <= E and S <= y <= N) or not (bW <= x <= bE and bS <= y <= bN):
                continue
            total += 1
            if not any(p in vb for p in ch['p']):
                fails += 1
    return total, fails


for fixed in ((False, True) if '--old' in sys.argv else (True,)):
    built = {c: build(c, fixed) for c in CELLS}
    for a, b in PAIRS:
        t1, f1 = check(a, b, built[a], built[b])
        t2, f2 = check(b, a, built[b], built[a])
        print(f"{'now' if fixed else 'old'} {a}<->{b}: {t1}+{t2} crossings, not joined {f1}+{f2}")
