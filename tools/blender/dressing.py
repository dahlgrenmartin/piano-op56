"""
Everything that stands or hangs in the hall: sculpture (SMK scans), plinths, linen drapes, chandelier, candelabra, chairs, consoles (Poly Haven, CC0) and the concert bench.
  blender -b -P tools/blender/dressing.py   -> .cache/geo/dressing.blend (meshes named part.material) and tools/hall_dressing.json (placements)
Local frame of a placement: x radial outwards, y tangent, z up; `az` in degrees about the hall axis (0 = +x, 90 = behind the tail of the piano).
"""
import bpy, bmesh, math, os, json, numpy as np
from mathutils import Matrix
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); G = f'{ROOT}/.cache/geo'; PI = math.pi; rng = np.random.default_rng(11)
bpy.ops.wm.read_factory_settings(use_empty=True); acc = {}; done = []
def add(key, V, F, UV):
    V, F, UV = np.asarray(V, float), np.asarray(F, int), np.asarray(UV, float); F = np.c_[F, F[:, 2]] if F.shape[1] == 3 else F; M = acc.setdefault(key, [[], [], [], 0]); M[0].append(V); M[1].append(UV); M[2].append(F + M[3]); M[3] += len(V)
def gridf(nu, nv): i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); return np.c_[i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1]
def orient(V, F, c): V = np.asarray(V); a, b, d, e = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]], V[F[:, 3]]; n = np.cross(d - a, e - b); return F if np.einsum('ij,ij->', n, (a + b + d + e) / 4 - c) > 0 else F[:, ::-1]
def rnd(P, r=.006, n=3):
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        a, b, c = map(np.array, (a, b, c)); u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-6 or lv < 1e-6: continue
        d = min(r, lu * .45, lv * .45); p, q = b + u / lu * d, b + v / lv * d; out += [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q) for t in np.linspace(0, 1, n)]
    return out + [P[-1]]
def tor(r, z0, z1, b, n=7): return [(r + b * math.cos(t), (z0 + z1) / 2 + (z1 - z0) / 2 * math.sin(t)) for t in np.linspace(-PI / 2, PI / 2, n)]
def cyma(r0, z0, r1, z1, n=7): return [(r0 + (r1 - r0) * (t - math.sin(2 * PI * t) / 2 / PI * .9), z0 + (z1 - z0) * t) for t in np.linspace(0, 1, n)]
def block(key, prof, hx, hy, m=.16):
    """moulded rectangular pedestal: profile (projection, z) swept round a rectangle"""
    nx, ny = max(2, int(2 * hx / m)), max(2, int(2 * hy / m)); P = []; prof = [p for p in prof]
    for d, z in prof: X, Y = hx + d, hy + d; e = [(-X + 2 * X * t, -Y) for t in np.linspace(0, 1, nx + 1)] + [(X, -Y + 2 * Y * t) for t in np.linspace(0, 1, ny + 1)] + [(X - 2 * X * t, Y) for t in np.linspace(0, 1, nx + 1)] + [(-X, Y - 2 * Y * t) for t in np.linspace(0, 1, ny + 1)]; P.append([(x, y, z) for x, y in e])
    n = len(P[0]); V = np.array(P).reshape(-1, 3); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V[:n], axis=0), axis=1))]; c = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))]; add(key, V, orient(V, gridf(len(prof), n), np.array([0, 0, np.mean([p[1] for p in prof])])), np.c_[np.tile(s, len(prof)), np.repeat(c, n)] + rng.random(2) * 5)
def top(key, hx, hy, z, up=1, m=.16): nx, ny = max(3, int(2 * hx / m)), max(3, int(2 * hy / m)); X, Y = np.meshgrid(np.linspace(-hx, hx, nx), np.linspace(-hy, hy, ny), indexing='ij'); V = np.c_[X.ravel(), Y.ravel(), np.full(X.size, z)]; add(key, V, orient(V, gridf(nx, ny), np.array([0, 0, z - up])), V[:, :2] + rng.random(2) * 5)
def rect(key, x, y0, y1, z0, z1, uv0, uv1, n=(8, 8), M=None):
    """panel facing -x"""
    Y, Z = np.meshgrid(np.linspace(y0, y1, n[0]), np.linspace(z0, z1, n[1]), indexing='ij'); V = np.c_[np.full(Y.size, x), Y.ravel(), Z.ravel()]; U = np.c_[np.interp(-Y.ravel(), [-y1, -y0], [uv0[0], uv1[0]]), np.interp(Z.ravel(), [z0, z1], [uv0[1], uv1[1]])]; F = orient(V, gridf(*n), np.array([x + 1, 0, (z0 + z1) / 2])); V = V if M is None else V @ np.asarray(M).T; add(key, V, F, U)
