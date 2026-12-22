"""
Lights + bakes the rotunda.  blender -b -P hall_light.py -- mode [args]
  preview day|night : quick look
  bake spp          : vertex light (day / night) + floor lightmaps + probes -> .cache/bake
"""
import bpy, math, sys, os, numpy as np, time
from mathutils import Vector
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = sys.argv[sys.argv.index('--') + 1:]; PI = math.pi
bpy.ops.wm.open_mainfile(filepath=f'{ROOT}/.cache/geo/hall.blend'); sc = bpy.context.scene; ob = {o.name: o for o in bpy.data.objects}
R1, R2, ZC, ZE, ZD = 8.2, 11.4, 6.5, 7.75, 9.1; OUT = f'{ROOT}/.cache/bake'; os.makedirs(OUT, exist_ok=True)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 7; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False; sc.cycles.sample_clamp_indirect = 12; sc.cycles.use_denoising = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
# window emission with azimuthal bias: the sun side (+x, -y, i.e. audience/bentside) is brighter
SUN = math.radians(-38)
def window(day):
    m = bpy.data.materials['window']; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'glow'; nt.links.new(a.outputs['Color'], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); e.inputs[1].default_value = 1.0
    me = ob['window'].data; at = me.color_attributes.get('glow') or me.color_attributes.new('glow', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices):
        az = math.atan2(v.co.y, v.co.x); k = .5 + .5 * math.cos(az - SUN); zf = min(max((v.co.z - 1.15) / 4.1, 0), 1)
        if day: b = (1.1 + 17 * k ** 4) * (.55 + .6 * zf); c = (b * .90, b * .97, b * 1.06)
        else: b = (.10 + .5 * k ** 3) * (.5 + .7 * zf); c = (b * .42, b * .62, b * 1.0)
        at.data[i].color = (*c, 1)
lights = []
def clear():
    for l in lights: bpy.data.objects.remove(l)
    lights.clear()
def L(kind, loc, tgt, energy, col=(1, 1, 1), **k):
    d = bpy.data.lights.new('l', kind); d.energy = energy; d.color = col
    for a, b in k.items(): setattr(d, a, b)
    o = bpy.data.objects.new('l', d); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); lights.append(o); return o
def rig(name):
    clear()
    if name == 'day':
        window(True); bg.inputs[0].default_value = (.78, .88, 1.0, 1); bg.inputs[1].default_value = 4.0
    elif name == 'sun':                                  # bounce of the oculus shaft (direct part is real-time)
        window(False); ob['window'].hide_render = True; bg.inputs[1].default_value = 0
        L('SPOT', (1.2, -1.0, 27), (0, 0, 0), 130000, (1, .93, .82), spot_size=2 * math.atan(2.5 / 27), spot_blend=.12, shadow_soft_size=.12)
    elif name == 'night':
        window(False); bg.inputs[0].default_value = (.25, .4, .8, 1); bg.inputs[1].default_value = .06
        for k in range(32):                              # cove on top of the cornice, washing the dome
            a = (k + .5) * 2 * PI / 32; L('AREA', ((R1 - .28) * math.cos(a), (R1 - .28) * math.sin(a), ZE + .06), ((R1 - 2.6) * math.cos(a), (R1 - 2.6) * math.sin(a), ZE + 6), 15, (1, .76, .50), shape='RECTANGLE', size=1.5, size_y=.12)
        for k in range(16):
            a = (k + .5) * 2 * PI / 16; b = k * 2 * PI / 16
            L('SPOT', ((R2 - 1.1) * math.cos(a), (R2 - 1.1) * math.sin(a), .12), ((R2 - .45) * math.cos(a), (R2 - .45) * math.sin(a), 6), 210, (1, .74, .47), spot_size=1.5, spot_blend=.9, shadow_soft_size=.06)    # pilaster uplights
            if k % 2: L('SPOT', ((R2 - .9) * math.cos(b), (R2 - .9) * math.sin(b), 6.6), ((R2 + .2) * math.cos(b), (R2 + .2) * math.sin(b), 1.6), 330, (1, .84, .63), spot_size=.62, spot_blend=.8, shadow_soft_size=.05)
    ob['window'].hide_render = name == 'sun'
