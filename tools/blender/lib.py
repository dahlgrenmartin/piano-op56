"""Tiny CAD kernel on top of Blender. All authoring in mm; meshes are stored in metres."""
import bpy, bmesh, math, json, numpy as np
from mathutils import Vector, Matrix, Quaternion
MM = 0.001
PARTS = {}          # name -> dict(mat, group, label)
INST = {}           # name -> list of instances

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def new_mesh(name, V, F, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.validate(); me.update()
    if uv is not None:
        l = me.uv_layers.new(name='UVMap'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi)
        l.data.foreach_set('uv', np.asarray(uv, float)[vi].ravel())
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob

def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    old = ob.data; ob.modifiers.clear()
    if ob.type != 'MESH':
        nm = ob.name; bpy.data.objects.remove(ob); ob = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(ob)
    else: ob.data = me
    return ob

def bevel(ob, w, seg=2, ang=35, harden=False):
    m = ob.modifiers.new('b', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(ang); m.use_clamp_overlap = True
    m.miter_outer = 'MITER_ARC' if seg > 1 else 'MITER_SHARP'
    return apply_mods(ob)

def box(name, size, center=(0, 0, 0), bev=0.0, seg=2):
    sx, sy, sz = [s / 2 for s in size]; cx, cy, cz = center
    V = [(cx + x * sx, cy + y * sy, cz + z * sz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = new_mesh(name, V, F); return bevel(ob, bev, seg) if bev else ob

_PL = {'xy': lambda a, b, c: (a, b, c), 'yz': lambda a, b, c: (c, a, b), 'xz': lambda a, b, c: (a, -c, b)}
def extrude(name, loops, depth, bev=0.5, res=2, plane='yz', center=0.0):
    """Extrude 2D loops (first = outer, rest = holes; handled by Blender's curve filler) with a rounded edge."""
    if not isinstance(loops[0][0], (tuple, list, np.ndarray)): loops = [loops]
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH' if depth > 0 else 'FRONT'
    cu.extrude = max(depth / 2 - bev, 0); cu.bevel_depth = bev; cu.bevel_resolution = res; cu.offset = -bev
    for L in loops:
        sp = cu.splines.new('POLY'); sp.points.add(len(L) - 1); sp.points.foreach_set('co', np.array([(p[0], p[1], 0, 1) for p in L], float).ravel()); sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob); ob = apply_mods(ob)
    me = ob.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    out = np.array(_PL[plane](co[:, 0], co[:, 1], co[:, 2] + center)).T; me.vertices.foreach_set('co', out.ravel()); weld(ob, 1e-3); return ob

def weld(ob, d=1e-3):
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d); bmesh.ops.dissolve_degenerate(bm, dist=d * .1, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); return ob

def lathe(name, prof, seg=24, axis='z', center=(0, 0, 0), close=True):
    """prof: [(r, h)] bottom->top."""
    V, F = [], []; n = len(prof)
    for i in range(seg):
        a = 2 * math.pi * i / seg; c, s = math.cos(a), math.sin(a)
        for r, h in prof:
            p = (r * c, r * s, h) if axis == 'z' else (h, r * c, r * s) if axis == 'x' else (r * s, h, r * c)
            V.append((p[0] + center[0], p[1] + center[1], p[2] + center[2]))
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1): F.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    ob = new_mesh(name, V, F); weld(ob, 1e-4); return ob

def rprof(pts, r=0.6, seg=3):
    """round the interior corners of an open (r,h) profile"""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        A, B, C = map(np.array, ((a[0], a[1]), (b[0], b[1]), (c[0], c[1]))); u, v = A - B, C - B; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-6 or lv < 1e-6: continue
        d = min(r, lu * .45, lv * .45); p, q = B + u / lu * d, B + v / lv * d
        for t in np.linspace(0, 1, seg + 1): out.append(tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * B + t * t * q))
    out.append(pts[-1]); return out

def frames(P, closed=False):
    P = np.asarray(P, float); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    n = np.cross(T[0], [0, 0, 1.0]); n = n if np.linalg.norm(n) > 1e-3 else np.cross(T[0], [1.0, 0, 0]); n /= np.linalg.norm(n); Ns = [n]
    for i in range(1, len(P)):
        v = Ns[-1] - T[i] * np.dot(Ns[-1], T[i]); Ns.append(v / np.linalg.norm(v))
    N = np.array(Ns); return P, T, N, np.cross(T, N)

def tube(name, P, r, seg=8, closed=False, caps=True):
    P, T, N, B = frames(P, closed); r = np.broadcast_to(np.asarray(r, float), (len(P),)); V, F = [], []
    for i in range(len(P)):
        for k in range(seg):
            a = 2 * math.pi * k / seg; V.append(P[i] + (N[i] * math.cos(a) + B[i] * math.sin(a)) * r[i])
    m = len(P)
    for i in range(m if closed else m - 1):
        for k in range(seg): F.append((i * seg + k, i * seg + (k + 1) % seg, ((i + 1) % m) * seg + (k + 1) % seg, ((i + 1) % m) * seg + k))
    if caps and not closed: F.append(tuple(range(seg))[::-1]); F.append(tuple((m - 1) * seg + k for k in range(seg)))
    ob = new_mesh(name, V, F); weld(ob, 1e-5); return ob