def frame(key, x, y0, y1, z0, z1, w=.024, h=.014, M=None):
    S = [(0, 0), (.15, .8), (.5, 1), (.85, .8), (1, 0)]
    for k, (a, b, cc, d) in enumerate(((y0, z0, y1, z0), (y1, z0, y1, z1), (y1, z1, y0, z1), (y0, z1, y0, z0))):
        A, B = np.array([a, b]), np.array([cc, d]); t = (B - A) / np.linalg.norm(B - A); nn = np.array([-t[1], t[0]]); V = []
        for s, g in S: V += [(x - g * h, *(A + (t + nn) * w * (s - .5))), (x - g * h, *(B + (-t + nn) * w * (s - .5)))]
        V = np.array(V); F = orient(V, gridf(len(S), 2), np.array([x + .5, (y0 + y1) / 2, (z0 + z1) / 2])); add(key, V if M is None else V @ np.asarray(M).T, F, V[:, 1:] )
R4 = [np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) for a in (0, PI / 2, PI, 3 * PI / 2)]
def rev(key, prof, seg=24, c=(0, 0, 0), M=None):
    prof = np.array(prof, float); th = np.linspace(0, 2 * PI, seg + 1); T, K = np.meshgrid(th, np.arange(len(prof)), indexing='ij'); r, z = prof[K, 0], prof[K, 1]; V = np.c_[(r * np.cos(T)).ravel(), (r * np.sin(T)).ravel(), z.ravel()]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]; F = gridf(seg + 1, len(prof)); A = V[F]; n = np.cross(A[:, 2] - A[:, 0], A[:, 3] - A[:, 1]); q = A.mean(1); q[:, 2] = 0; F = F if (n * q).sum() > 0 else F[:, ::-1]
    V = V if M is None else V @ np.asarray(M).T; add(key, V + c, F, np.c_[(T * max(prof[:, 0].mean(), .02)).ravel(), s[K].ravel()])
# ------------------------------------------------------------------------------------------------ plinths
def plinth(name, hx, hy, H, body, rel=None):
    block(f'{name}.nero', rnd([(.13, 0), (.13, .10), (.10, .115), (.10, .20), (.085, .215)]), hx, hy); block(f'{name}.gilt', rnd([(.085, .215), *tor(.052, .215, .268, .028), (.045, .272)], .002), hx, hy); block(f'{name}.stone', rnd([(.045, .272), *cyma(.045, .272, .004, .34), (0, .345)], .003), hx, hy); block(f'{name}.{body}', [(0, z) for z in np.linspace(.345, H - .20, max(3, int((H - .5) / .11)))], hx, hy, .11)
    block(f'{name}.gilt', rnd([(0, H - .20), *cyma(.004, H - .195, .045, H - .15), (.05, H - .145)], .002), hx, hy); block(f'{name}.stone', rnd([(.05, H - .145), (.092, H - .14), (.092, H - .055), (.112, H - .04), (.112, H - .012), (.098, H)], .006), hx, hy); top(f'{name}.stone', hx + .098, hy + .098, H)
    for k, M in enumerate(R4):
        a, b = (hx, hy) if k % 2 == 0 else (hy, hx); frame(f'{name}.gilt', -a - .001, -b + .07, b - .07, .41, H - .26, M=M)
        if rel and k in rel: rect(f'{name}.relief', -a - .003, -b + .085, b - .085, .425, H - .275, *(((1.05, .47), (1.97, 1.10)) if (b * 2) > (H - .68) * 1.15 else ((1.45, 1.17), (1.97, 1.69))), (14, 10), M)
