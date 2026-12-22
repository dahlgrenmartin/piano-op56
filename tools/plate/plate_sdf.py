"""
Cast-iron plate ("harp") as a signed distance field -> marching cubes.
Working in SDF space gives genuine foundry characteristics for free: draft angles on every wall and
smooth-min fillets wherever a strut runs into the web.
"""
import sys, os; sys.path.insert(0, 'tools')
import numpy as np, math, json
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter, gaussian_filter1d
from skimage.measure import marching_cubes
from skimage.draw import polygon2mask
import scale as S

H = float(sys.argv[1]) if len(sys.argv) > 1 else 2.5     # voxel (mm)
R2 = 1.25                                                # 2D raster (mm)
OFF = 29.0
X0, X1, Y0, Y1, Z0, Z1 = -780., 780., 140., 2670., 836., 962.

nx2, ny2 = int((X1 - X0) / R2), int((Y1 - Y0) / R2)
def mask(poly): return polygon2mask((nx2, ny2), (np.asarray(poly)[:, :2] - [X0, Y0]) / R2)
def sdf2(m): return ((edt(~m) - edt(m)) * R2).astype(np.float32)          # negative inside

out = S.outline(OFF, 5.0)
strs = S.strings(); by = {n: [s for s in strs if s['n'] == n] for n in range(1, 89)}
f = lambda n: np.mean([s['f'][:2] for s in by[n]], 0); b = lambda n: np.mean([s['b2'][:2] for s in by[n]], 0)
hp = lambda n: np.mean([s['hitch'][:2] for s in by[n]], 0)

# ---- web outline: interior of rim, cut straight at the front
Yf = 204.0
poly = out[(out[:, 1] > Yf)]; poly = np.vstack([[poly[0][0], Yf], poly, [poly[-1][0], Yf]])
inside = mask(poly)

# ---- the big opening = union of the speaking-length corridors
def corridor(lo, hi, padL, padR, front=11, rear=30):
    F = np.array([f(n) for n in range(lo, hi + 1)]); B = np.array([b(n) for n in range(lo, hi + 1)])
    B = gaussian_filter1d(B, 2.0, axis=0, mode='nearest'); F = gaussian_filter1d(F, 2.0, axis=0, mode='nearest')
    dirs = B - F; dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    F = F + dirs * front; B = B + dirs * rear
    side = lambda p, d, s: p + np.array([d[1], -d[0]]) * s
    F = np.vstack([side(F[0], dirs[0], -padL), F, side(F[-1], dirs[-1], padR)])
    B = np.vstack([side(B[0], dirs[0], -padL), B, side(B[-1], dirs[-1], padR)])
    return np.vstack([F, B[::-1]])
opening = mask(corridor(1, 20, 34, 26)) | mask(corridor(21, 88, 30, 34))
# widen between bass fan and spine so the soundboard shows, keep a perimeter web
wide = mask([(-684, 330), (-684, 1900), (-612, 2030), (-420, 1700), (-420, 330)])
opening |= wide
# triangular window between tenor hitch panel and bass hitch panel (tail)
tri = mask([(-540, 2190), (-500, 2330), (-400, 2400), (-315, 2380), (-285, 2270), (-335, 2040), (-392, 1870), (-450, 1985)])
core = opening.copy(); opening |= tri
D = gaussian_filter(sdf2(opening), 17.0); D2 = gaussian_filter(sdf2(core), 4.0)
opening = (D < 0) & (gaussian_filter(sdf2(mask(corridor(21, 88, 400, 60)) | (np.add.outer(np.zeros(nx2), np.arange(ny2) * R2 + Y0) > 250)), 1.0) < 400) | (D2 < -3)
# hitch rail: under the bass strings the tenor needs iron for its pins and felt, so a rail crosses the opening there, blended into the web at both ends
h2 = lambda n: hp(n) - b(n); hr = range(18 + 3, 60); rail = np.vstack([[b(n) + h2(n) * .40 for n in hr], [hp(n) + h2(n) / np.linalg.norm(h2(n)) * 24 for n in hr][::-1]]); rail = mask(gaussian_filter1d(rail, .1, axis=0))
opening &= ~rail; near = np.clip(1 - np.maximum(sdf2(rail), 0) / 90, 0, 1); near = near * near * (3 - 2 * near)
# the bass bridge ends under the overstrung strut: room for it in the web
be = np.array(S.bridge_line(1, 20)[-1]); gx_, gy_ = np.meshgrid(np.arange(nx2) * R2 + X0, np.arange(ny2) * R2 + Y0, indexing='ij'); opening |= np.hypot(gx_ - be[0], gy_ - be[1]) < 42
s_ = sdf2(opening); O = gaussian_filter(s_, 2.0) * (1 - near) + gaussian_filter(s_, 11.0) * near              # opening sdf (neg inside opening)
I = gaussian_filter(sdf2(inside), 1.0)

