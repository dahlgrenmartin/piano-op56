"""Finds z-fighting before the GPU does: faces of two different parts that look the same way, lie in the same plane (< 0.12 mm apart) and overlap.
Samples every surface of the assembled piano and looks each sample's neighbourhood up in a k-d tree.  python tools/check_coplanar.py"""
import json, sys, numpy as np, os
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__)); from glb import load
M, J = load('.cache/geo/piano_raw.glb'), json.load(open('.cache/geo/piano.json', encoding='utf-8')); rng = np.random.default_rng(1); STEP = .0025
def rot(q): x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
P, N, I, F, TRI, names, nt = [], [], [], [], [], [], 0
for nm, insts in J['inst'].items():
    m = M[nm]; a, b, c = (m['p'][m['idx'][:, k]].astype(np.float64) for k in range(3))
    for i in insts:
        R = rot(i['q']) if 'q' in i else np.eye(3); s = np.array(i.get('s', [1, 1, 1])) * np.array(i.get('ls', [1, 1, 1])); t = np.array(i['p']) + (R @ np.array(i['l']) if 'l' in i else 0)
        A, B, D = ((v * s) @ R.T + t for v in (a, b, c)); n = np.cross(B - A, D - A); ar = np.linalg.norm(n, axis=1) / 2; ok = ar > 1e-9; k = np.minimum(rng.poisson(ar[ok] / STEP ** 2), 200000)
        f = np.repeat(np.flatnonzero(ok), k); u, v = rng.random((2, len(f), 1)); w = u + v > 1; u, v = np.where(w, 1 - u, u), np.where(w, 1 - v, v); P.append(A[f] + (B[f] - A[f]) * u + (D[f] - A[f]) * v); N.append(n[f] / (2 * ar[f, None])); I.append(np.full(len(f), len(names))); F.append(f + nt); TRI.append(np.stack([A, B, D], 1)); nt += len(A); names.append(nm)
P, N, I, F, TRI = map(np.concatenate, (P, N, I, F, TRI)); print(len(P), 'samples,', len(names), 'parts'); tree = cKDTree(P); d, j = tree.query(P, k=14, distance_upper_bound=STEP * 1.1, workers=-1); hits = {}
for c in range(1, 14):
    ok = j[:, c] < len(P); a = np.flatnonzero(ok); b = j[a, c]; e = P[b] - P[a]; same = (I[a] != I[b]) & ((N[a] * N[b]).sum(1) > .9995) & (np.abs((e * N[a]).sum(1)) < .00012)
    a, b = a[same], b[same]; t = TRI[F[b]]; e1, e2, w = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], P[a] - t[:, 0]; d11, d12, d22, w1, w2 = ((x * y).sum(1) for x, y in ((e1, e1), (e1, e2), (e2, e2), (w, e1), (w, e2)))
    q = d11 * d22 - d12 * d12 + 1e-30; u, v = (d22 * w1 - d12 * w2) / q, (d11 * w2 - d12 * w1) / q; same = (u > .002) & (v > .002) & (u + v < .998)      # really on top of the other face, not just beside it
    for x, y in zip(a[same], b[same]): hits.setdefault(tuple(sorted((names[I[x]], names[I[y]]))), []).append(x)
bad = 0
for (x, y), l in sorted(hits.items(), key=lambda kv: -len(set(kv[1]))):
    l = np.array(sorted(set(l))); n = np.round(N[l].mean(0), 2); area = len(l) * STEP ** 2 / 2 * 1e4
    if area < .3 or (x, y) == ('lidProp', 'lidPropCup'): continue      # the prop is posed at run time
    bad += 1; print(f'{x:18s} {y:18s} {area:8.2f} cm2  n={n}  at {np.round(np.median(P[l], 0) * 1000, 1)} mm')
print('coplanar pairs:', bad); sys.exit(1 if bad else 0)