plinth('plinthA', .60, .64, 1.16, 'stone', (0, 1, 3)); plinth('plinthB', .41, .41, 1.06, 'rosso'); plinth('herm', .20, .20, 1.34, 'rosso')
# ------------------------------------------------------------------------------------------------ concert bench: only a stand-in, so that the baked light knows its shadow. The real one is modelled in bench.py
def bench():
    HX, HY, Z0, TH = .170, .285, .415, .080; nx, ny = 58, 96; U, V = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny), indexing='ij'); pw = lambda t: np.sign(t) * np.abs(t) ** .86; X, Y = pw(U) * HX, pw(V) * HY; e = (1 - np.abs(U) ** 5) ** .42 * (1 - np.abs(V) ** 7) ** .42; H = TH * (.62 + .38 * (1 - U ** 2) * (1 - V ** 2) * .9); B = [(i * .108, j * .114 + (0 if i % 2 == 0 else .057)) for i in (-1, 0, 1) for j in range(-3, 4) if abs(j * .114 + (0 if i % 2 == 0 else .057)) < HY - .045]; dep = np.zeros_like(X)
    for bx, by in B: q = np.hypot(X - bx, Y - by); dep += .030 * np.exp(-(q / .020) ** 1.5) + .010 * np.exp(-(q / .045) ** 2)
    for bx, by in B:                                                                              # folds run from button to button
        for cx, cy in B:
            if 0 < math.dist((bx, by), (cx, cy)) < .14 and (bx, by) < (cx, cy): d = np.array([cx - bx, cy - by]); L = np.linalg.norm(d); d /= L; t = np.clip((X - bx) * d[0] + (Y - by) * d[1], 0, L); q = np.hypot(X - bx - d[0] * t, Y - by - d[1] * t); dep = np.maximum(dep, .011 * np.exp(-(q / .0065) ** 1.3))
    Z = Z0 + .018 + (H - dep) * e + .002; P = np.c_[X.ravel(), Y.ravel(), Z.ravel()]; add('bench.leather', P, orient(P, gridf(nx, ny), np.array([0, 0, Z0])), np.c_[X.ravel(), Y.ravel()] * 1.0)
    for bx, by in B:
        i = np.argmin((X - bx) ** 2 + (Y - by) ** 2); z = Z.ravel()[i]; rev('bench.leather', [(0, .005), (.004, .0045), (.0065, .002), (.0072, -.002)], 12, (bx, by, z + .002))
    t = np.linspace(0, 2 * PI, 97); sx, sy = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .18 * HX, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .18 * HY
    for zz in (Z0 + .010, Z0 + .024): q = np.linspace(0, 2 * PI, 7); V_ = np.array([(x * (1 + .012 * math.cos(a)), y * (1 + .008 * math.cos(a)), zz + .0045 * math.sin(a)) for x, y in zip(sx, sy) for a in q]); add('bench.leather', V_, gridf(97, 7), np.c_[np.repeat(t * .12, 7), np.tile(q * .004, 97)])
    def bx(key, c, s, b=.004): hx, hy, hz = np.array(s) / 2; K = len(acc.get(key, [0] * 4)[0]) if key in acc else 0; block_at(key, c, hx, hy, hz, b)
    def block_at(key, c, hx, hy, hz, b):
        pr = [(-b, -hz), (0, -hz + b), (0, hz - b), (-b, hz)]; n0 = len(acc[key][0]) if key in acc else 0; block(key, pr, hx, hy, .2); top(key, hx - b, hy - b, hz); top(key, hx - b, hy - b, -hz, -1)
        for i in range(n0, len(acc[key][0])): acc[key][0][i] = acc[key][0][i] + np.array(c)
    bx('bench.black', (0, 0, Z0 - .018), (2 * HX + .012, 2 * HY + .012, .050)); bx('bench.black', (0, 0, Z0 - .075), (2 * HX - .03, 2 * HY - .03, .052));
    for sx_ in (-1, 1):
        for sy_ in (-1, 1):
            cx, cy = sx_ * (HX - .035), sy_ * (HY - .038); n = 13; zz = np.linspace(0, Z0 - .10, n); w = np.interp(zz, [0, .02, .03, .30, Z0 - .10], [.013, .015, .0145, .0225, .0245]); V_ = np.array([(cx + a * ww, cy + b * ww, z) for z, ww in zip(zz, w) for a, b in ((-1, -.86), (-.86, -1), (.86, -1), (1, -.86), (1, .86), (.86, 1), (-.86, 1), (-1, .86), (-1, -.86))]); add('bench.black', V_, orient(V_, gridf(n, 9), np.array([cx, cy, .2])), np.c_[np.tile(np.arange(9) * .02, n), np.repeat(zz, 9)]); rev('bench.gilt', [(.0165, .001), (.0185, .004), (.0185, .020), (.0160, .024)], 20, (cx, cy, 0))
    Mx = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    for sg in (-1, 1): Mk = Mx if sg > 0 else Mx @ np.diag([1, 1, -1.]); rev('bench.black', [(0, .058), (.020, .057), (.0275, .050), (.029, .040), (.0265, .026), (.016, .018), (.010, .012), (.010, 0)], 28, (0, sg * (HY + .002), Z0 - .060), Mk); rev('bench.gilt', [(.0165, .0005), (.0165, .004), (.011, .006)], 24, (0, sg * (HY - .008), Z0 - .060), Mk)
