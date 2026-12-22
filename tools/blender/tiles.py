"""Eight flat tiles G1..G8, one material each: the canvas for the Painter tiles.   blender -b --factory-startup -P tools/blender/tiles.py  -> .cache/foundry/tiles.fbx"""
import bpy, os
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '.cache', 'foundry')); os.makedirs(OUT, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)
for i in range(8):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=2, y_subdivisions=2, size=1, location=(i * 1.2, 0, 0)); o = bpy.context.object; o.name = f'G{i + 1}'; o.data.materials.append(bpy.data.materials.new(o.name)); uv = o.data.uv_layers.active or o.data.uv_layers.new()
    for l in o.data.loops: c = o.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (c.x + .5, c.y + .5)
bpy.ops.export_scene.fbx(filepath=f'{OUT}/tiles.fbx', use_selection=False, mesh_smooth_type='FACE')
