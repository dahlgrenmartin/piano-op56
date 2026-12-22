"""Linen drapes: pleated sheets run through Blender's cloth solver until they hang and pool on the floor.
   blender -b -P tools/blender/drapes.py      -> .cache/geo/drapes.blend (local frame: x radial outwards, y along the wall, z up)"""
import bpy, math, os, sys, time, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); PI = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 24
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; ONLY = A[0].split(',') if A else None
#            name    width top  bottom  pleats  phase  tie (height, width, pull)      pool   seed
SET = [('drapeA', .74, .84, 9, .3, None, .30, 1), ('drapeB', .70, .92, 8, 1.4, None, .42, 5), ('drapeC', .78, .60, 9, 2.2, (2.35, .20, .30), .22, 9)]
NX, NZ, HT = 92, 176, 7.02
def quad(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def coll(o, t=.012): m = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = t; o.collision.cloth_friction = 30; return o
coll(quad('floor', [(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [(0, 1, 2, 3)])); coll(quad('wall', [(.26, -3, -.1), (.26, -3, 8), (.26, 3, 8), (.26, 3, -.1)], [(0, 1, 2, 3)]))
for name, w0, w1, np_, ph, tie, pool, seed in SET:
    if ONLY and name not in ONLY: continue
    rng = np.random.default_rng(seed); u = np.linspace(0, 1, NX); v = np.linspace(0, 1, NZ); U, V = np.meshgrid(u, v, indexing='ij'); L = HT + pool
    jit = np.interp(u * np_, np.arange(np_ + 1), rng.normal(0, .16, np_ + 1)); amp = .062 * (1 + .35 * np.interp(u * np_, np.arange(np_ + 1), rng.normal(0, .6, np_ + 1))).clip(.5, 1.6); wd = w0 + (w1 - w0) * V; a = U * np_ * 2 * PI + ph + jit[:, None] * 2
    if tie: g = np.exp(-((V * L - (L - tie[0])) / 1.0) ** 2); wd = wd * (1 - g) + tie[1] * g; cy = tie[2] * g
    else: cy = 0; g = 0
    Y = (U - .5) * wd + cy + .030 * np.cos(a) * .6; X = amp[:, None] * np.sin(a) * (1 - .55 * g); Z = .015 + HT + .10 - V * L; low = Z < .02; X = np.where(low, X - (.02 - Z) * .85, X); Z = np.where(low, .02 + .02 * np.sin(a) ** 2, Z)
    # hand-dressed irregularity: folds wander, open and close down the length
    def smooth(n, sx, sz, k): q = rng.normal(0, 1, (sx, sz)); a1 = np.array([np.interp(v * (sz - 1), np.arange(sz), r) for r in q]); return np.array([np.interp(u * (sx - 1), np.arange(sx), c) for c in a1.T]).T * k
    hang = np.clip(V * 2.2, 0, 1); X = X * (1 + smooth(0, 7, 6, .28) * hang) + smooth(0, 5, 5, .020) * hang + smooth(0, 24, 22, .0045) * hang; Y = Y + smooth(0, 6, 6, .022) * hang + smooth(0, 26, 24, .004) * hang + (V ** 2) * rng.normal(0, .05)
    P = np.c_[X.ravel(), Y.ravel(), Z.ravel()]; i, j = np.meshgrid(np.arange(NX - 1), np.arange(NZ - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); F = np.c_[i * NZ + j, (i + 1) * NZ + j, (i + 1) * NZ + j + 1, i * NZ + j + 1]
    o = quad(name, P, F); uvl = o.data.uv_layers.new(name='UVMap'); vi = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', vi); uvl.data.foreach_set('uv', np.c_[U.ravel() * 2.7, V.ravel() * L][vi].ravel().astype(np.float32))
    vg = o.vertex_groups.new(name='pin'); vg.add([int(q) for q in range(NX * NZ) if q % NZ < 2], 1.0, 'REPLACE')
    if tie: k0 = int((1 - tie[0] / HT) * HT / L * NZ); vg.add([int(q) for q in range(NX * NZ) if abs(q % NZ - k0) < 2], .9, 'REPLACE')
    m = o.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = 8; s.mass = .30; s.tension_stiffness = 80; s.compression_stiffness = 20; s.shear_stiffness = 8; s.bending_stiffness = .30; s.air_damping = 1.0; s.tension_damping = s.compression_damping = 12; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1
    c = m.collision_settings; c.use_collision = True; c.distance_min = .010; c.collision_quality = 2; c.use_self_collision = False;                   # self collision pumps energy into the pooled hem
    t0 = time.time()
    for f in range(1, 61): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); q = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = q; q.name = name; q.shade_smooth(); co = np.empty(len(q.vertices) * 3); q.vertices.foreach_get('co', co); co = co.reshape(-1, 3); print('DRAPE', name, len(q.vertices), np.round(co.min(0), 2), np.round(co.max(0), 2), '%.0fs' % (time.time() - t0), flush=True); sc.frame_set(1)
[bpy.data.objects.remove(bpy.data.objects[n]) for n in ('floor', 'wall')]; bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/.cache/geo/drapes.blend')