# ---- round ports along the bentside
hit = np.array([hp(n) for n in range(24, 88)])
ports = []
rimc = S.outline(OFF + 62, 5.0); s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(rimc, axis=0).T))]
for s in np.arange(0, s_[-1], 92.0):
    p = np.array([np.interp(s, s_, rimc[:, 0]), np.interp(s, s_, rimc[:, 1])])
    if p[1] < 690: continue
    ports.append((p[0], p[1], 25.0))
def o_at(x, y):
    i, j = int((x - X0) / R2), int((y - Y0) / R2)
    return O[np.clip(i, 0, nx2 - 1), np.clip(j, 0, ny2 - 1)]
hd = lambda x, y: min(math.hypot(x - s['hitch'][0], y - s['hitch'][1]) for s in strs)
ports = [p for p in ports if o_at(p[0], p[1]) > p[2] + 20 and hd(p[0], p[1]) > p[2] + 16]
rim2 = S.outline(OFF + 142, 5.0); s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(rim2, axis=0).T))]
for s in np.arange(30, s_[-1], 74.0):
    p = np.array([np.interp(s, s_, rim2[:, 0]), np.interp(s, s_, rim2[:, 1])])
    if p[1] < 740 or p[0] < 40: continue
    if o_at(*p) > 19 + 26 and hd(*p) > 19 + 20: ports.append((p[0], p[1], 18.0))

# ---- struts: list of (path xy, half width, z bottom profile, z top profile)
wt = S.WEB_TOP; wb = wt - 12
def ray(p, d, L): return np.array(p) + np.array(d) * L
struts = []
def strut(p0, p1, hw, prof):     # prof: list of (t, zbot, ztop)
    struts.append((np.array(p0, float), np.array(p1, float), hw, np.array(prof, float)))
a20 = S.angle(20); d20 = np.array([math.sin(a20), math.cos(a20)])
q = np.array([S.break_x(0) + 1.0, S.STRIKE])
p0 = q - d20 * 188; p1 = q + d20 * 1700
L1 = np.linalg.norm(p1 - p0); T = lambda y: (y - 0) / L1
strut(p0, p1, 8.5, [(0, wb, wt + 14), (T(50), wb, wt + 34), (T(100), 868, 915), (T(155), 900, 942), (T(330), 903, 948), (T(550), 896, 946),
                    (T(1130), 890, 940), (T(1330), 900, 942), (T(1430), 913, 946), (T(1530), 914, 946), (T(1610), 890, 930), (T(1690), wb, 898), (T(1888), wb, wt + 8)])
kinks = []
def to_rim(q, d):
    k = 0
    while True:
        k += 5; r = q + d * k; ii = I[int((r[0] - X0) / R2), int((r[1] - Y0) / R2)]
        if ii > -14 or k > 2400: return q + d * k
A0, D0 = p0.copy(), d20.copy()
for i in (1, 2, 3):
    a = 0.5 * (S.angle(S.SECTIONS[i][1]) + S.angle(S.SECTIONS[i][1] + 1)); d = np.array([math.sin(a), math.cos(a)])
    q = np.array([S.break_x(i), S.STRIKE]); yb = max(b(S.SECTIONS[i][1])[1], b(S.SECTIONS[i][1] + 1)[1])
    p0 = q - d * (S.STRIKE - 196)
    if i == 1:                                           # dies into the overstrung strut
        M = np.array([d, -D0]).T; k = np.linalg.solve(M, A0 - q)[0]; p1 = q + d * (k + 6)
    else: p1 = q + d * (yb + 105 - S.STRIKE)
    L = np.linalg.norm(p1 - p0); t = lambda y: (y - p0[1]) / (p1[1] - p0[1])
    strut(p0, p1, 7.0, [(0, wb, wt + 3), (t(300), wb, wt + 20), (t(400), wb, 906), (t(500), wb, 921), (1, wb, 921)])
    if i > 1:
        a2 = a + math.radians({2: 17, 3: 26}[i]); d2 = np.array([math.sin(a2), math.cos(a2)]); e = to_rim(p1, d2)
        strut(p1, e, 7.0, [(0, wb, 921), (.35, wb, 912), (.8, wb, 890), (1, wb, wt + 13)]); kinks.append(p1)
    else: kinks.append(p1)