bench()
# ------------------------------------------------------------------------------------------------ meshes made here
sc = bpy.context.scene
def finish(o, name):
    q = bpy.data.meshes.get(name)
    if q and q != o.data: q.name = 'old'
    o.name = name; o.data.name = name; o.data.materials.clear(); done.append(name); o.data.calc_loop_triangles(); print('DRESS', name, len(o.data.vertices), 'verts', len(o.data.loop_triangles), 'tris', flush=True)
for k, (Vs, Us, Fs, _) in acc.items():
    V, U, F = np.vstack(Vs), np.vstack(Us), np.vstack(Fs); tri = F[:, 2] == F[:, 3]; me = bpy.data.meshes.new(k); me.from_pydata(V.tolist(), [], [tuple(f[:3]) if t else tuple(f) for f, t in zip(F.tolist(), tri)]); l = me.uv_layers.new(name='UVMap'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', U[vi].ravel().astype(np.float32)); o = bpy.data.objects.new(k, me); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    me.shade_smooth(); m = o.modifiers.new('e', 'EDGE_SPLIT'); m.split_angle = math.radians(38); q = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = q; finish(o, k)
# ------------------------------------------------------------------------------------------------ sculpture, drapes
def lib(path, names=None):
    with bpy.data.libraries.load(path) as (a, b): b.objects = [n for n in a.objects if names is None or n in names]
    return [o for o in b.objects if o]
for o in lib(f'{G}/statues.blend'):
    n = o.name; sc.collection.objects.link(o); me = o.data
    if n == 'singers': bpy.context.view_layer.objects.active = o; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = 15000 / len(me.polygons); q = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me = q
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); l = me.uv_layers.new(name='UVMap'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); a = np.arctan2(co[:, 1], co[:, 0]); l.data.foreach_set('uv', np.c_[a * .35, co[:, 2]][vi].ravel().astype(np.float32)); finish(o, f'{n}.body')
for o in lib(f'{G}/drapes.blend'): sc.collection.objects.link(o); finish(o, f'{o.name}.linen')
# ------------------------------------------------------------------------------------------------ Poly Haven pieces: split by what the surface is made of
def tex_at(me, img_path):
    im = bpy.data.images.load(img_path, check_existing=True); w, h = im.size; px = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, im.channels); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); st = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_start', st); lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt); c = np.array([uv[s:s + t].mean(0) for s, t in zip(st, lt)]) % 1; return px[(c[:, 1] * (h - 1)).astype(int), (c[:, 0] * (w - 1)).astype(int), :3]
def split(o, name, cls):
    """cls: array with a material name per face"""
    for m in sorted(set(cls)):
        me = o.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f, c in zip(bm.faces, cls) if c != m], context='FACES'); bm.to_mesh(me); bm.free(); q = bpy.data.objects.new('t', me); sc.collection.objects.link(q)
        while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
        me.uv_layers[0].name = 'UVMap'; finish(q, f'{name}.{m}')
def ph(n): b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{ROOT}/.cache/dl/models/{n}/{n}.gltf'); return [o for o in bpy.data.objects if o not in b and o.type == 'MESH']
def fmat(o): mi = np.empty(len(o.data.polygons), int); o.data.polygons.foreach_get('material_index', mi); return np.array([m.name for m in o.data.materials])[mi]
def bake_xf(o): o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
import glob
def diff(n, k=''): f = [p for p in glob.glob(f'{ROOT}/.cache/dl/models/{n}/textures/*') if 'diff' in p.lower() and k in p.lower()]; return f[0]
o = ph('Chandelier_03')[0]; bake_xf(o); mm = fmat(o); print('chandelier mats', set(mm)); c = tex_at(o.data, diff('Chandelier_03')); gold = c[:, 0] - c[:, 2] > .06; ce = np.empty(len(o.data.polygons) * 3); o.data.polygons.foreach_get('center', ce); ce = ce.reshape(-1, 3); cls = np.where(np.array(['glass' in m for m in mm]), 'crystal', np.where(gold, 'gilt_ch', np.where((c.mean(1) > .45) & (ce[:, 2] < -.35), 'bulb', 'gilt_ch'))); split(o, 'chandelier', cls)
# where the bulbs are, so that light really comes from them
b = ce[cls == 'bulb']; print('bulb faces', len(b));
for q in ph('brass_candleholders'):
    if '02' not in q.name: bpy.data.objects.remove(q); continue
    bake_xf(q); mm = fmat(q); co = np.empty(len(q.data.vertices) * 3); q.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); off = (co.min(0) + co.max(0)) / 2; off[2] = 0; q.data.transform(Matrix.Translation(-off)); split(q, 'candelabrum', np.array(['flame' if 'flame' in m else 'wax' if 'candles' in m else 'gilt_ca' for m in mm]))
