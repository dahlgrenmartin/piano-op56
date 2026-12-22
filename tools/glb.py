"""Minimal GLB reader: {node name: dict(p, n, uv, uv1, idx)} as numpy arrays."""
import json, struct, numpy as np
T = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; C = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def load(path):
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); o = 20 + n + 8
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; c = C[a['type']]; t = T[a['componentType']]; s = o + v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.frombuffer(b, t, a['count'] * c, s).reshape(-1, c) if c > 1 else np.frombuffer(b, t, a['count'], s)
    out = {}
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        pr = j['meshes'][nd['mesh']]['primitives']; assert len(pr) == 1, nd['name']; at = pr[0]['attributes']
        out[nd['name']] = dict(p=acc(at['POSITION']), n=acc(at['NORMAL']), uv=acc(at['TEXCOORD_0']) if 'TEXCOORD_0' in at else None, uv1=acc(at['TEXCOORD_1']) if 'TEXCOORD_1' in at else None, idx=acc(pr[0]['indices']).astype(np.int64).reshape(-1, 3))
    return out
