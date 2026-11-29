"""Every OSM way, with all its tags, that has a node within R metres of a point: what is really mapped there.
Use it to see whether a gap in a region file is in the data or in the pipeline.

usage: python3 tools/checks/osm_near.py <extract.osm.pbf> <lon> <lat> <R metres>
"""
import math
import sys

import osmium

if len(sys.argv) < 5:
    sys.exit(__doc__)
pbf, lon0, lat0, R = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
kx, ky = 111320 * math.cos(math.radians(lat0)), 110950
d = R / ky * 2


class Near(osmium.SimpleHandler):
    def way(self, w):
        hit = False
        pts = []
        for n in w.nodes:
            try:
                x, y = n.location.lon, n.location.lat
            except osmium.InvalidLocationError:
                return
            pts.append((n.ref, round(x, 6), round(y, 6)))
            if abs(y - lat0) < d and math.hypot((x - lon0) * kx, (y - lat0) * ky) <= R:
                hit = True
        if hit:
            near = [p for p in pts if math.hypot((p[1] - lon0) * kx, (p[2] - lat0) * ky) <= R]
            print(f'way {w.id} {dict(w.tags)} nodes={len(pts)} near: {near[:6]}')


Near().apply_file(pbf, locations=True, idx='flex_mem')
