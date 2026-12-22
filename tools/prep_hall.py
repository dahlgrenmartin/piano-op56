"""
Bakes -> runtime-ready raw buffers for tools/build-assets.mjs.      python tools/prep_hall.py
Merges the hall into one lower and one upper mesh per bay (geometry shared by all eight, light their own), one mesh per piece of dressing, denoises the
baked light along the surface, grows it into vertices that are buried in a neighbour, and encodes it (x / M) ^ (1 / 4).
"""
import numpy as np, json, math, os
from scipy.sparse import coo_matrix
from scipy.ndimage import gaussian_filter
G = '.cache/geo/'; Z = np.load(G + 'hall_geo.npz'); LG = dict(np.load(G + 'light_golden.npz')); LE = dict(np.load(G + 'light_evening.npz')) if os.path.exists(G + 'light_evening.npz') else None; PL = json.load(open('tools/hall_dressing.json')); NB = 8
MID = dict(stone=0, column=1, wall=2, gilt=3, nero=4, rosso=5, bronze=6, frieze=7, relief=8, strip=9, spandrel=10, coffer=11, ext=12, extfloor=13, body=14, marble=14, darkbronze=15, linen=16, velvet=17, leather=18, black=19, wax=20, gilt_ch=21, gilt_co=22, gilt_cn=23, gilt_ca=24, gilt_va=25, velvet_ch=26, stucco=28)
ATLAS = ('frieze', 'relief', 'strip', 'spandrel'); FX = ('glass', 'crystal', 'bulb', 'flame'); geo = {}
for k in Z.files: n, f = k.rsplit('|', 1); geo.setdefault(n, {})[f] = Z[k]
# the lamps hidden on the great cornice were baked in white: their share of the afternoon and of the evening, their colour, and how much more the vault gets
# on the side that faces the sun, where floor and walls throw the light back up
COVE = ((LG, 2.6, (1., .97, .93), .42), (LE, 1.3, (1., .86, .70), .12)); SUNLIT = math.radians(241)
def lean(n, g):
    ob, m, k = n.split('|'); q = geo.get(f'{ob}.{m}')
    if q is None or not k.isdigit(): return 1.
    P = np.zeros((q['src'].max() + 1, 3), np.float32); P[q['src']] = q['p']; a = np.arctan2(P[:, 1], P[:, 0]) + int(k) * 2 * math.pi / NB + (math.pi / NB if ob in ('window', 'upper') else 0); return (1 + g * np.cos(a - SUNLIT) * np.clip(np.hypot(P[:, 0], P[:, 1]) / 7, 0, 1))[:, None]
if os.path.exists(G + 'light_cove.npz'):
    LC = np.load(G + 'light_cove.npz')
    for S, k, tint, g in COVE:
        for n in (LC.files if S is not None else []):
            if n[:3] == 'ao|': continue
            w = lean(n, g) if n.count('|') == 2 else 1.; S[n] = S[n].astype(np.float32) + LC[n].astype(np.float32) * k * (w if np.isscalar(w) else w[:len(LC[n])]) * np.array(tint, np.float32)