def cam(e, t, f, pano=False):
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); o.location = e; o.rotation_euler = (Vector(t) - Vector(e)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o; c.lens = f; c.clip_start = .01
    if pano: c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; o.rotation_euler = (PI / 2, 0, 0)
    return o
if A[0] == 'preview':
    sc.view_settings.view_transform = 'AgX'; sc.cycles.samples = 48; sc.render.resolution_x, sc.render.resolution_y = 1200, 800
    for nm in A[1:]:
        rig(nm); 
        if nm == 'day': L('SPOT', (1.2, -1.0, 27), (0, 0, 0), 130000, (1, .93, .82), spot_size=2 * math.atan(2.5 / 27), spot_blend=.12, shadow_soft_size=.12)
        for i, (e, t, f) in enumerate((((3.6, -5.4, 1.7), (-.6, 1.2, 2.3), 20), ((0, -3.5, 1.4), (0, 3, 8.5), 14), ((.8, -2.2, 3.9), (3.05, -7.6, 5.7), 60), ((-3, -3, 1.6), (-8.5, 1.5, 2.9), 28))): cam(e, t, f); sc.render.filepath = f'{ROOT}/.cache/h_{nm}{i}.png'; bpy.ops.render.render(write_still=True)
elif A[0] == 'bake':
    spp = int(A[1]); pspp = int(A[2]); FS = int(A[3]); t0 = time.time()
    names = [n for n in ob if n not in ('window', 'floor')]
    img = bpy.data.images.new('fl', FS, FS, float_buffer=True, alpha=False); nt = bpy.data.materials['floor'].node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
    # contact occluder so light under the instrument is right: a simple piano proxy (hidden from the camera/probe pass)
    def vbake(tag, pf):
        for n in names:
            me = ob[n].data; at = me.color_attributes.get('bk') or me.color_attributes.new('bk', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = at
        bpy.ops.object.select_all(action='DESELECT'); [ob[n].select_set(True) for n in names]; bpy.context.view_layer.objects.active = ob[names[0]]
        sc.cycles.samples = spp; sc.cycles.use_denoising = False; bpy.ops.object.bake(type='DIFFUSE', pass_filter=pf, target='VERTEX_COLORS'); 
        for n in names: a = ob[n].data.color_attributes['bk']; c = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', c); np.save(f'{OUT}/v_{n}_{tag}.npy', c.reshape(-1, 4)[:, :3])
        print('vertex', tag, time.time() - t0, flush=True)
        bpy.ops.object.select_all(action='DESELECT'); ob['floor'].select_set(True); bpy.context.view_layer.objects.active = ob['floor']; sc.cycles.samples = spp * 2; bpy.ops.object.bake(type='DIFFUSE', pass_filter=pf, target='IMAGE_TEXTURES', margin=8)
        px = np.empty(FS * FS * 4, np.float32); img.pixels.foreach_get(px); np.save(f'{OUT}/floor_{tag}.npy', px.reshape(FS, FS, 4)[:, :, :3]); print('floor', tag, time.time() - t0, flush=True)
    for tag, pf in (('day', {'DIRECT', 'INDIRECT'}), ('sun', {'INDIRECT'}), ('night', {'DIRECT', 'INDIRECT'})): rig(tag); vbake(tag, pf)
    for n in names:
        me = ob[n].data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); no = np.empty_like(co); me.vertices.foreach_get('normal', no); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); U = np.zeros((len(me.vertices), 2), np.float32); U[vi] = uv.reshape(-1, 2)
        np.savez(f'{OUT}/m_{n}.npz', p=co.reshape(-1, 3), n=no.reshape(-1, 3), t=t.reshape(-1, 3), uv=U)
    for n in ('window',):
        me = ob[n].data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); g = {}
        for day in (1, 0): window(bool(day)); c = np.empty(len(me.vertices) * 4, np.float32); me.color_attributes['glow'].data.foreach_get('color', c); g['day' if day else 'night'] = c.reshape(-1, 4)[:, :3]
        np.savez(f'{OUT}/m_{n}.npz', p=co.reshape(-1, 3), t=t.reshape(-1, 3), **g)
    # probes, seen from the instrument
    sc.cycles.samples = pspp; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 2048, 1024; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'; sc.render.image_settings.exr_codec = 'ZIP'; sc.view_settings.view_transform = 'Raw' if 0 else 'Standard'
    cam((0, 0, 1.15), (0, 1, 1.15), 20, True)
    for tag in ('day', 'sun', 'night'): rig(tag); sc.render.filepath = f'{OUT}/probe_{tag}.exr'; bpy.ops.render.render(write_still=True); print('probe', tag, time.time() - t0, flush=True)
