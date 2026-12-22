"""
Assembles the hall (bays, sculpture, drapes, exterior) and lights it.
  blender -b .cache/geo/hall.blend -P tools/blender/hall_light.py -- preview golden|evening  <out dir>  [view,view..] [spp] [width]
  blender -b .cache/geo/hall.blend -P tools/blender/hall_light.py -- bake    golden|evening|cove  <spp>
The sun is real time in the app, so the golden bake holds sky light and every bounce, but not the direct sun.
Cove is the third light, in white and by itself: lamps out of sight on the great cornice that wash the vault from below. tools/prep_hall.py tints it and adds its share to the other two.
"""
import bpy, math, sys, os, json, numpy as np
from mathutils import Matrix, Vector
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = sys.argv[sys.argv.index('--') + 1:]; MODE, MOOD = A[0], A[1]; PI = math.pi; sc = bpy.context.scene; G = f'{ROOT}/.cache/geo'
NB = 8; SUN_AZ, SUN_EL = math.radians(61), math.radians(23); SUN = Vector((math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))
# linear albedo of every surface, metal flag for the previews
ALB = dict(stone=(.70, .635, .53), column=(.74, .68, .585), wall=(.60, .52, .41), gilt=(.83, .56, .22), nero=(.035, .034, .034), rosso=(.30, .13, .075), bronze=(.060, .042, .026), frieze=(.62, .47, .27), relief=(.68, .61, .50), strip=(.70, .56, .34), spandrel=(.81, .785, .735), stucco=(.86, .835, .785), linen=(.80, .75, .66),
           glass=(1, 1, 1), ext=(.46, .43, .38), extfloor=(.36, .33, .28), marble=(.78, .755, .71), darkbronze=(.075, .052, .034), carpet=(.23, .022, .020), floor=(.34, .30, .255), medal=(.16, .13, .10), velvet=(.27, .022, .026), black=(.012, .012, .012), leather=(.030, .024, .020), crystal=(1, 1, 1), bulb=(.75, .72, .66), flame=(.8, .7, .5), wax=(.78, .72, .60))
def alb(n): return ALB[n] if n in ALB else ALB[n.split('_')[0]]
METAL = dict(gilt=.36, bronze=.42, darkbronze=.40)
def mat(n):
    k = 'm_' + n; m = bpy.data.materials.get(k)
    if m: return m
    m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*alb(n), 1); b.inputs['Roughness'].default_value = .5; b.inputs['Specular IOR Level'].default_value = .3
    q = n.split('_')[0]
    if q in METAL and MODE == 'preview': b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = METAL[q]
    if n in ('bulb', 'flame') and MOOD == 'evening' and MODE == 'preview': b.inputs['Emission Color'].default_value = (1, .62, .28, 1); b.inputs['Emission Strength'].default_value = 90 if n == 'bulb' else 160
    if n == 'linen':
        d, t, mx = nt.nodes.new('ShaderNodeBsdfDiffuse'), nt.nodes.new('ShaderNodeBsdfTranslucent'), nt.nodes.new('ShaderNodeMixShader'); d.inputs[0].default_value = (*alb(n), 1); t.inputs[0].default_value = (.86, .76, .60, 1); mx.inputs[0].default_value = .42; nt.links.new(d.outputs[0], mx.inputs[1]); nt.links.new(t.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs[0])
    if n in ('glass', 'crystal'): t = nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (.93, .94, .92, 1); nt.links.new(t.outputs[0], nt.nodes['Material Output'].inputs[0])
    if n == 'black' and MODE == 'preview': b.inputs['Roughness'].default_value = .08
    if n == 'floor' and MODE == 'preview': b.inputs['Roughness'].default_value = .16
    if n == 'medal' and MODE == 'preview': b.inputs['Roughness'].default_value = .05
    return m
src = [o for o in sc.objects if o.type == 'MESH']; parts = []
for o in src:
    ob, m = o.name.split('.')[:2]; o.data.materials.clear(); o.data.materials.append(mat(m)); off = PI / NB if ob in ('window', 'upper') else 0
    for k in range(1 if ob == 'ring' else NB):
        c = o if k == 0 else bpy.data.objects.new(f'{o.name}#{k}', o.data.copy() if MODE == 'bake' else o.data)
        if k: sc.collection.objects.link(c)
        c.matrix_world = Matrix.Rotation(k * 2 * PI / NB + off, 4, 'Z'); parts.append((c, ob, m, k))
