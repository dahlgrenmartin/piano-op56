"""Wear map for the cast plate: R polished edges, G occlusion, B grime (corners, halos round pins and bolts).  -> .cache/tex2/plate_mask.png"""
import OpenEXR, numpy as np, cv2, json, os
f = OpenEXR.File('.cache/geo/plate_pass.exr'); ch = {k: v.pixels for p in f.parts for k, v in p.channels.items()}; g = lambda n: ch[n] if n in ch else None
z = 3 - g('ViewLayer.Depth.Z').astype(np.float32); hole = z < .5; n = np.dstack([g('ViewLayer.Normal.' + c) for c in 'XYZ']).astype(np.float32); ao = g('ViewLayer.Ambient Occlusion'); ao = (ao[..., 0] if ao.ndim == 3 else ao).astype(np.float32); print('plate z', z[~hole].min(), z[~hole].max(), 'hole share', hole.mean())
z[hole] = z[~hole].min() - .02; mm = 4096 / 2530.; B = lambda a, s: cv2.GaussianBlur(a, (0, 0), s * mm); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# convex edges at three radii (mm): height above the local mean, limited so that tall ribs do not swamp small ones
edge = np.zeros_like(z); cav = np.zeros_like(z)
for s, k in ((.9, .10), (2.0, .22), (4.5, .5)): d = np.clip((z - B(z, s)) * 1000, -4, 4); edge = np.maximum(edge, ss(.35, 1.6, d / k * .5) * (.55 + .45 * (s < 3))); cav = np.maximum(cav, ss(.3, 2.2, -d / k * .5))
flat = n[..., 2]; edge *= ss(.15, .6, flat); edge[hole] = 0
# grime gathers where things stand on the plate
J = json.load(open('.cache/geo/piano.json', encoding='utf-8')); H, W = z.shape; dots = np.zeros((H, W), np.uint8); PX = (-.80, .14, 1.8975, 2.53)
def P(x, y): return int((x - PX[0]) / PX[2] * W), int(H - (y - PX[1]) / PX[3] * H)
def org(m):
    return tuple(m['p'][:2])
k0 = next(iter(J['inst'].values()))[0]; print('instance sample', str(k0)[:160])
halo = np.zeros((H, W), np.float32)
for name, r in (('tuningPin', 4.4), ('plateBolt', 9.5), ('agraffe', 5.5), ('hitchPin', 2.6)):
    d = np.ones((H, W), np.uint8)
    for m in J['inst'][name]: x, y = org(m); s = .001 if abs(x) > 5 or abs(y) > 5 else 1; cv2.circle(d, P(x * s, y * s), max(1, int(r * mm)), 0, -1)
    halo = np.maximum(halo, np.exp(-cv2.distanceTransform(d, cv2.DIST_L2, 5) / mm / (3.2 if r > 4 else 2.0)))
rng = np.random.default_rng(4); nz = sum(cv2.resize(rng.random((max(2, H // q), max(2, W // q))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * w for q, w in ((160, .5), (40, .3), (10, .2)))
grime = np.clip(.75 * cav + .9 * (1 - ao) ** 1.3 + .65 * halo, 0, 1) * (.45 + .8 * ss(.25, .75, nz)); grime = np.clip(B(grime, .4), 0, 1); edge = np.clip(edge * (.35 + .95 * ss(.3, .62, np.roll(nz, 333, 1))), 0, 1)
os.makedirs('.cache/tex2', exist_ok=True); out = np.dstack([edge, ao, grime]); cv2.imwrite('.cache/tex2/plate_mask.png', (np.clip(out, 0, 1) * 255).astype(np.uint8)[..., ::-1]); np.save('.cache/tex2/plate_h.npy', z)
v = (np.clip(out, 0, 1) * 255).astype(np.uint8); a = cv2.resize(v, (768, 1024), interpolation=cv2.INTER_AREA); c = v[2700:3724, 500:1268]; cv2.imwrite('.cache/x.png', np.hstack([a, c])[..., ::-1])
