"""Link bridging on real OSM data.

For each cell: how many separate walkable networks there are before and after prepare_vectors.bridge_links
adds the link ways (car-park aisles, driveways, sidewalks, crossings, pedestrian areas) that join them, and
how much link line that keeps. Counts the track/path networks of 200 m or more that stay cut off from the
main network, which is what leaves a trailhead unreachable. Then the short cuts that
prepare_vectors.shortcut_links keeps on top (links whose ends are otherwise over 1 km further apart on foot).

usage: python3 tools/checks/osm_links.py <extract.osm.pbf> CELL ...   (cells like S38E145)
"""
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'pipeline'))
from prepare_vectors import F_NOFOOT, F_PRIVATE, bridge_links, load_osm, m_per_deg, shortcut_links  # noqa: E402


def report(ways, lat0, tag):
    kx, ky = m_per_deg(lat0)
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    walk = [(a, r) for a, r in ways if not a[1] & (F_NOFOOT | F_PRIVATE)]
    for _, r in walk:
        for k in range(1, len(r)):
            ra, rb = find(r[k - 1][0]), find(r[k][0])
            if ra != rb:
                parent[ra] = rb
    tot, paths = defaultdict(float), defaultdict(float)
    for a, r in walk:
        L = sum(math.hypot((r[k][1] - r[k - 1][1]) * kx, (r[k][2] - r[k - 1][2]) * ky) for k in range(1, len(r)))
        c = find(r[0][0])
        tot[c] += L
        if a[0] >= 7:  # tracks, paths, footways, cycleways, bridleways, steps
            paths[c] += L
    main = max(tot, key=tot.get)
    iso = [length for c, length in paths.items() if c != main and length >= 200]
    print(f'  {tag}: {len(tot)} networks; track/path networks >= 200 m not joined to the main one: {len(iso)} ({sum(iso) / 1000:.1f} km)')


if len(sys.argv) < 3:
    sys.exit(__doc__)
for cell in sys.argv[2:]:
    m = re.fullmatch(r'S(\d\d)E(\d\d\d)', cell)
    if not m:
        sys.exit(f'not a cell name: {cell} (expected e.g. S38E145)')
    S, W = -int(m[1]), int(m[2])
    E, N = W + 1, S + 1
    ways, _pois, links, _coast = load_osm(sys.argv[1], W, S, E, N)
    lat0 = (S + N) / 2
    br = bridge_links(ways, links, lat0)
    kx, ky = m_per_deg(lat0)

    def km(runs):
        return sum(math.hypot((r[k][1] - r[k - 1][1]) * kx, (r[k][2] - r[k - 1][2]) * ky) for _, r in runs for k in range(1, len(r))) / 1000

    pts = sum(len(r) for _, r in br)
    print(f'{cell}: {len(ways)} way pieces, {len(links)} link pieces -> {len(br)} kept, {km(br):.1f} km, {pts} points')
    report(ways, lat0, 'before')
    report(ways + br, lat0, 'after ')
    sc = shortcut_links(ways + br, links, lat0)
    print(f'  short cuts: {len(sc)} more pieces, {km(sc):.1f} km')
