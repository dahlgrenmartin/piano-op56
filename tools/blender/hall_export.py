"""Dumps every mesh of the hall and its dressing as indexed arrays.   blender -b .cache/geo/hall.blend -P tools/blender/hall_export.py  -> .cache/geo/hall_geo.npz
Vertices are split where uv or normal differ; `src` maps them back to the vertex that carries the baked light."""
import bpy, os, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); G = f'{ROOT}/.cache/geo'; out = {}
def dump(name, me):
    me.calc_loop_triangles(); nl = len(me.loops); vi = np.empty(nl, np.int64); me.loops.foreach_get('vertex_index', vi); uv = np.zeros(nl * 2, np.float32)
    if me.uv_layers: me.uv_layers[0].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2); no = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', no); no = no.reshape(-1, 3); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    if not me.has_custom_normals: vn = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('normal', vn); no = vn.reshape(-1, 3)[vi]
    key = np.c_[vi, np.round(uv * 8192).astype(np.int64), np.round(no * 60).astype(np.int64)]; h = key @ np.array([1, 1000003, 998244353, 1315423911, 2654435761, 97531], dtype=np.int64); _, first, inv = np.unique(h, return_index=True, return_inverse=True); lt = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('loops', lt); t = inv[lt].reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    out[f'{name}|p'], out[f'{name}|n'], out[f'{name}|uv'], out[f'{name}|t'], out[f'{name}|src'] = co[vi[first]], no[first], uv[first], t.astype(np.int32), vi[first].astype(np.int32); print(f'{name:22s} {len(me.vertices):7d} -> {len(first):7d} verts {len(t):7d} tris  uv {uv.min(0).round(2)} {uv.max(0).round(2)}')
for o in bpy.context.scene.objects:
    if o.type == 'MESH': dump(o.name, o.data)
with bpy.data.libraries.load(f'{G}/dressing.blend') as (a, b): b.meshes = list(a.meshes)
for me in b.meshes: dump('item:' + me.name, me)
np.savez(f'{G}/hall_geo.npz', **out)