def loft(name, rings, cap=True, closed=False):
    """rings: list of (k,3) arrays with the same count."""
    k = len(rings[0]); V = np.vstack(rings); F = []; m = len(rings)
    for i in range(m if closed else m - 1):
        i2 = (i + 1) % m
        for j in range(k): F.append((i * k + j, i * k + (j + 1) % k, i2 * k + (j + 1) % k, i2 * k + j))
    if cap and not closed: F.append(tuple(range(k))[::-1]); F.append(tuple((m - 1) * k + j for j in range(k)))
    ob = new_mesh(name, V, F); weld(ob, 1e-4); return ob

def bez(p0, p1, p2, p3, n=12): t = np.linspace(0, 1, n)[:, None]; p0, p1, p2, p3 = map(lambda p: np.array(p, float), (p0, p1, p2, p3)); return (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t * t * (1 - t) * p2 + t ** 3 * p3
def crom(P, n=8, closed=False):
    P = np.asarray(P, float); m = len(P); out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = (P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]) if closed else (P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, m - 1)])
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    if not closed: out.append(P[-1])
    return np.array(out)
def arc(cx, cy, r, a0, a1, n=8): return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]
def rrect(x0, y0, x1, y1, r, n=5): return arc(x1 - r, y0 + r, r, -90, 0, n) + arc(x1 - r, y1 - r, r, 0, 90, n) + arc(x0 + r, y1 - r, r, 90, 180, n) + arc(x0 + r, y0 + r, r, 180, 270, n)
def circ(cx, cy, r, n=16): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

def join(name, obs):
    bm = bmesh.new()
    for o in obs: bm.from_mesh(o.data)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for o in obs: bpy.data.objects.remove(o)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob

def boolean(ob, cutters, op='DIFFERENCE'):
    for c in cutters:
        m = ob.modifiers.new('x', 'BOOLEAN'); m.object = c; m.operation = op; m.solver = 'EXACT'; ob = apply_mods(ob); bpy.data.objects.remove(c)
    return ob

def xform(ob, M):
    ob.data.transform(M); return ob
def move(ob, v): return xform(ob, Matrix.Translation(Vector(v)))
def rot(ob, ang, axis, about=(0, 0, 0)):
    a = Vector(about); return xform(ob, Matrix.Translation(a) @ Matrix.Rotation(math.radians(ang), 4, axis) @ Matrix.Translation(-a))

def thread(name, r, pitch, z0, z1, depth=0.28, seg=10, tip=True):
    """real helical V-thread, z0 (bottom/tip) .. z1 (top)."""
    pat = [0.0, 1.0, 1.0, 0.0]; q = len(pat); dz = pitch / q; rows = int(math.ceil((z1 - z0) / dz)) + q; V = []; F = []
    for k in range(-q, rows + 1):
        for i in range(seg):
            a = 2 * math.pi * i / seg; z = z0 + k * dz + pitch * i / seg; zc = min(max(z, z0), z1)
            rr = r * (1 - depth * (1 - pat[k % q]))
            if tip: rr *= min(1.0, 0.08 + (zc - z0) / (2.2 * pitch))
            if zc >= z1 - 1e-6: rr = r * .98
            V.append((rr * math.cos(a), rr * math.sin(a), zc))
    R = rows + 1 + q; idx = lambda k, i: (k + (q if i >= seg else 0)) * seg + (i % seg)
    for k in range(R - 1 - q):
        for i in range(seg): F.append((idx(k, i), idx(k, i + 1), idx(k + 1, i + 1), idx(k + 1, i)))
    ob = new_mesh(name, V, F); weld(ob, 1e-4); return ob

def screw(name, head_r, head_h, shank_r, length, style='oval', pitch=1.2, slot=None):
    """Slotted wood screw. Origin = underside of head, axis +z out of the material. Head first, then thread (runtime can cull the thread)."""
    if style == 'oval':  prof = [(0, 0), (head_r * .96, 0), (head_r, head_h * .16)] + [(head_r * math.cos(t), head_h * (.16 + .84 * math.sin(t))) for t in np.linspace(.12, math.pi / 2, 7)]
    elif style == 'cheese': prof = rprof([(0, 0), (head_r, 0), (head_r, head_h), (0, head_h)], head_h * .22)
    elif style == 'csk': prof = [(0, -head_h * .9), (shank_r, -head_h * .9), (head_r, 0), (head_r * .9, head_h * .16), (head_r * .5, head_h * .26), (0, head_h * .3)]
    h = lathe(name + '_h', prof, 36 if head_r > 6 else 24); sw = slot or head_r * .24; top = max(p[1] for p in prof)
    h = boolean(h, [box('cut', (head_r * 3, sw, top * .9), (0, 0, top * (1.0 if style != 'csk' else 1.1)))])
    t = thread(name + '_t', shank_r, pitch, -length, -length * .32, seg=9); s = lathe(name + '_s', [(shank_r * .98, -length * .33), (shank_r * .98, 0.05)], 10)
    n_head = len(h.data.polygons); ob = join(name, [h, t, s]); ob['headFaces'] = n_head; return ob