# --------------------------------------------------------------------------------- floor
def disc(name, r0, r1, z, m, n=128, k=14):
    V, F = [], []; rr = np.linspace(r0, r1, k)
    for r in rr:
        for i in range(n): a = 2 * PI * i / n; V.append((r * math.cos(a), r * math.sin(a), z))
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k - 1) for j in range(n)]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat(m)); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
floors = [disc('f0', 0, 2.5, 0, 'medal'), disc('f1', 2.7, 5.45, .012, 'carpet'), disc('f2', 5.9, 10.7, 0, 'floor')]
# --------------------------------------------------------------------------------- sculpture and drapes (placements are shared with the app)
PL = json.load(open(f'{ROOT}/tools/hall_dressing.json'));
if os.path.exists(f'{G}/dressing.blend'):
    with bpy.data.libraries.load(f'{G}/dressing.blend') as (a, b): b.meshes = list(a.meshes)
    lib = {m.name: m for m in b.meshes}
    for p in PL['items']:
        for mn, me in lib.items():
            part, mt = mn.split('.')[:2]
            if part != p['mesh']: continue
            me2 = me.copy() if MODE == 'bake' else me; me2 = me.copy(); me2.materials.clear(); me2.materials.append(mat(p.get('mat') if mt == 'body' and p.get('mat') else mt)); o = bpy.data.objects.new(f"{p['id']}.{mt}", me2); sc.collection.objects.link(o); a = math.radians(p['az']); s = p.get('scale', 1)
            o.matrix_world = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((p['r'], p.get('y', 0), p.get('z', 0))) @ Matrix.Rotation(math.radians(p.get('turn', 0)), 4, 'Z') @ Matrix.Diagonal((s, s * p.get('flip', 1), s, 1)); parts.append((o, 'item', mt, p['id']))
# --------------------------------------------------------------------------------- light
W = bpy.data.worlds.new('w'); sc.world = W; W.use_nodes = True; nt = W.node_tree; bg = nt.nodes['Background']; env = nt.nodes.new('ShaderNodeTexEnvironment'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector']); nt.links.new(env.outputs['Color'], bg.inputs['Color'])
H = dict(golden=('gothic_manor_01', 134.0, 9.0), evening=('sunset_fairway', 300.0, .30), cove=('gothic_manor_01', 134.0, 0.0))[MOOD]; env.image = bpy.data.images.load(f'{ROOT}/.cache/dl/hdri/{H[0]}/{H[0]}_8k.hdr'); mp.vector_type = 'POINT'; mp.inputs['Rotation'].default_value = (0, 0, -math.radians(H[1])); bg.inputs['Strength'].default_value = H[2]
def lamp(name, typ, loc, energy, col, **kw):
    l = bpy.data.lights.new(name, typ); l.energy = energy; l.color = col; [setattr(l, k, v) for k, v in kw.items()]; o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o); return o
if MOOD == 'golden':
    s = lamp('sun', 'SUN', (0, 0, 30), 80.0, (1.0, .72, .42), angle=math.radians(.9)); s.rotation_euler = SUN.to_track_quat('Z', 'Y').to_euler()
elif MOOD == 'evening':
    for p in PL['lights']: lamp(p['id'], 'POINT', p['pos'], p['w'], (1.0, .68, .40) if 'bulb' in p['id'] else (1.0, .58, .27), shadow_soft_size=p.get('r', .1))
if MOOD == 'cove' or MODE == 'preview' and '+cove' in A:
    n = 96                                                                                            # a trough along the ledge, stepping forward over the piers, low enough to stay hidden from every seat on the floor
    for k in range(n):
        a = (k + .5) * 2 * PI / n; near = abs((a + PI / NB) % (2 * PI / NB) - PI / NB) < .23; r = 8.62 if near else 9.16; o = lamp('cove', 'AREA', (r * math.cos(a), r * math.sin(a), 9.02), 400 / n, (1, 1, 1), shape='RECTANGLE', size=2 * PI * r / n * .96, size_y=.10, spread=math.radians(150))
        o.rotation_euler = (Matrix.Rotation(a + PI / 2, 4, 'Z') @ Matrix.Rotation(PI - math.radians(24), 4, 'X')).to_euler()
for o, _, m, _ in parts:                                                                              # a flame must not shade its own lamp
    if m in ('bulb', 'flame', 'wax'): o.visible_shadow = False
for k in range(NB):                                                                                   # portals guide sky light through the windows
    for wx in (-1.12, 1.12):
        a = (k + .5) * 2 * PI / NB + wx / 10; o = lamp('portal', 'AREA', (10.35 * math.cos(a), 10.35 * math.sin(a), 3.4), 1, (1, 1, 1), shape='RECTANGLE', size=1.6, size_y=6.1); o.data.cycles.is_portal = True; o.rotation_euler = Vector((math.cos(a), math.sin(a), 0)).to_track_quat('Z', 'Y').to_euler()