adj = {}
def smooth(name, L, it=3, lam=.62):
    """edge-aware diffusion over the welded surface; buried (black) vertices take the light of their neighbours. The consoles of the dome end two centimetres inside
    the wall, where the bake looks out into daylight: those vertices count as buried too"""
    g = geo[name]; L = np.nan_to_num(L.astype(np.float64))
    if name not in adj:
        ns = g['src'].max() + 1; P = np.zeros((ns, 3)); N = np.zeros((ns, 3)); P[g['src']] = g['p']; N[g['src']] = g['n']; T = g['src'][g['t']]; key = np.round(np.c_[P * 1500, N * 2.2]).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); nw = inv.max() + 1; e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); i, j = inv[e[:, 0]], inv[e[:, 1]]; q = i != j; i, j = i[q], j[q]
        Nw = np.zeros((nw, 3)); np.add.at(Nw, inv, N); Nw /= np.maximum(np.linalg.norm(Nw, axis=1, keepdims=True), 1e-9); w = np.exp(-(1 - (Nw[i] * Nw[j]).sum(1)) * 7); A = coo_matrix((np.r_[w, w], (np.r_[i, j], np.r_[j, i])), shape=(nw, nw)).tocsr(); r_ = np.hypot(P[:, 0], P[:, 1]); adj[name] = inv, nw, A, (r_ > 9.757) & (P[:, 2] > 12.6) & (P[:, 2] < 13.5) & (name == 'dome.stucco')
    inv, nw, A, out = adj[name]; L = L[:len(inv)]; L[out[:len(L)]] = 0; c = np.maximum(np.bincount(inv, minlength=nw), 1); w = np.stack([np.bincount(inv, L[:, k], nw) / c for k in range(3)], 1); lum = w.mean(1); d = np.maximum(np.asarray(A.sum(1)).ravel(), 1e-6); hid = (lum < .06 * (A @ lum) / d) | (lum < .035 * np.median(lum[lum > 1e-4]) if (lum > 1e-4).any() else False)
    if hid.any():
        w[hid] = 0
        for _ in range(40):
            ok = (~hid).astype(float); s, m = A @ (w * ok[:, None]), A @ ok; f = hid & (m > 1e-6)
            if not f.any(): break
            w[f] = s[f] / m[f][:, None]; hid &= ~f
    hi = np.percentile(w.mean(1), 99.7) * 1.6; w *= np.minimum(1, hi / np.maximum(w.mean(1), 1e-6))[:, None]            # fireflies
    for _ in range(it): w = (1 - lam) * w + lam * (A @ w) / d[:, None]
    return w[inv]
def light(name, key, it=3): g = geo[name]; return [np.zeros((len(g['p']), 3), np.float32) if S is None or key not in S else smooth(name, S[key], it)[g['src']].astype(np.float32) for S in (LG, LE)]
def aux(name, m, ao): return np.c_[np.full(len(geo[name]['p']), MID[m]), np.clip(ao, 0, 1) * 255].round().astype(np.uint8)
def ao_of(name, key): g = geo[name]; a = LG.get(key); return np.ones(len(g['p'])) if a is None else np.clip(a.astype(np.float64)[g['src']], 0, 1)
def rot(P, a): c, s = math.cos(a), math.sin(a); return np.c_[P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c, P[:, 2]]
meshes, blobs, off = [], [], 0
def put(a):
    global off; b = np.ascontiguousarray(a).tobytes(); b += b'\0' * (-len(b) % 4); o = off; blobs.append(b); off += len(b); return [o, int(a.size)]
def merge(out, names, keys, off_a=None):
    """names: geometry names, keys: list of light keys per variant"""
    P, N, U, A, T, n0 = [], [], [], [], [], 0; LL = [([], []) for _ in keys]
    for i, nm in enumerate(names):
        g = geo[nm]; m = nm.split('.')[1].split('#')[0]; a = off_a[i] if off_a else 0; P.append(rot(g['p'], a)); N.append(rot(g['n'], a)); uv = g['uv'].copy()
        if m in ATLAS: uv = uv * 4                                                                    # keeps sixteen-bit precision inside the ornament atlas
        if nm == 'item:console.rosso': uv = g['p'][:, :2].copy()
        U.append(uv); A.append(aux(nm, m, ao_of(nm, keys[0][i].replace('L|', 'ao|', 1)))); T.append(g['t'] + n0); n0 += len(g['p'])
        for v, ks in enumerate(keys): g0, e0 = light(nm, ks[i][2:]); LL[v][0].append(g0); LL[v][1].append(e0)
    P, N, U, A, T = np.vstack(P), np.vstack(N), np.vstack(U), np.vstack(A), np.vstack(T); meshes.append(dict(name=out, p=P, n=N, uv=U, aux=A, idx=T, L=[(np.vstack(a), np.vstack(b)) for a, b in LL])); print(f'{out:22s} {len(P):7d} verts {len(T):7d} tris x{len(keys)}   golden {np.mean([l[0].mean() for l in meshes[-1]["L"]]):.3f} evening {np.mean([l[1].mean() for l in meshes[-1]["L"]]):.3f}', flush=True)
