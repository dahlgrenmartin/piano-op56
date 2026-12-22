"""Directional ambient-visibility volume (SH L1) around the assembled piano + floor contact shadow. Ray-cast on a BVH."""
import bpy, json, math, os, numpy as np, time
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
bpy.ops.wm.open_mainfile(filepath=f'{ROOT}/.cache/geo/piano.blend'); D = json.load(open(f'{ROOT}/.cache/geo/piano.json')); src = {o.name: o for o in bpy.data.objects}
use = 'rimOuter rimInner keybed keySlip keyBlock fallboard stretcher deskTray lidMain lidFlap leg lyreTop lyreArms lyreBox soundboard beams crossBlock pinblock plate kfFront kfBalance kfBack hammerRail wippenRail caster casterWheel damperRail'.split()
G = D['rig']; hinge = Vector((G['hinge'][0], 0, G['hinge'][1])) / 1000; RL = Matrix.Translation(hinge) @ Matrix.Rotation(-math.radians(G['open']), 4, 'Y') @ Matrix.Translation(-hinge); fa = Vector((0, *G['flap'])) / 1000; RF = Matrix.Translation(fa) @ Matrix.Rotation(math.pi, 4, 'X') @ Matrix.Translation(-fa)
V, F = [], []
def addm(o, M):
    b = len(V); V.extend([M @ v.co for v in o.data.vertices]); F.extend([[i + b for i in p.vertices] for p in o.data.polygons])
m = src['plate'].modifiers.new('d', 'DECIMATE'); m.ratio = .06; dg = bpy.context.evaluated_depsgraph_get(); src['plate'].data = bpy.data.meshes.new_from_object(src['plate'].evaluated_get(dg)); src['plate'].modifiers.clear()
def put(names):
    for n in names:
        for i in D['inst'][n]:
            M = Matrix.Translation(i['p']); M = M @ Quaternion((i['q'][3], *i['q'][:3])).to_matrix().to_4x4() if 'q' in i else M
            g = D['parts'][n]['group']; M = RL @ (RF if g == 'lidFlap' else Matrix()) @ M if g in ('lid', 'lidFlap') else M; addm(src[n], M)
put(use)
# keyboard as one slab so light does not leak between the key sticks
def slab(x0, x1, y0, y1, z0, z1):
    b = len(V); V.extend([Vector((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]); F.extend([[b + i for i in f] for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))])
slab(-.611, .611, .002, .5, .713, .732)
TP = BVHTree.FromPolygons(V, F); nV, nF = len(V), len(F); put('benchLeg benchRail benchRailSide benchRing benchBoard benchSeat benchKnob benchShoe benchGlide'.split())       # the piano alone, the bench alone, and both
TB = BVHTree.FromPolygons(V[nV:], [[k - nV for k in f] for f in F[nF:]]); T = BVHTree.FromPolygons(V, F); print('bvh', len(F), flush=True)
def fib(n): i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** .5) * i; return np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]
t0 = time.time(); lo, hi = np.array([-.86, -.70, .0]), np.array([.86, 2.74, 1.08]); N = (64, 129, 44); dirs = fib(96); vd = [Vector(d) for d in dirs]; out = np.zeros((*N, 4), np.float32); bad = np.zeros(N, bool)
xs, ys, zs = [lo[a] + (np.arange(N[a]) + .5) / N[a] * (hi[a] - lo[a]) for a in range(3)]; rc = T.ray_cast
for i, x in enumerate(xs):
    for j, y in enumerate(ys):
        for k, z in enumerate(zs):
            p = Vector((x, y, z)); s = 0; sx = sy = sz = 0.0; b = 0
            for d in vd:
                l, nn, _, _ = rc(p, d, 4.0)
                if l is None: s += 1; sx += d.x; sy += d.y; sz += d.z
                elif nn.dot(d) > 0: b += 1
            out[i, j, k] = (s, sx, sy, sz); bad[i, j, k] = b > 24
    if i % 16 == 0: print(i, time.time() - t0, flush=True)
out /= len(vd)                                           # vis(n) ~ c0 + 2 * dot(c1, n)  (cos-lobe reconstruction)
for it in range(6):                                      # push valid visibility into solid voxels
    if not bad.any(): break
    a = np.zeros_like(out); w = np.zeros(N)
    for ax in range(3):
        for s in (-1, 1): ok = ~np.roll(bad, s, ax); a += np.roll(out, s, ax) * ok[..., None]; w += ok
    fix = bad & (w > 0); out[fix] = a[fix] / w[fix][:, None]; bad &= ~fix
q = out.copy(); q[..., 1:] = q[..., 1:] * .5 * 2 + .5; q = (np.clip(q, 0, 1) * 255 + .5).astype(np.uint8); OUT = os.path.join(ROOT, os.environ.get('ASSETS', 'public/assets'))
q.transpose(2, 1, 0, 3).tofile(f'{OUT}/occ.bin'); json.dump(dict(n=N, lo=lo.tolist(), hi=hi.tolist()), open(f'{ROOT}/.cache/geo/occ.json', 'w')); print('volume', time.time() - t0, flush=True)
W, H = 224, 288; x0, x1, y0, y1 = -2.0, 2.0, -1.2, 3.9; h = fib(260); h = [Vector(d) for d in h if d[2] > .02]; ws = sum(d.z for d in h); im = np.zeros((H, W), np.float32)
for j in range(H):
    for i in range(W):
        p = Vector((x0 + (i + .5) / W * (x1 - x0), y0 + (j + .5) / H * (y1 - y0), .002)); im[j, i] = sum(d.z for d in h if TP.ray_cast(p, d, 6.0)[0] is None and TB.ray_cast(p, d, .13)[0] is None) / ws             # the bench is in the baked light already, save for the last hand's breadth above the floor
im.tofile(f'{ROOT}/.cache/geo/floorao.f32'); print('floor', im.min(), im.max(), time.time() - t0)