o = lamp('portal', 'AREA', (0, 0, 19.2), 1, (1, 1, 1), shape='DISK', size=3); o.data.cycles.is_portal = True
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.max_bounces = 10; cy.diffuse_bounces = 8; cy.glossy_bounces = 3; cy.transparent_max_bounces = 12; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 12
if MODE == 'preview':
    out = os.path.abspath(A[2]); sel = A[3].split(',') if len(A) > 3 and A[3] != 'all' else None; spp = int(A[4]) if len(A) > 4 else 48; w = int(A[5]) if len(A) > 5 else 960; cy.samples = spp; cy.use_denoising = True; sc.render.resolution_x = w; sc.render.resolution_y = int(w * 9 / 16); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(A[6]) if len(A) > 6 else -2.1 if MOOD == 'golden' else -.6
    b = bpy.data.meshes.new('stand'); bpy.ops.mesh.primitive_cube_add(size=1); q = bpy.context.object; q.scale = (.75, 1.35, .17); q.location = (0, .13, .80); q.data.materials.append(mat('black')); bpy.data.materials['m_black'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .04
    # world (x, y up, z) -> hall (x, -z, y)
    V = dict(look=((3.44, 1.78, 4.42), (0, .8, 0), 33), ref=((0, .95, 7.2), (0, 3.6, -8), 72), hall=((4.5, 1.7, 5.2), (-1.5, 3, -3), 60), up=((2.0, 1.4, 3.0), (-3, 9, -6), 70), rim=((1.0, 1.6, 3.0), (-4.5, 12.4, -5.2), 36), arch=((0, 1.6, 4), (3.6, 11.6, -8.9), 16), dome=((2, 1.5, 5), (-2, 16, -4), 34), zenith=((.8, 1.2, 2.2), (0, 16, 0), 52), crown=((1.0, 1.6, 3.0), (-3.55, 8.9, -7.9), 11), bracket=((1.0, 1.6, 3.0), (-3.75, 8.62, -7.9), 3.6), wreath=((2, 1.5, 5), (-.6, 17.5, -1.6), 13), console=((1.0, 1.6, 3.0), (-3.35, 12.8, -8.1), 9), window=((1.5, 1.6, -3.5), (3.83, 3.2, -9.2), 60), cap=((-1.5, 3.2, -4.0), (-6.4, 7.6, -6.4), 32), statue=((1.6, 1.7, -3.0), (0, 2.0, -8.2), 42), side=((-3.6, 1.2, 3.2), (6, 2.6, -3.5), 60), film=((6.2, 1.25, 3.9), (-.5, 3, -.3), 60), low=((3.2, .5, 5.0), (-1.0, 2.6, -5.0), 58), back=((-1.2, 2.2, -2.6), (2.5, 2.6, 8), 65))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 200; cam.data.sensor_fit = 'VERTICAL'
    for n, (p, t, f) in V.items():
        if sel and n not in sel: continue
        cam.location = (p[0], -p[2], p[1]); d = Vector((t[0], -t[2], t[1])) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.angle_y = math.radians(f); sc.render.filepath = f'{out}/h_{MOOD}_{n}.png'; bpy.ops.render.render(write_still=True); print('RENDERED', n, flush=True)
else:
    # -------------------------------------------------------------------------- vertex light for everything that stands, a lightmap for the floor
    # one fused mesh: Cycles re-synchronises the scene for every baked object, so four hundred objects would take hours
    import time; spp = int(A[2]); cy.samples = spp; cy.use_denoising = False; vl = bpy.context.view_layer; t0 = time.time(); SKIP = ('glass', 'crystal', 'bulb', 'flame'); objs = [p for p in parts if p[2] not in SKIP]; B = sc.render.bake; B.use_pass_color = False; B.margin = 0
    Vs, Ns, Ts, Ms, spans, n0, slots = [], [], [], [], [], 0, {}
    for o, ob, m, k in objs:
        me = o.data; nv = len(me.vertices); co = np.empty(nv * 3); me.vertices.foreach_get('co', co); no = np.empty(nv * 3)
        me.vertices.foreach_get('normal', no); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
        if me.has_custom_normals: ln = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get('vector', ln); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); no = no.reshape(-1, 3); no[vi] = ln.reshape(-1, 3); no = no.ravel()
        M = np.array(o.matrix_world); P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; N = no.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        if np.linalg.det(M[:3, :3]) < 0: t = t[:, ::-1]
        if m == 'linen' and (N[:, :2] * P[:, :2]).sum() > 0: N = -N; t = t[:, ::-1]                    # curtains are baked on the side that faces the room
        mt = o.data.materials[0]; slots.setdefault(mt.name, len(slots)); Vs.append(P); Ns.append(N); Ts.append(t + n0); Ms.append(np.full(len(t), slots[mt.name])); spans.append((n0, n0 + nv)); n0 += nv
    V, N, T, Mi = np.vstack(Vs), np.vstack(Ns), np.vstack(Ts), np.concatenate(Ms); me = bpy.data.meshes.new('fused'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel().astype(np.float32)); me.loops.add(len(T) * 3); me.loops.foreach_set('vertex_index', T.ravel().astype(np.int32)); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T) * 3, 3, dtype=np.int32)); me.polygons.foreach_set('material_index', Mi.astype(np.int32)); me.update(); [me.materials.append(bpy.data.materials[n]) for n in slots]; me.shade_smooth(); me.normals_split_custom_set_from_vertices(N.astype(np.float32).tolist())
    fused = bpy.data.objects.new('fused', me); sc.collection.objects.link(fused); a = me.color_attributes.new('L', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a; [bpy.data.objects.remove(o) for o, *_ in objs]; print('fused', len(V), 'verts', len(T), 'tris', round(time.time() - t0), 's', flush=True)
    LM, RL = 1024, 10.7; img = bpy.data.images.new('lm', LM, LM, float_buffer=True, alpha=False); img.colorspace_settings.name = 'Non-Color'
    for o in floors:
        m_ = o.data; l = m_.uv_layers.new(name='UVMap'); vi = np.empty(len(m_.loops), int); m_.loops.foreach_get('vertex_index', vi); co = np.empty(len(m_.vertices) * 3); m_.vertices.foreach_get('co', co); co = co.reshape(-1, 3); l.data.foreach_set('uv', ((co[vi, :2] / RL + 1) / 2).ravel().astype(np.float32)); nt_ = o.data.materials[0].node_tree; q = nt_.nodes.new('ShaderNodeTexImage'); q.image = img; nt_.nodes.active = q
    def bake(kind, sel, target='VERTEX_COLORS'):
        """kind: 'all' = direct + indirect, 'bounce' = indirect only"""
        for o in bpy.data.objects: o.select_set(False)
        for o in sel: o.select_set(True)
        vl.objects.active = sel[0]; B.use_pass_direct, B.use_pass_indirect = kind == 'all', True; B.target = target
        if kind == 'ao': bpy.ops.object.bake(type='AO', target=target, use_clear=True)
        else: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'} if kind == 'all' else {'INDIRECT'}, target=target, use_clear=True)
        print('  baked', MOOD, kind, target, round(time.time() - t0), 's', flush=True)
    def grab(): a = np.empty(len(V) * 4, np.float32); me.color_attributes['L'].data.foreach_get('color', a); return a.reshape(-1, 4)[:, :3].copy()
    def light(kind): bake(kind, [fused]); return grab()
    def lightmap(kind): cy.samples = spp * 2; bake(kind, floors, 'IMAGE_TEXTURES'); cy.samples = spp; a = np.empty(LM * LM * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(LM, LM, 4)[:, :, :3].copy()
    out = {}
    if MOOD == 'golden':
        sun = bpy.data.objects['sun']; e = sun.data.energy; st = bg.inputs['Strength'].default_value; sun.data.energy = 0; L = light('all'); F = lightmap('all')
        sun.data.energy = e; bg.inputs['Strength'].default_value = 0; L += light('bounce'); F += lightmap('bounce')
        cy.samples = max(8, spp // 4); S = light('all'); cy.samples = spp                                  # the terrace is too far for the live shadow map: its sun is baked
        W.light_settings.distance = .16; ao = light('ao')[:, 0]; bg.inputs['Strength'].default_value = st
        for (o, ob, m, k), (a0, a1) in zip(objs, spans):
            if m.startswith('ext'): L[a0:a1] = np.maximum(L[a0:a1], S[a0:a1])
            out[f'ao|{ob}|{m}|{k}'] = ao[a0:a1].astype(np.float16)
    else: L = light('all'); F = lightmap('all')
    np.savez(f'{G}/light_{MOOD}.npz', floor=F.astype(np.float16), **{f'{ob}|{m}|{k}': L[a0:a1].astype(np.float16) for (o, ob, m, k), (a0, a1) in zip(objs, spans)}, **out); print('BAKED', MOOD, len(objs), 'objects', len(V), 'verts', round(time.time() - t0), 's')
