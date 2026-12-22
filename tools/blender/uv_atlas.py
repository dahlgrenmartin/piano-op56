"""Second UV set: every part unwrapped into one shared 4K mask atlas (texel density follows how closely a part is seen).
The cast plate and its letters get a planar map of their own.  Writes piano_raw.glb with TEXCOORD_1 and atlas.fbx (parts spread out) for the Painter bake."""
import bpy, json, math, os, sys, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); G = f'{ROOT}/.cache/geo'
bpy.ops.wm.open_mainfile(filepath=f'{G}/piano.blend'); J = json.load(open(f'{G}/piano.json', encoding='utf-8')); P = J['parts']; ob = {n: bpy.data.objects[n] for n in P}
PX = (-.80, .14, 1.8975, 2.53)                                   # plate map: x0, y0, width, height (m) -> 3072 x 4096
BIG = dict(rimOuter=.26, lidMain=.15, lidFlap=.2, soundboard=.10, rimInner=.14, ribs=.12, beams=.10, crossBlock=.10, pinblock=.12, keybed=.15, stretcher=.2, deskTray=.25, musicDesk=.4, understringFelt=.6, hitchFelt=.6, bridgeTreble=.45, bridgeBass=.45, bridgeTrebleCap=.8, bridgeBassCap=.8, kfFront=.35, kfBalance=.35, kfBack=.35, backRailFelt=.35, hammerRail=.35, letOffRail=.4, wippenRail=.35, damperRail=.25, damperGuide=.45, lidPianoHinge=.6, fallHinge=.6, leg=.75, lyreArms=.7, lyreBox=.7, lyreTop=.6, fallboard=.6, keySlip=.6, lidProp=.7, bracket=.8, nameboardFelt=.6, deskRail=.8, lyreBrace=.9, pedalRod=.8, benchSeat=.55, benchPiping=.5, benchLeg=.75, benchRail=.6, benchRailSide=.6, benchRing=.5, benchBoard=.5, benchSkirt=.2, benchSpindle=.4, benchBlock=.4)
OWN = {'benchSeat', 'benchPiping'}                                # leather keeps the layout it was cut from: no seams across a cushion
def loops(me): vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); return co.reshape(-1, 3), vi
def area3(me): return sum(p.area for p in me.polygons)
def setuv(me, uv): me.uv_layers['mask'].data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
def getuv(me): u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['mask'].data.foreach_get('uv', u); return u.reshape(-1, 2)
atl = []
for n, o in ob.items():
    me = o.data; l = me.uv_layers.new(name='mask'); me.uv_layers.active = l; co, vi = loops(me)
    if n in ('plate', 'plateLetters'): setuv(me, np.c_[(co[vi, 0] - PX[0]) / PX[2], (co[vi, 1] - PX[1]) / PX[3]]); continue
    if n.startswith('keyStick'): setuv(me, np.full((len(vi), 2), .0005)); continue
    atl.append(o)
for o in bpy.data.objects: o.select_set(False)
def edit(objs):
    for o in bpy.data.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
for o in atl:
    me = o.data
    if o.name in OWN: own = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', own); setuv(me, own.reshape(-1, 2) - own.reshape(-1, 2).min(0))
    else: edit([o]); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.5, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    me = o.data; me.calc_loop_triangles(); u = getuv(me)
    lt = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', lt); t = u[lt.reshape(-1, 3)]; e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; a = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / 2
    dens = BIG.get(o.name, 1.0 if area3(me) > .02 else 1.6 if area3(me) > .002 else 2.2); setuv(me, u * math.sqrt(area3(me) / max(a, 1e-12)) * dens)
print('islands scaled', len(atl), flush=True); edit(atl); bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='CARDINAL', scale=True, merge_overlap=False, margin_method='FRACTION', margin=.0009, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
tot = 0
for o in atl:
    u = getuv(o.data); setuv(o.data, np.clip(u * .998 + .001, 0, 1)); me = o.data; me.calc_loop_triangles(); lt = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', lt); t = u[lt.reshape(-1, 3)]; e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; a = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / 2; tot += a
    if o.name in ('rimOuter', 'tuningPin', 'plateBolt', 'hammerFelt', 'leg', 'pedal', 'whiteTop1', 'agraffe'): print(f'{o.name:12s} {1000 / (math.sqrt(a / area3(me)) * 4096):.3f} mm/texel')
print('atlas fill %.2f' % tot, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=f'{G}/piano_uv.blend', compress=False)
for o in bpy.data.objects: o.select_set(o.name in P)
bpy.ops.export_scene.gltf(filepath=f'{G}/piano_raw.glb', export_format='GLB', use_selection=True, export_yup=False, export_apply=False, export_materials='NONE', export_animations=False, export_texcoords=True, export_normals=True, export_tangents=False)
# the bake mesh: parts side by side, only the mask UVs, one material
mat = bpy.data.materials.new('atlas'); x = 0; y = 0; row = 0
for o in sorted(atl, key=lambda o: -max(o.dimensions)):
    me = o.data; me.uv_layers.remove(me.uv_layers[0]); me.materials.clear(); me.materials.append(mat); lo = np.array(o.bound_box).min(0); d = np.array(o.dimensions) + .25
    if x + d[0] > 9: x = 0; y += row; row = 0
    o.location = (x - lo[0], y - lo[1], -lo[2]); x += d[0]; row = max(row, d[1])
for o in bpy.data.objects: o.select_set(o in atl)
bpy.ops.export_scene.fbx(filepath=f'{ROOT}/.cache/foundry/atlas.fbx', use_selection=True, mesh_smooth_type='FACE', use_tspace=False, apply_unit_scale=True, bake_space_transform=False)