H = lambda *obs: [n for n in geo if ':' not in n and n.split('.')[0] in obs and n.split('.')[1].split('#')[0] not in FX]
half = math.pi / NB
for out, obs in (('bay', ('pier', 'window')), ('bayTop', ('upper', 'dome'))):
    ns = H(*obs); merge(out, ns, [[f"L|{n.split('.')[0]}|{n.split('.')[1]}|{k}" for n in ns] for k in range(NB)], [half if n.split('.')[0] in ('window', 'upper') else 0 for n in ns])
ns = H('ring'); merge('ring', ns, [[f"L|ring|{n.split('.')[1]}|0" for n in ns]])
items, seen = [], {}
for p in PL['items']:
    if p['mesh'] != 'bench': seen.setdefault(p['mesh'], []).append(p)                                # a stand-in that only casts its shadow in the baked light: the bench itself is modelled with the piano (tools/blender/bench.py)
for mesh, ps in seen.items():
    ns = [n for n in geo if n.startswith(f'item:{mesh}.') and n.split('.')[1] not in FX]
    if ns: merge(mesh, ns, [[f"L|item|{n.split('.')[1]}|{p['id']}" for n in ns] for p in ps])
    for v, p in enumerate(ps): items.append(dict(mesh=mesh, v=v, az=p['az'], r=p['r'], y=p.get('y', 0), z=p.get('z', 0), turn=p.get('turn', 0), scale=p.get('scale', 1), flip=p.get('flip', 1), mat=p.get('mat', ''), id=p['id']))
fx = {}
for n, g in geo.items():                                                                              # things that glow or are clear: no baked light
    m = n.split('.')[1]
    if m in FX: P = rot(g['p'], half if n.startswith('window') else 0); fx[n.replace('item:', '')] = 1; meshes.append(dict(name='fx:' + n.replace('item:', ''), p=P, n=rot(g['n'], half if n.startswith('window') else 0), uv=g['uv'], aux=np.zeros((len(P), 2), np.uint8), idx=g['t'], L=[]))
allG, allE = (np.concatenate([l[i].mean(1) for m in meshes for l in m['L']]) for i in (0, 1)); M = [float(np.percentile(allG, 99.95)), max(1e-3, float(np.percentile(allE, 99.95)))]; print('light ceiling', M)
enc = lambda x, m: np.clip(x / m, 0, 1) ** .25
floor = []
for S, m in zip((LG, LE), (None, None)):
    f = np.zeros((1024, 1024, 3), np.float32) if S is None else np.nan_to_num(S['floor'].astype(np.float32)); r = np.hypot(*np.meshgrid(np.linspace(-10.7, 10.7, 1024), np.linspace(-10.7, 10.7, 1024))); ok = (f.mean(2) > 1e-4).astype(np.float32); f = np.dstack([gaussian_filter(f[..., c] * ok, 2.4) for c in range(3)]) / np.maximum(gaussian_filter(ok, 2.4), 1e-3)[..., None]; f = (f[::2, ::2] + f[1::2, ::2] + f[::2, 1::2] + f[1::2, 1::2]) / 4; mx = float(np.percentile(f, 99.98)) or 1.; floor.append((f, mx)); print('floor', f.mean(), mx)
out = dict(meshes=[], items=items, lights=PL['lights'], maxL=M, floor=dict(n=512, R=10.7, max=[f[1] for f in floor], data=[put(np.dstack([enc(f, mx), np.ones(f.shape[:2])]).astype(np.float32)) for f, mx in floor]))
for m in meshes: out['meshes'].append(dict(name=m['name'], p=put(m['p'].astype(np.float32)), n=put(m['n'].astype(np.float32)), uv=put(m['uv'].astype(np.float32)), aux=put(m['aux']), idx=put(m['idx'].astype(np.uint32)), L=[[put(np.c_[enc(a, M[0]), np.zeros(len(a))].astype(np.float32)), put(np.c_[enc(b, M[1]), np.zeros(len(b))].astype(np.float32))] for a, b in m['L']]))
json.dump(out, open(G + 'hall_raw.json', 'w')); open(G + 'hall_raw.bin', 'wb').write(b''.join(blobs)); print('raw', round(off / 1048576), 'MB', len(meshes), 'meshes')
