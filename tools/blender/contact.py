"""Finds parts that hang in the air. Every part of the piano must be fastened to its neighbour, and through its neighbours to the outer rim, so this builds the
graph of who touches whom (surfaces within TOL, or one inside the other) and lists every group that is not connected to the rim, with the distance to what is nearest.
The bench stands beside it: it is joined to the rest by the floor.

  blender -b --factory-startup -P tools/blender/contact.py                     the assembled piano as modelled, lid closed
  blender -b --factory-startup -P tools/blender/contact.py -- pose.json        as the application poses it: {part: [16 numbers per copy, column by column]}"""
import bpy, sys, os, json, random, numpy as np
from collections import defaultdict
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); TOL = .0006; NEAR = .040; random.seed(1); rng = np.random.default_rng(1)
arg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; bpy.ops.wm.open_mainfile(filepath=f'{ROOT}/.cache/geo/piano.blend'); J = json.load(open(f'{ROOT}/.cache/geo/piano.json', encoding='utf-8')); pose = json.load(open(arg[0], encoding='utf-8')) if arg else None

T = {}
for nm in J['parts']:
    me = bpy.data.objects[nm].data; me.calc_loop_triangles(); n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(np.float64); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); k = rng.choice(len(t), 500, p=ar / ar.sum()); u, w = rng.random((2, 500, 1)); f = u + w > 1; u, w = np.where(f, 1 - u, u), np.where(f, 1 - w, w)
    S = np.vstack([v[rng.permutation(n)[:900]], a[k] + (b[k] - a[k]) * u + (c[k] - a[k]) * w]); T[nm] = (BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True), S, v.min(0), v.max(0))

inst = []
for nm, L in J['inst'].items():
    for k, i in enumerate(L):
        if pose: M = Matrix(np.array(pose[nm][k * 16:k * 16 + 16]).reshape(4, 4).T.tolist())
        else:
            q = i.get('q'); q = Quaternion((q[3], q[0], q[1], q[2])) if q else Quaternion(); s = np.array(i.get('s', [1, 1, 1])) * np.array(i.get('ls', [1, 1, 1])); M = Matrix.LocRotScale(Vector(i['p']) + (q @ Vector(i['l']) if 'l' in i else Vector()), q, Vector(s.tolist()))
        A = np.array(M); _, _, lo, hi = T[nm]; C = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ A.T; inst.append((nm, k, A, np.linalg.inv(A), C[:, :3].min(0), C[:, :3].max(0), float(np.linalg.norm(A[:3, 0]))))
N = len(inst); LO, HI = np.array([i[4] for i in inst]), np.array([i[5] for i in inst]); print('PARTS', N)

def gap(i, j, lim):
    """smallest distance from the samples of i to the surface of j, 0 when a sample lies inside j"""
    nm, _, A, _, _, _, _ = inst[i]; bt, _, lo, hi = T[inst[j][0]]; B, s = inst[j][3], inst[j][6]; P = T[nm][1] @ A[:3, :3].T + A[:3, 3]; P = P @ B[:3, :3].T + B[:3, 3]; e = lim / s; P = P[((P > lo - e) & (P < hi + e)).all(1)]; best = lim
    for p in P.tolist():
        h = bt.find_nearest(p)
        if h[0] is None: continue
        d = h[3] * s
        if d < best or (Vector(p) - h[0]).dot(h[1]) < 0:
            if d < TOL or ((Vector(p) - h[0]).dot(h[1]) < 0 and bt.ray_cast(Vector(p), h[1])[0] is not None and (bt.ray_cast(Vector(p), h[1])[1]).dot(h[1]) > 0): return 0.
            best = min(best, d)
    return best
up = list(range(N))
def root(a):
    while up[a] != a: up[a] = up[up[a]]; a = up[a]
    return a
order = np.argsort(LO[:, 0]); X = LO[order, 0]; pairs = 0
for a in range(N):
    i = order[a]; b = np.searchsorted(X, HI[i, 0] + TOL, 'right'); c = order[a + 1:b]; c = c[((LO[c] <= HI[i] + TOL) & (HI[c] >= LO[i] - TOL)).all(1)]
    for j in c:
        if root(i) == root(j): continue
        pairs += 1
        if gap(i, j, .002) == 0. or gap(j, i, .002) == 0.: up[root(i)] = root(j)
low = np.flatnonzero(LO[:, 2] < TOL)
for i in low[1:]: up[root(i)] = root(low[0])
G = defaultdict(list); [G[root(i)].append(i) for i in range(N)]; home = root(next(i for i in range(N) if inst[i][0] == 'rimOuter')); print('tested', pairs, 'pairs,', len(G), 'separate groups'); bad = 0
for r, L in sorted(G.items(), key=lambda kv: -len(kv[1])):
    if r == home: continue
    bad += 1; S = set(L); best = (NEAR, '')
    for i in L[:12]:
        for j in np.flatnonzero(((LO <= HI[i] + NEAR) & (HI >= LO[i] - NEAR)).all(1)):
            if j not in S:
                d = min(gap(i, j, best[0]), gap(j, i, best[0]))
                if d < best[0]: best = (d, f'{inst[j][0]}[{inst[j][1]}]')
    c = defaultdict(int)
    for i in L: c[inst[i][0]] += 1
    print(f"LOOSE {len(L):4d}  {', '.join(f'{k} x{v}' if v > 1 else k for k, v in sorted(c.items(), key=lambda q: -q[1])[:7])}  [{inst[L[0]][1]}]  at {np.round((LO[L].min(0) + HI[L].max(0)) / 2 * 1000).astype(int).tolist()} mm  nearest: " + (f'{best[1]} {best[0] * 1000:.1f} mm' if best[1] else f'nothing within {NEAR * 1000:.0f} mm'))
print('loose groups:', bad)
