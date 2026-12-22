"""Bakes -> runtime-ready raw buffers: fills occluded vertices, denoises along the surface, encodes light."""
import numpy as np, json, os, cv2, glob
from scipy.sparse import coo_matrix, diags
from scipy.ndimage import gaussian_filter
B = '.cache/bake/'; OUT = 'public/assets'; meta = dict(meshes=[]); blobs = []; off = 0; KS = 4.0      # KS: how much stronger the real-time shaft is than the baked lamp
def put(a):
    global off; b = np.ascontiguousarray(a).tobytes(); b += b'\0' * (-len(b) % 4); o = off; blobs.append(b); off += len(b); return [o, int(a.size)]
MAXL = dict(day=0., sun=0., night=0.); store = {}
for f in sorted(glob.glob(B + 'm_*.npz')):
    n = os.path.basename(f)[2:-4]
    if n == 'window': continue
    m = np.load(f); P, N, T = m['p'], m['n'], m['t']; nv = len(P)
    # welded adjacency (positions + similar normal) so smoothing crosses uv/patch seams but never hard edges
    key = np.round(np.c_[P * 2000, N * 3]).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); R_ = np.hypot(P[:, 0], P[:, 1]); out_ = (N[:, 0] * P[:, 0] + N[:, 1] * P[:, 1]) / np.maximum(R_, 1e-3); dl = np.load(f'{B}v_{n}_day.npy').mean(1)
    # vertices on back faces outside the room saw the open sky: never let that light creep round an edge
    reveal = (R_ > 11.41) & (P[:, 2] > 1.1) & (P[:, 2] < 5.3) & (out_ < .35); leak = ((R_ > 11.395) & (dl > .8) & ~reveal) | ((out_ > .3) & (R_ > 8.1) & (P[:, 2] > 7.7) & (P[:, 2] < 9.2)) | ((n == 'plaster') & (P[:, 2] < 7.15) & (dl > .9)) | ((R_ > 1.6) & (P[:, 2] > 17.6) & (out_ > .2))
    if n in ('bronze',): leak[:] = False
    nw = inv.max() + 1; e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); i, j = inv[e[:, 0]], inv[e[:, 1]]
    A = coo_matrix((np.ones(len(i) * 2), (np.r_[i, j], np.r_[j, i])), shape=(nw, nw)).tocsr(); A.data[:] = 1; cnt = np.bincount(inv, minlength=nw); L = {}
    for tag in ('day', 'sun', 'night'):
        v = np.load(f'{B}v_{n}_{tag}.npy').astype(np.float64); v = np.nan_to_num(v); w = np.stack([np.bincount(inv, v[:, c], nw) / cnt for c in range(3)], 1); lum = w.mean(1); d = np.maximum(A @ np.ones(nw), 1); nb = (A @ lum) / d; hid = (lum < .10 * nb) | (np.bincount(inv, leak, nw) > 0); w[hid] = 0
        for _ in range(60):                               # grow light into hidden vertices
            ok = (~hid).astype(float); s = A @ (w * ok[:, None]); c = A @ ok; g = hid & (c > 0); w[g] = s[g] / c[g][:, None]; hid = hid & ~g
            if not g.any(): break
        if tag == 'day' and n not in ('bronze',): w = np.minimum(w, 1.5 + .25 * np.maximum(w - 1.5, 0))
        for _ in range(2): w = .5 * w + .5 * (A @ w) / d[:, None]
        L[tag] = w[inv]; MAXL[tag] = max(MAXL[tag], float(np.percentile(w, 99.9)))
    store[n] = (P, N, T, m['uv'], L); print(n, nv, {k: round(float(v.mean()), 3) for k, v in L.items()})
MAXL['night'] *= 1.05; print('max', MAXL)
enc = lambda x, mx: np.sqrt(np.clip(x / mx, 0, 1))
for n, (P, N, T, UV, L) in store.items():
    day = np.c_[enc(L['day'], MAXL['day']), enc(L['sun'].mean(1), MAXL['sun'])]; ni = np.c_[enc(L['night'], MAXL['night']), np.ones(len(P))]
    meta['meshes'].append(dict(name=n, nv=len(P), p=put(P.astype(np.float32)), n=put(N.astype(np.float32)), uv=put(UV.astype(np.float32)), l0=put(day.astype(np.float32)), l1=put(ni.astype(np.float32)), idx=put(T.astype(np.uint32))))
w = np.load(B + 'm_window.npz'); P = w['p']; MW = 20.0; meta['meshes'].append(dict(name='window', nv=len(P), p=put(P), n=put(-P / np.linalg.norm(P, axis=1)[:, None]), uv=put(P[:, [0, 2]].astype(np.float32)), l0=put(np.c_[enc(w['day'], MW), np.ones(len(P))].astype(np.float32)), l1=put(np.c_[enc(w['night'], MW), np.ones(len(P))].astype(np.float32)), idx=put(w['t'].astype(np.uint32))))
fl = {}
for tag in ('day', 'sun', 'night'):
    a = np.load(f'{B}floor_{tag}.npy').astype(np.float32); m = (a.mean(2) > 1e-5).astype(np.float32); s = 1.6; a = gaussian_filter(a * m[..., None], (s, s, 0)) / np.maximum(gaussian_filter(m, s), 1e-3)[..., None]; a = cv2.resize(a, (512, 512), interpolation=cv2.INTER_AREA); fl[tag] = a; print('floor', tag, a.mean(), a.max())
MF = {k: float(v.max()) for k, v in fl.items()}
def webp(nm, a, q=97): cv2.imwrite(f'{OUT}/{nm}.webp', np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)[..., ::-1] if a.ndim == 3 else np.round(np.clip(a, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, q])
webp('floor_day', enc(fl['day'], MF['day'])); webp('floor_sun', enc(fl['sun'], MF['sun'])); webp('floor_night', enc(fl['night'], MF['night']))
ao = np.fromfile('.cache/geo/floorao.f32', np.float32).reshape(288, 224); webp('floor_ao', gaussian_filter(ao, .8))
import OpenEXR
def exr(p):
    with OpenEXR.File(p) as f: c = f.channels(); k = [q for q in c if q in ('RGB', 'RGBA')]; return np.asarray(c[k[0]].pixels)[..., :3].astype(np.float32) if k else np.stack([c[q].pixels for q in 'RGB'], -1).astype(np.float32)
E = {t: exr(f'{B}probe_{t}.exr') for t in ('day', 'sun', 'night')}; HI = 24.0
el = (.5 - (np.arange(1024) + .5) / 1024) * np.pi; under = np.clip((-el - .45) / .35, 0, 1)[:, None, None]      # the shaft's own pool sits under the piano: keep only a soft bounce
sun = E['sun'] * 1.6; sun = sun * (1 - under) + np.minimum(sun, .42 * np.array([1.05, 1, .92])) * under
for nm, a in (('env_day', E['day'] + sun), ('env_night', E['night'])):
    print(nm, a.shape, a.mean((0, 1)), a.max()); webp(nm + '_lo', np.clip(a, 0, 1) ** (1 / 2.2), 95); webp(nm + '_hi', np.clip(a / HI, 0, 1) ** (1 / 2.2), 92)
meta.update(maxL=MAXL, maxWin=MW, maxFloor=MF, envHi=HI, KS=KS); json.dump(meta, open('.cache/geo/hall_raw.json', 'w')); open('.cache/geo/hall_raw.bin', 'wb').write(b''.join(blobs))
