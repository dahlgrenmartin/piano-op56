"""
Finds smeared textures: triangles whose surface is stretched much more one way than the other.      python tools/check_uv.py
Hall and dressing from .cache/geo/hall_geo.npz, the instrument from .cache/geo/piano_raw.glb. Prints every part with more than a trace of it.
"""
import json, struct, numpy as np
G = '.cache/geo/'; LIMIT = 4.
# scanned or projected from outside in the shader: their own coordinates are not used
FREE = ('body', 'marble', 'darkbronze', 'leather', 'black', 'glass', 'crystal', 'bulb', 'flame', 'lens')
def stretch(p, uv, t):
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]; e, f = b - a, c - a; n = np.cross(e, f); A = np.linalg.norm(n, axis=1); ok = A > 1e-9; e, f, A = e[ok], f[ok], A[ok]
    x = e / np.linalg.norm(e, axis=1, keepdims=True); y = np.cross(n[ok] / A[:, None], x); P = np.stack([np.stack([(e * x).sum(1), (f * x).sum(1)], 1), np.stack([(e * y).sum(1), (f * y).sum(1)], 1)], 1)       # edges in the plane of the triangle, one per column
    U = np.stack([uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]], 2)[ok].astype(float); s = np.linalg.svd(U @ np.linalg.inv(P), compute_uv=False); return s[:, 0] / np.maximum(s[:, 1], 1e-9), A / 2, p[t].mean(1)[ok]
def report(name, p, uv, t, out):
    r, A, c = stretch(p.astype(float), uv.astype(float), t); bad = r > LIMIT; share = A[bad].sum() / A.sum()
    if A[bad].sum() > 2e-3 and share > .004: i = np.argmax(A * bad); out.append((A[bad].sum(), f'{name:30s} {A[bad].sum():8.3f} m2  {share * 100:5.1f} %   e.g. at {np.round(c[i], 2).tolist()}  ratio {min(r[i], 999):.0f}'))
out = []; Z = np.load(G + 'hall_geo.npz')
for n in sorted({k.rsplit('|', 1)[0] for k in Z.files}):
    if n.split('.')[-1].split('#')[0] not in FREE and n != 'item:console.rosso': report(n, Z[n + '|p'], Z[n + '|uv'], Z[n + '|t'], out)
b = open(G + 'piano_raw.glb', 'rb').read(); k = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + k]); B = b[28 + k:]; PJ = json.load(open(G + 'piano.json', encoding='utf-8'))['parts']
def acc(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; return np.frombuffer(B, {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a['componentType']], a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
for x in J['nodes']:
    q = J['meshes'][x['mesh']]['primitives'][0]
    if x['name'] in PJ: report('piano:' + x['name'], acc(q['attributes']['POSITION']), acc(q['attributes']['TEXCOORD_0']), acc(q['indices']).reshape(-1, 3).astype(int), out)
for _, l in sorted(out, reverse=True): print(l)
print('smeared:', len(out), 'parts')
