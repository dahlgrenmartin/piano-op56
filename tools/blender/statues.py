"""Sculpture: public-domain scans (SMK, Royal Cast Collection) reduced for real time. Normals are carried over from the full scan.
   blender -b -P tools/blender/statues.py      reads .cache/dl/scan/<id>/<id>.stl, writes .cache/geo/statues.blend"""
import bpy, os, math, numpy as np
from mathutils import Matrix
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); S = f'{ROOT}/.cache/dl/scan'
#        id        part name     height m  tris
SET = [('KAS726', 'terpsichore', 1.86, 88000), ('KAS252', 'polyhymnia', 2.02, 60000), ('KAS35', 'thalia', 1.90, 60000), ('KAS199', 'pudicity', 2.08, 52000), ('KAS255', 'minerva', 2.30, 60000), ('KAS633', 'sophocles', 2.16, 52000),
       ('KAS629', 'demosthenes', 2.10, 50000), ('KAS838', 'caryatid', 2.36, 34000), ('KAS210', 'homer', .72, 30000), ('KAS607', 'apollo', .74, 30000), ('KAS2042', 'singers', .86, 46000)]
bpy.ops.wm.read_factory_settings(use_empty=True)
for k, name, H, tris in SET:
    bpy.ops.wm.stl_import(filepath=f'{S}/{k}/{k}.stl'); hi = bpy.context.object; me = hi.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); a, b = co.min(0), co.max(0); s = H / (b[2] - a[2])
    co = (co - [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 if name != 'singers' else b[1], a[2]]) * s; me.vertices.foreach_set('co', co.ravel()); me.update(); me.shade_smooth()
    lo = hi.copy(); lo.data = me.copy(); lo.name = name; bpy.context.scene.collection.objects.link(lo); m = lo.modifiers.new('d', 'DECIMATE'); m.ratio = tris / len(me.polygons); m.use_collapse_triangulate = True
    t = lo.modifiers.new('n', 'DATA_TRANSFER'); t.object = hi; t.use_loop_data = True; t.data_types_loops = {'CUSTOM_NORMAL'}; t.loop_mapping = 'POLYINTERP_NEAREST'; t.max_distance = .02; t.use_max_distance = True
    dg = bpy.context.evaluated_depsgraph_get(); q = bpy.data.meshes.new_from_object(lo.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); lo.modifiers.clear(); lo.data = q; q.name = name; bpy.data.objects.remove(hi)
    print('STATUE', name, len(q.polygons), len(q.vertices), np.round((b - a) * s, 2), flush=True)
os.makedirs(f'{ROOT}/.cache/geo', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/.cache/geo/statues.blend', compress=False)