o = ph('GreenChair_01')[0]; bake_xf(o); c = tex_at(o.data, diff('GreenChair_01')); split(o, 'chair', np.where(c[:, 1] - c[:, 0] > .004, 'velvet_ch', 'gilt_co'))
o = ph('ClassicConsole_01')[0]; bake_xf(o); ce = np.empty(len(o.data.polygons) * 3); o.data.polygons.foreach_get('center', ce); ce = ce.reshape(-1, 3); split(o, 'console', np.where(ce[:, 2] > .915, 'rosso', 'gilt_cn'))
o = ph('brass_vase_03')[0]; bake_xf(o); split(o, 'vase', np.full(len(o.data.polygons), 'gilt_va'))
keep = set(done)
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o)
for me in list(bpy.data.meshes):
    if me.name not in keep: bpy.data.meshes.remove(me)
# ------------------------------------------------------------------------------------------------ who stands where
it = []; P = lambda id, mesh, az, r, z=0, **k: it.append(dict(id=id, mesh=mesh, az=az, r=r, z=z, **k))
P('heroPlinth', 'plinthA', 90, 7.72); P('hero', 'terpsichore', 90, 7.70, 1.16, turn=-90, mat='marble')
for id, m, az, mt, tn, sc_ in (('minerva', 'minerva', 112.5, 'darkbronze', -90, .95), ('polyhymnia', 'polyhymnia', 67.5, 'darkbronze', -90, 1.04), ('thalia', 'thalia', 157.5, 'marble', -90, 1.0), ('pudicity', 'pudicity', 22.5, 'marble', -90, 1.0), ('sophocles', 'sophocles', 202.5, 'marble', -90, 1.0)): P(id + 'Plinth', 'plinthB', az, 8.42); P(id, m, az, 8.42, 1.06, turn=tn, mat=mt, scale=sc_)
for id, m, az in (('homer', 'homer', 247.5), ('apollo', 'apollo', 292.5)): P(id + 'Herm', 'herm', az, 8.55); P(id, m, az, 8.55, 1.34, turn=-90, mat='marble')
for k in range(8):
    for s in (-1, 1): v = ('drapeA', 'drapeB', 'drapeA', 'drapeC')[(k * 2 + (s > 0) + (k // 3)) % 4]; P(f'drape{k}{"ab"[s > 0]}', v, (k + .5) * 45 + s * math.degrees(1.95 / 10), 9.74, 0, scale=1.031, flip=s)
    if k != 2: P(f'candle{k}', 'candelabrum', k * 45, 8.985, 1.15, scale=1.28, turn=17 * k)
    P(f'plaque{k}', 'singers', k * 45, 9.795, 3.35, turn=-90, scale=1.05, mat='marble')
for id, az in (('w', 180), ('e', 0)):
    P('console_' + id, 'console', az, 8.36, turn=-90); P('vase_' + id, 'vase', az, 8.36, .945, scale=2.7)
    for s in (-1, 1): P(f'chair_{id}{"ab"[s > 0]}', 'chair', az, 8.18, y=s * 1.28, turn=-90 + s * -9)
P('chandelier', 'chandelier', 0, 0, 10.05, scale=3.3); P('bench', 'bench', -90, 1.70, turn=0)
L = []
b = np.asarray(b) * 3.3 + [0, 0, 10.05]; a = np.arctan2(b[:, 1], b[:, 0]);
from collections import defaultdict
C = [];                                                                                          # greedy cluster of bulb faces
for q in b:
    for c in C:
        if np.linalg.norm(c[0] / c[1] - q) < .22: c[0] += q; c[1] += 1; break
    else: C.append([q.copy(), 1])
C = [c[0] / c[1] for c in C]; print('bulbs', len(C)); [L.append(dict(id=f'bulb{i}', pos=[round(float(x), 3) for x in c], w=round(2600 / len(C), 1), r=.05)) for i, c in enumerate(C)]
for k in range(8):
    if k != 2: a = k * PI / 4; L.append(dict(id=f'candle{k}', pos=[round(8.95 * math.cos(a), 3), round(8.95 * math.sin(a), 3), 2.32], w=46, r=.12))
json.dump(dict(items=it, lights=L), open(f'{ROOT}/tools/hall_dressing.json', 'w'), indent=0); print('placements', len(it), 'lights', len(L)); bpy.ops.wm.save_as_mainfile(filepath=f'{G}/dressing.blend', compress=False)