# capo d'astro bars (sections 4 and 5)
capo = []
for lo, hi in ((54, 70), (71, 88)):
    F = np.array([f(n) for n in range(lo, hi + 1)])
    capo.append((np.array([F[0][0] - 17, F[0][1]]), np.array([F[-1][0] + (17 if hi < 88 else 52), F[-1][1]]), F))

# perimeter bolts & bosses
bolts = []
rb = S.outline(OFF + 21, 4.0); s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(rb, axis=0).T))]
for s in np.linspace(0, s_[-1], 200):
    pass
cnt = 25; lo = np.interp(330, rb[:400, 1], s_[:400]); hi = s_[-1] - lo
for s in np.linspace(lo, hi, cnt):
    bolts.append((float(np.interp(s, s_, rb[:, 0])), float(np.interp(s, s_, rb[:, 1])), wt + 6.0, 'perimeter'))
for k_ in kinks[1:]: bolts.append((float(k_[0]), float(k_[1]), 921 + 4.0, 'nose'))
for x, y in ((-335, 232), (30, 232), (235, 232), (330, 232), (480, 232), (640, 232), (-690, 236), (690, 236)): bolts.append((float(x), float(y), wt + 4.0, 'front'))

def segd(p, a, b_):
    ab = b_ - a; t_ = np.clip(np.dot(np.array(p) - a, ab) / np.dot(ab, ab), 0, 1); return np.linalg.norm(np.array(p) - a - ab * t_)
ports = [p for p in ports if min(segd(p[:2], s[0], s[1]) for s in struts) > p[2] + 20]
# =============================================================================== 3D field
xs = np.arange(X0, X1, H, dtype=np.float32); ys = np.arange(Y0, Y1, H, dtype=np.float32); zs = np.arange(Z0, Z1, H, dtype=np.float32)
print('grid', len(xs), len(ys), len(zs))
def rs(a):
    from scipy.ndimage import map_coordinates
    gx, gy = np.meshgrid((xs - X0) / R2, (ys - Y0) / R2, indexing='ij'); return map_coordinates(a, [gx, gy], order=1, mode='nearest').astype(np.float32)
O_, I_ = rs(O), rs(I)
XX, YY = np.meshgrid(xs, ys, indexing='ij')
P_ = np.full_like(O_, 1e3)
for x, y, r in ports: P_ = np.minimum(P_, np.hypot(XX - x, YY - y) - r)
W_ = np.maximum(np.maximum(I_, -O_), -P_)
def smin(a, b, k): h = np.clip(k - np.abs(a - b), 0, None) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)

F3 = np.full((len(xs), len(ys), len(zs)), 50, np.float32)
draft = 0.10
# raised features baked into a top-height field (cheap 2.5D part): lip, port rings, bosses
top = np.full_like(W_, wt)
def ring(d, w, h, s=2.2): return h * 0.5 * (1 - np.tanh((np.abs(d) - w) / s))
lip = ring(I_ + 9, 8.0, 13.0, 1.6) * np.clip((YY - 250) / 60, 0, 1); top += lip
top += ring(P_ - 6.5, 4.6, 4.5, 1.3)
bz = np.zeros_like(top)
for x, y, z, k in [b for b in bolts if b[3] != 'nose']: bz = np.maximum(bz, 6.0 * 0.5 * (1 - np.tanh((np.hypot(XX - x, YY - y) - 15.0) / 1.4)))
top = np.maximum(top, wt + bz + 0 * lip)
# agraffe ridge
Fl = np.array([f(n) for n in range(1, 54)]); 
for lo, hi in ((1, 20), (21, 37), (38, 53)):
    F = np.array([f(n) for n in range(lo, hi + 1)]); yl = np.interp(XX, F[:, 0], F[:, 1]); m = (XX > F[0, 0] - 12) & (XX < F[-1, 0] + 12)
    top = np.maximum(top, np.where(m, wt + ring(YY - yl, 7.0, 3.0 if lo > 20 else 10.0, 1.5), 0))
top = gaussian_filter(top, .55)
for k, z in enumerate(zs):
    dz = np.maximum(z - top, wb - z); w = W_ + (z - wt) * draft
    F3[:, :, k] = np.minimum(np.maximum(w, dz), 0) + np.hypot(np.maximum(w, 0), np.maximum(dz, 0)) - 0.8

