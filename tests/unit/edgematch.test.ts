import { test } from 'node:test';
import assert from 'node:assert/strict';
import { boxOf, compareTerrain, edgePosts, matchRoads, matchWater, sideOf, unitMetres, type Chain, type Pt } from '../../pipeline/edgematch';

// a cell 146-147 E, 37-36 S and its east neighbour 147-148 E (grid units: 50000 per degree)
const A = boxOf([146, -37, 147, -36]);
const B = boxOf([147, -37, 148, -36]);
const E = 147 * 50000;
const LAT = -36.5;

test('neighbours are found by the edge they share', () => {
  assert.equal(sideOf(A, B), 'east');
  assert.equal(sideOf(B, A), 'west');
  assert.equal(sideOf(A, boxOf([146, -36, 147, -35])), 'north');
  assert.equal(sideOf(A, boxOf([146, -38, 147, -37])), 'south');
  assert.equal(sideOf(A, boxOf([147, -36, 148, -35])), null); // a corner is not an edge
  const { mx, my } = unitMetres(-37);
  assert.ok(Math.abs(mx - 1.778) < 0.01 && Math.abs(my - 2.219) < 0.01, `${mx} ${my}`);
});

test('a road that shares the crossing nodes with the neighbour is left alone', () => {
  // the way crosses between node a (in A) and node b (in B); each file keeps the first node outside
  const a: Pt = [E - 40, -1810000], b: Pt = [E + 30, -1810010];
  const ours: Chain[] = [{ c: 3, p: [[E - 500, -1810000], a, b] }];
  const theirs: Chain[] = [{ c: 3, p: [a, b, [E + 900, -1810050]] }];
  const before = JSON.stringify(ours);
  const r = matchRoads(ours, A, B, theirs, 'east', LAT);
  assert.equal(r.changed, 0);
  assert.deepEqual(r.ours.map((x) => x.how), ['built']);
  assert.deepEqual(r.theirsUnjoined, []);
  assert.equal(JSON.stringify(ours), before);
});

test('a road whose crossing moved takes the neighbour\'s two vertices, so the router joins them', () => {
  // OSM moved both nodes by about 9 m since the neighbour was built
  const a: Pt = [E - 40, -1810000], b: Pt = [E + 30, -1810010];
  const a2: Pt = [E - 41, -1810004], b2: Pt = [E + 29, -1810014];
  const ours: Chain[] = [{ c: 3, p: [[E - 500, -1810000], a2, b2] }, { c: 5, p: [[E + 60, -1820000], [E - 70, -1820000]] }];
  const theirs: Chain[] = [{ c: 3, p: [a, b, [E + 900, -1810050]] }];
  const r = matchRoads(ours, A, B, theirs, 'east', LAT);
  assert.equal(r.changed, 1);
  assert.deepEqual(ours[0].p, [[E - 500, -1810000], a2, a, b]);
  assert.equal(r.ours[0].how, 'matched');
  assert.ok(r.ours[0].movedM! > 5 && r.ours[0].movedM! < 15, String(r.ours[0].movedM));
  // the second road crosses where the neighbour has nothing: reported, not changed (its start end runs into B)
  assert.deepEqual(r.ours.slice(1).map((x) => x.how), ['unmatched']);
  assert.deepEqual(ours[1].p, [[E + 60, -1820000], [E - 70, -1820000]]);
  assert.deepEqual(r.theirsUnjoined, []);
});

test('a crossing too far from any of the neighbour\'s is reported, and the neighbour\'s lone way too', () => {
  const ours: Chain[] = [{ c: 3, p: [[E - 500, -1810000], [E - 40, -1810000], [E + 30, -1810000]] }];
  const theirs: Chain[] = [{ c: 3, p: [[E - 40, -1810100], [E + 30, -1810100], [E + 900, -1810100]] }]; // 100 units = 222 m away
  const r = matchRoads(ours, A, B, theirs, 'east', LAT);
  assert.equal(r.changed, 0);
  assert.deepEqual(r.ours.map((x) => x.how), ['unmatched']);
  assert.deepEqual(r.theirsUnjoined.map((x) => x.at), [[E - 40, -1810100]]);
});

test('water line ends on the edge: joined, moved within the tolerance, or reported', () => {
  const ours = [
    { p: [[E - 300, -1810000], [E, -1810000]] as Pt[] },   // meets the neighbour's end
    { p: [[E - 300, -1820000], [E, -1820001]] as Pt[] },   // one grid step (2.2 m) off: moved
    { p: [[E - 300, -1830000], [E, -1830010]] as Pt[] },   // 22 m off: reported
  ];
  const theirs = [
    { p: [[E, -1810000], [E + 300, -1810000]] as Pt[] },
    { p: [[E, -1820000], [E + 300, -1820000]] as Pt[] },
    { p: [[E, -1830000], [E + 300, -1830000]] as Pt[] },
    { p: [[E, -1840000], [E + 300, -1840000]] as Pt[] },   // nothing of ours there
  ];
  const r = matchWater(ours, A, theirs, 'east', LAT, 4);
  assert.deepEqual(r.ours.map((x) => x.how), ['built', 'matched', 'unmatched']);
  assert.equal(r.changed, 1);
  assert.deepEqual(ours[1].p[1], [E, -1820000]);
  assert.deepEqual(ours[2].p[1], [E, -1830010]);
  assert.deepEqual(r.theirsUnmatched.map((x) => x.at), [[E, -1830000], [E, -1840000]]);
});

test('pieces of water line lying along the edge connect, and are never moved', () => {
  // a confluence right on the edge (S38E145/S38E146, 23 Dec 2026): our stream reaches the edge one step from the
  // neighbour's, and a 1-step piece along the edge joins the two points
  const ours = [
    { p: [[E - 12, -1897772], [E, -1897760]] as Pt[] },
    { p: [[E, -1897760], [E, -1897759]] as Pt[] },
    { p: [[E, -1897763], [E, -1897760]] as Pt[] },
  ];
  const theirs = [
    { p: [[E, -1897759], [E + 16, -1897726]] as Pt[] },
    { p: [[E, -1897763], [E + 2, -1897771]] as Pt[] },
  ];
  const before = JSON.stringify(ours);
  const r = matchWater(ours, A, theirs, 'east', LAT, 4);
  assert.deepEqual(r.ours.map((x) => x.how), ['built']); // the only crossing; the pieces along the edge are not
  assert.equal(r.changed, 0);
  assert.deepEqual(r.theirsUnmatched, []);
  assert.equal(JSON.stringify(ours), before);
});

test('terrain: edge posts are read from the right row or column and compared within the tolerance', () => {
  const rows = 3, cols = 4;
  const g = (r: number, c: number) => r * 10 + c;
  assert.deepEqual([...edgePosts(g, rows, cols, 'east')], [3, 13, 23]);
  assert.deepEqual([...edgePosts(g, rows, cols, 'west')], [0, 10, 20]);
  assert.deepEqual([...edgePosts(g, rows, cols, 'north')], [0, 1, 2, 3]);
  assert.deepEqual([...edgePosts(g, rows, cols, 'south')], [20, 21, 22, 23]);
  const t = compareTerrain(Float64Array.from([100, 101, 102]), Float64Array.from([100.5, 101, 104]), 1.0);
  assert.deepEqual([t.posts, t.over, t.maxM, t.firstOver], [3, 1, 2, 2]);
});