def text(name, body, font, size, extr=0.8, bev=0.25, align='CENTER', spacing=1.0, res=4):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = bpy.data.fonts.load(font, check_existing=True); cu.size = size; cu.extrude = extr / 2; cu.bevel_depth = bev; cu.bevel_resolution = 1
    cu.align_x = align; cu.align_y = 'CENTER'; cu.space_character = spacing; cu.resolution_u = res; cu.offset = -bev * .4
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob); ob = apply_mods(ob); return weld(ob, 1e-4)

def box_uv(ob, grain='y', scale=MM, rot=0.0):
    """dominant-axis projection in metres; U runs along the grain."""
    me = ob.data; g = 'xyz'.index(grain)
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    nl = len(me.loops); vi = np.empty(nl, int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]
    ls = np.empty(len(me.polygons), int); lt = np.empty_like(ls); me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt)
    pn = np.empty(len(ls) * 3); me.polygons.foreach_get('normal', pn); ax = np.abs(pn.reshape(-1, 3)).argmax(1); axl = np.zeros(nl, int)
    order = np.repeat(np.arange(len(ls)), lt); pos = np.concatenate([np.arange(a, a + b) for a, b in zip(ls, lt)]) if len(ls) else np.array([], int); axl[pos] = ax[order]
    o = [a for a in range(3) if a != g]; uv = np.zeros((nl, 2)); uv[:, 0] = co[:, g]
    uv[:, 1] = np.where(axl == o[0], co[:, o[1]], co[:, o[0]]); e = axl == g      # end grain: rotate into the cross plane
    uv[e, 0] = co[e, o[0]]; uv[e, 1] = co[e, o[1]]
    if rot: c, s = math.cos(rot), math.sin(rot); uv = np.c_[uv[:, 0] * c - uv[:, 1] * s, uv[:, 0] * s + uv[:, 1] * c]
    me.uv_layers[0].data.foreach_set('uv', (uv * scale).ravel())

def outward(me):
    """sweeps and lathes can come out inside out: turn every closed shell of negative volume (face order stays)"""
    bm = bmesh.new(); bm.from_mesh(me); seen = set(); turn = []
    for f0 in bm.faces:
        if f0 in seen: continue
        st, shell = [f0], []; seen.add(f0)
        while st:
            f = st.pop(); shell.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        if any(len(e.link_faces) == 1 for f in shell for e in f.edges): continue
        o = shell[0].verts[0].co.copy(); vol = 0
        for f in shell:
            v = [x.co - o for x in f.verts]; vol += sum(v[0].dot(v[i].cross(v[i + 1])) for i in range(1, len(v) - 1))
        if vol < 0: turn += shell
    if turn: bmesh.ops.reverse_faces(bm, faces=turn); bm.to_mesh(me)
    bm.free(); return len(turn)

def part(ob, name, mat, group, label='', grain='y', sharp=38, wn=True, uv=True, inst=None, uvrot=0.0):
    """finalise: normals, uv, metres, registry."""
    ob.name = name; me = ob.data; me.name = name
    if outward(me): print('turned outwards:', name)
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
    if uv: box_uv(ob, grain, rot=uvrot)
    if wn:
        m = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 80; hf = ob.get('headFaces'); ob = apply_mods(ob); ob.data.name = name
        if hf: ob['headFaces'] = hf
    ob.data.transform(Matrix.Scale(MM, 4)); PARTS[name] = dict(mat=mat, group=group, label=label, headFaces=int(ob.get('headFaces', 0)))
    INST[name] = inst if inst is not None else [dict(p=[0, 0, 0])]; return ob
def I(p, q=None, s=None, n=0, **k):
    d = dict(p=[round(float(v) * MM, 6) for v in p])
    if q is not None: d['q'] = [round(float(v), 6) for v in (q.x, q.y, q.z, q.w)]
    if s is not None: d['s'] = [round(float(v), 5) for v in (s if hasattr(s, '__len__') else (s, s, s))]
    if n: d['n'] = int(n)
    d.update(k); return d
def qdir(d, up=(0, 0, 1)):   # rotate +z onto d
    return Vector((0, 0, 1)).rotation_difference(Vector(d).normalized())
def qx(deg): return Quaternion((1, 0, 0), math.radians(deg))
def qz(deg): return Quaternion((0, 0, 1), math.radians(deg))