def bar(p0, p1, hw, prof, k=16.0, waist=0.45):
    d = p1 - p0; L = np.linalg.norm(d); d = d / L; n = np.array([d[1], -d[0]]); pad = 40
    lo = np.minimum(p0, p1) - pad; hi = np.maximum(p0, p1) + pad
    i0, i1 = np.searchsorted(xs, [lo[0], hi[0]]); j0, j1 = np.searchsorted(ys, [lo[1], hi[1]])
    X, Y = XX[i0:i1, j0:j1], YY[i0:i1, j0:j1]; u = (X - p0[0]) * d[0] + (Y - p0[1]) * d[1]; v = (X - p0[0]) * n[0] + (Y - p0[1]) * n[1]
    tt = np.linspace(0, 1, 400); zb = gaussian_filter1d(np.interp(tt, prof[:, 0], prof[:, 1]), 7, mode='nearest'); zt = gaussian_filter1d(np.interp(tt, prof[:, 0], prof[:, 2]), 7, mode='nearest')
    B, Tt = np.interp(u / L, tt, zb), np.interp(u / L, tt, zt)
    e = np.maximum(-u, u - L)
    for kz, z in enumerate(zs):
        zc = np.clip((z - B) / np.maximum(Tt - B, 1), 0, 1)
        half = hw * (1.0 - waist * np.sin(np.pi * np.clip(zc, 0, 1)) ** 0.8 * (Tt - B > 24)) + (1 - zc) * 1.5
        a = np.maximum(np.abs(v) - half, e); c = np.maximum(z - Tt, B - z)
        s = np.minimum(np.maximum(a, c), 0) + np.hypot(np.maximum(a, 0), np.maximum(c, 0)) - 1.6
        F3[i0:i1, j0:j1, kz] = smin(F3[i0:i1, j0:j1, kz], s.astype(np.float32), k)
for s in struts: bar(*s)
for a, c, F in capo:
    d = c - a; X = XX; yl = np.interp(X, F[:, 0], F[:, 1]); 
    i0, i1 = np.searchsorted(xs, [a[0] - 20, c[0] + 20]); j0, j1 = np.searchsorted(ys, [min(F[:, 1]) - 50, max(F[:, 1]) + 50])
    for kz, z in enumerate(zs):
        v = YY[i0:i1, j0:j1] - yl[i0:i1, j0:j1]; ex = np.maximum(a[0] - X[i0:i1, j0:j1], X[i0:i1, j0:j1] - c[0])
        zb = S.ZS + 1.2
        half = np.clip((z - zb) * 0.85, 0.6, 11.0) + 0 * v
        dd = np.maximum(np.maximum(np.abs(v + 1) - half, ex), np.maximum(z - (zb + 32), zb - z))
        F3[i0:i1, j0:j1, kz] = smin(F3[i0:i1, j0:j1, kz], dd.astype(np.float32), 6.0)
for x, y in kinks[1:]:
    r = np.hypot(XX - x, YY - y) - 15.0
    for kz, z in enumerate(zs):
        dd = np.maximum(r, z - 925.0); F3[:, :, kz] = smin(F3[:, :, kz], np.maximum(dd, wb - z).astype(np.float32), 10.0)
# keep every string free of iron: subtract thin capsules around speaking lengths near the capo/agraffe line
F3[0] = F3[-1] = 50; F3[:, 0] = F3[:, -1] = 50; F3[:, :, 0] = F3[:, :, -1] = 50
F3 = gaussian_filter(F3, 0.6)
v, t, nrm, _ = marching_cubes(F3, 0.0, spacing=(H, H, H)); v = v + [X0, Y0, Z0]
print('mesh', v.shape, t.shape)
os.makedirs('.cache/geo', exist_ok=True)
np.savez('.cache/geo/plate.npz', v=v.astype(np.float32), t=t[:, ::-1].astype(np.int32) if False else t.astype(np.int32), n=nrm.astype(np.float32))
json.dump(dict(bolts=bolts, ports=ports, struts=[[*s[0], *s[1]] for s in struts]), open('.cache/geo/plate.json', 'w'))

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
hgt = np.where(F3 < 0, zs[None, None], 0).max(2); hgt[hgt == 0] = np.nan
gy, gx = np.gradient(np.nan_to_num(hgt, nan=840)); sh = np.clip(.6 + (-gx * .5 + gy * .5) * .25, 0, 1); sh[np.isnan(hgt)] = np.nan
plt.figure(figsize=(11, 18)); plt.imshow(sh.T, origin='lower', extent=[X0, X1, Y0, Y1], cmap='copper', vmin=0, vmax=1)
for s in strs: p = np.array([s['pin'], s['f'], s['b1'], s['b2'], s['hitch']]); plt.plot(p[:, 0], p[:, 1], 'k', lw=.3)
plt.plot(*S.outline().T, 'k'); plt.tight_layout(); plt.savefig('.cache/plate.png', dpi=60)
