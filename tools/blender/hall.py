"""
Marble rotunda: 16 Corinthian columns, ambulatory with 8 arched windows + 8 niches, coffered dome and oculus.
Everything is generated; lighting is baked per vertex (dense, seam-free) plus a planar floor lightmap and two HDR probes.
  blender -b -P hall.py -- [spp] [probe_spp]
Units: metres. Hall axis = origin, z up.
"""
import bpy, bmesh, math, sys, os, numpy as np, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SPP = int(A[0]) if A else 64; PSPP = int(A[1]) if len(A) > 1 else 64
bpy.ops.wm.read_factory_settings(use_empty=True); rng = np.random.default_rng(7); PI = math.pi
R1, R2, ZC, ZE, ZD = 8.2, 11.4, 6.5, 7.75, 9.1      # column ring, wall, capital top, entablature top, dome spring
NB = 16; NW = 8
acc = {}
def add(mat, V, F, UV, orient='out', ref=None):
    V, UV, F = np.asarray(V, float), np.asarray(UV, float), np.asarray(F, int)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; d = V[F[:, 3]] if F.shape[1] == 4 else a
    n = np.cross(c - a, (d - b) if F.shape[1] == 4 else (b - a) * -1); cen = (a + b + c + d) / 4
    r = V.mean(0) if ref is None else np.asarray(ref, float); s = np.einsum('ij,ij->', n, cen - r)
    if (s < 0) == (orient == 'out'): F = F[:, ::-1]
    M = acc.setdefault(mat, [[], [], [], 0]); M[0].append(V); M[1].append(UV)
    if F.shape[1] == 3: F = np.c_[F, F[:, 2]]
    M[2].append(F + M[3]); M[3] += len(V)
def grid_faces(nu, nv, cu=False):
    i, j = np.meshgrid(np.arange(nu if cu else nu - 1), np.arange(nv - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); i2 = (i + 1) % nu; return np.c_[i * nv + j, i2 * nv + j, i2 * nv + j + 1, i * nv + j + 1]
def rotz(V, a): c, s = math.cos(a), math.sin(a); V = np.asarray(V, float); return np.c_[V[:, 0] * c - V[:, 1] * s, V[:, 0] * s + V[:, 1] * c, V[:, 2]]
def revolve(mat, prof, seg, center=(0, 0, 0), t0=0, t1=2 * PI, orient='out', ref=None, uvo=(0, 0), ru=None):
    prof = np.array(prof, float); full = abs(t1 - t0 - 2 * PI) < 1e-6; n = seg + 1; th = np.linspace(t0, t1, n); s = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]
    T, K = np.meshgrid(th, np.arange(len(prof)), indexing='ij'); r, z = prof[K, 0], prof[K, 1]; V = np.c_[(r * np.cos(T)).ravel(), (r * np.sin(T)).ravel(), z.ravel()] + center
    UV = np.c_[(T * (ru or max(prof[:, 0].mean(), .05))).ravel() + uvo[0], s[K].ravel() + uvo[1]]; add(mat, V, grid_faces(n, len(prof)), UV, orient, ref)
def prof_round(P, r=.01, n=3):
    P = [P[0]] + [q for p, q in zip(P, P[1:]) if math.hypot(q[0] - p[0], q[1] - p[1]) > 1e-5]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        a, b, c = map(np.array, (a, b, c)); u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); d = min(r, lu * .45, lv * .45); p, q = b + u / lu * d, b + v / lv * d
        out += [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q) for t in np.linspace(0, 1, n)]
    return out + [P[-1]]
def subdiv(P, m):  # subdivide long profile segments
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        k = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / m))); out += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(1, k + 1)]
    return out
def torus_p(r, z0, z1, bulge, n=9): c, h = (z0 + z1) / 2, (z1 - z0) / 2; return [(r + bulge * math.cos(t), c + h * math.sin(t)) for t in np.linspace(-PI / 2, PI / 2, n)]
def cove_p(r0, z0, r1, z1, n=8, inv=False): return [((r0 + (r1 - r0) * (1 - math.cos(t))) if not inv else (r0 + (r1 - r0) * math.sin(t)), z0 + (z1 - z0) * (math.sin(t) if not inv else 1 - math.cos(t))) for t in np.linspace(0, PI / 2, n)]
def rbox(mat, c, size, ang=0, sub=(1, 1, 1), bev=.008, uvo=None, frame=None):
    """axis box with small chamfers; local x=radial, y=tangent"""
    sx, sy, sz = np.array(size) / 2; uvo = rng.random(2) * 5 if uvo is None else uvo
    for ax in range(3):
        for sg in (-1, 1):
            o = [a for a in range(3) if a != ax]; hs = [sx, sy, sz]; nu, nv = sub[o[0]] + 3, sub[o[1]] + 3
            f = lambda h, m: np.r_[-h, np.linspace(-h + bev, h - bev, m - 2), h]; u, v = f(hs[o[0]], nu), f(hs[o[1]], nv); U, W = np.meshgrid(u, v, indexing='ij')
            P = np.zeros((nu * nv, 3)); P[:, o[0]] = U.ravel(); P[:, o[1]] = W.ravel(); ed = (np.abs(P[:, o[0]]) >= hs[o[0]] - 1e-9) | (np.abs(P[:, o[1]]) >= hs[o[1]] - 1e-9); P[:, ax] = sg * (hs[ax] - bev * ed)
            uv = np.c_[P[:, o[0]], P[:, o[1]]] + uvo; uv = uv if ax != 2 else uv[:, ::-1]
            d = np.zeros(3); d[ax] = -sg * 10; Q = P + 0; F = grid_faces(nu, nv)
            Q = rotz(Q + np.array([c[0], 0, c[2]]) + np.array([0, c[1], 0]), ang); ref = rotz(np.array([[c[0], c[1], c[2]]]), ang)[0]; add(mat, Q, F, uv, 'out', ref)

def ss(a, b, t): t = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
# =============================================================================== capital (Corinthian)
def leaf(z0, h, r0, w, ang, curl, lob=5, nu=20, nv=13, bell=None):
    u = np.linspace(0, 1, nu); v = np.linspace(-1, 1, nv); U, W = np.meshgrid(u, v, indexing='ij')
    prof = np.where(U < .55, .80 + .35 * np.sin(U / .55 * PI / 2) , 1.15 * np.cos(np.clip((U - .55) / .45, 0, 1) * PI / 2 * .93) ** .62)
    ser = 1 - .26 * np.abs(np.sin(U * lob * PI + .4)) ** 1.2 * np.abs(W) ** 3 * (U < .98); wd = w * prof * ser
    zz = z0 + h * (np.sin(np.clip(U, 0, .84) / .84 * PI / 2) ** .92 - np.clip(U - .84, 0, 1) * 1.05)
    rr = bell(zz) + .012 + curl * np.clip((U - .42) / .58, 0, 1) ** 2.3
    ridge = .016 * np.exp(-(W / .13) ** 2) + .009 * np.cos(W * PI * 3.5) * (1 - W * W) * (1 - U * .5); rr = rr + ridge * ss(0, .1, U) - .030 * W * W * (1 - .6 * U)
    th = W * wd / np.maximum(bell(zz) + .02, .1); V = np.c_[(rr * np.cos(th)).ravel(), (rr * np.sin(th)).ravel(), zz.ravel()]
    return rotz(V, ang), grid_faces(nu, nv), np.c_[(W * wd).ravel(), (U * h).ravel()]
def capital(c, ang, uvo):
    H, zb = .86, ZC - .86; bell = lambda z: np.interp(z, [zb, zb + .55, zb + .74], [.345, .37, .47]); off = np.array([*c, 0])
    revolve('white', [(bell(z), z) for z in np.linspace(zb, zb + .76, 9)], 40, off, uvo=uvo)
    revolve('white', torus_p(.36, zb - .055, zb, .032, 8), 40, off, uvo=uvo)
    for k in range(8):
        V, F, UV = leaf(zb, .34, 0, .150, k * PI / 4 + PI / 8, .105, bell=bell); add('white', V + off, F, UV + uvo, 'out', off + [0, 0, zb + .1])
        V, F, UV = leaf(zb + .02, .58, 0, .150, k * PI / 4, .135, bell=bell); add('white', V + off, F, UV + uvo, 'out', off + [0, 0, zb + .2])
    for k in range(4):                                   # corner volutes + helices
        for sd in (-1, 1):
            a = ang + PI / 4 + k * PI / 2; n = 44; t = np.linspace(0, 1, n); stem = t < .42; ph = np.clip((t - .42) / .58, 0, 1) * 2.35 * 2 * PI
            rad = .088 * np.exp(-ph / 6.0); cx, cz = .60, zb + .655
            x = np.where(stem, .37 + (cx - .37) * ss(0, .42, t) , cx + rad * np.sin(ph)); z = np.where(stem, zb + .34 + (cz + .088 - zb - .34) * np.sin(np.clip(t / .42, 0, 1) * PI / 2) , cz + rad * np.cos(ph)); y = sd * (.012 + .10 * (1 - ss(0, .42, t)) + .0 * t) + sd * .012 * ph / 14
            C = np.c_[x, y, z]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.cross(T, [0, 1, 0]); N /= np.linalg.norm(N, axis=1)[:, None]; m = 6; wv = np.where(stem, .020, .020 * np.exp(-ph / 9)); hv = .026
            ring = np.linspace(0, 2 * PI, m, endpoint=False); V = np.array([C[i] + N[i] * math.cos(q) * wv[i] + np.array([0, 1, 0]) * math.sin(q) * hv for i in range(n) for q in ring]); F = np.array([(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)])
            add('white', rotz(V, a) + off, F, np.c_[np.repeat(t, m), np.tile(ring * .03, n)] + uvo, 'out')
    # abacus: concave square, moulded
    def aba(s, z):
        P = []
        for k in range(4):
            a = PI / 4 + k * PI / 2; p, q = np.array([math.cos(a - .07), math.sin(a - .07)]) * s, np.array([math.cos(a + .07), math.sin(a + .07)]) * s; nx = np.array([math.cos(a + PI / 2 - .07), math.sin(a + PI / 2 - .07)]) * s; P += [(*p, z)]
            for t in np.linspace(0, 1, 12, endpoint=False): m = q * (1 - t) + nx * t; P.append((*(m - (q + nx) / 2 / np.linalg.norm((q + nx) / 2) * .17 * s * math.sin(t * PI)), z))
        return np.array(P)
    pr = [(.655, 0), (.70, .012), (.70, .045), (.725, .055), (.745, .085), (.745, .10)]; n = 52; V = np.vstack([aba(s, ZC - .10 + z) for s, z in pr]); F = np.array([(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(pr) - 1) for j in range(n)])
    add('white', rotz(V, ang) + off, F, np.c_[np.tile(np.arange(n) * .08, len(pr)), np.repeat([p[1] for p in pr], n)] + uvo, 'out')
    B = aba(.655, ZC - .10); add('white', rotz(np.vstack([B, [[0, 0, ZC - .10]]]), ang) + off, np.array([(j, (j + 1) % n, n) for j in range(n)]), np.vstack([B[:, :2], [[0, 0]]]) + uvo, 'out', off + [0, 0, ZC])
    for k in range(4):                                   # fleuron
        a = ang + k * PI / 2; V = []; 
        for i, (rf, dz) in enumerate(((0, .04), (.03, .034), (.055, .02), (.07, 0))):
            for q in np.linspace(0, 2 * PI, 20, endpoint=False): rr = rf * (1 + .22 * math.cos(5 * q)); V.append((.585 + dz, rr * math.cos(q), ZC - .05 + rr * math.sin(q)))
        add('white', rotz(V, a) + off, np.array([(i * 20 + j, i * 20 + (j + 1) % 20, (i + 1) * 20 + (j + 1) % 20, (i + 1) * 20 + j) for i in range(3) for j in range(20)]), np.array(V)[:, 1:] + uvo, 'out', off + rotz([[.5, 0, ZC - .05]], a)[0])

def column(c, ang, seed):
    off = np.array([*c, 0]); uvo = rng.random(2) * 9; zb = ZC - .86 - .055
    a = ang; rbox_at(c, ang, .10, (1.06, 1.06, .20), 'nero'); 
    revolve('white', [(.49, .20), *torus_p(.455, .20, .32, .075), (.455, .335), *[(.455 - .035 * math.sin(t), .335 + .075 * t / PI) for t in np.linspace(0, PI, 8)], (.455, .42), *torus_p(.43, .42, .50, .045), (.425, .515), *cove_p(.425, .515, .39, .60)], 56, off, uvo=uvo)
    nf, m = 24, 6; nz = 34; Z = np.linspace(.60, zb, nz); t = (Z - .6) / (zb - .6); Rr = .39 - .045 * ss(.25, 1, t); th = np.linspace(0, 2 * PI, nf * m + 1); f = (th * nf / 2 / PI) % 1
    d = np.where((f > .12) & (f < .88), np.sqrt(np.clip(1 - ((f - .5) / .38) ** 2, 0, 1)), 0); fade = np.minimum(ss(.0, .025, t), ss(1, .975, t)); T, K = np.meshgrid(th, np.arange(nz), indexing='ij'); r = Rr[K] * (1 - .062 * d[:, None] * fade[None])
    V = np.c_[(r * np.cos(T)).ravel(), (r * np.sin(T)).ravel(), Z[K].ravel()] + off; add('column', V, grid_faces(nf * m + 1, nz), np.c_[(T * .39).ravel(), Z[K].ravel()] + uvo, 'out'); capital(c, ang, uvo)
def rbox_at(c, ang, z, size, mat, sub=(1, 1, 1)):
    r = math.hypot(*c); rbox(mat, (r, 0, z), size, math.atan2(c[1], c[0]), sub)
for k in range(NB):
    a = (k + .5) * 2 * PI / NB; column((R1 * math.cos(a), R1 * math.sin(a)), a, k)

# =============================================================================== entablature (ring above the columns), cornice, dentils
ref = (0, 0, 7.1); ri, ro = R1 - .37, R1 + .37
arch = [(ro, ZC), (ri, ZC), (ri, ZC + .16), (ri - .02, ZC + .165), (ri - .02, ZC + .33), (ri - .04, ZC + .335), (ri - .05, ZC + .40), (ri - .07, ZC + .43), (ri - .07, ZC + .455), (ri, ZC + .46)]
def innerlathe(mat, prof, seg=192, sub=.3, rnd=.006): p = subdiv(prof_round(prof, rnd), sub); revolve(mat, p, seg, orient='in', ref=(0, 0, np.mean([q[1] for q in prof])), ru=8.0)
innerlathe('white', arch); innerlathe('frieze', [(ri, ZC + .46), (ri, ZC + .80)])
innerlathe('white', [(ri, ZC + .80), (ri - .03, ZC + .81), *[(ri - .03 - .05 * math.sin(t), ZC + .81 + .05 * (1 - math.cos(t))) for t in np.linspace(0, PI / 2, 5)][1:], (ri - .08, ZC + .87), (ri - .08, ZC + .975), (ri - .22, ZC + .98), (ri - .40, ZC + .985), (ri - .40, ZC + 1.07), *[(ri - .40 - .11 * (t - math.sin(2 * PI * t) / 2 / PI), ZC + 1.075 + .12 * t) for t in np.linspace(0, 1, 9)], (ri - .51, ZE - .03), (ri - .51, ZE), (R1 - .05, ZE + .02)])
nd = 16 * 14
for k in range(nd): a = (k + .5) * 2 * PI / nd; rbox('white', (ri - .13, 0, ZC + .925), (.10, .125, .095), a, bev=.006)
nm = 16 * 4
for k in range(nm):                                      # modillions
    a = (k + .5) * 2 * PI / nm; rbox('white', (ri - .29, 0, ZC + 1.0 - .045), (.22, .13, .075), a, (2, 1, 1), .012)
for k in range(16 * 3): # gilded paterae on the frieze
    a = (k + .5) * 2 * PI / 48; V = []
    for i, (rf, dz) in enumerate(((0, .035), (.025, .032), (.045, .016), (.075, .024), (.105, 0))):
        for q in np.linspace(0, 2 * PI, 40, endpoint=False): rr = rf * (1 + (.13 * math.cos(8 * q) if i > 2 else 0)); V.append((ri - dz - .002, rr * math.cos(q), ZC + .63 + rr * math.sin(q)))
    add('gilt', rotz(V, a), np.array([(i * 40 + j, i * 40 + (j + 1) % 40, (i + 1) * 40 + (j + 1) % 40, (i + 1) * 40 + j) for i in range(4) for j in range(40)]), np.array(V)[:, 1:], 'in', (0, 0, 7.1))
# drum with panels
innerlathe('plaster', [(R1 - .05, ZE + .02), (R1 - .05, ZD - .34)], 192, .22)
for k in range(NB):
    a = (k + .5) * 2 * PI / NB; rbox('white', (R1 - .09, 0, (ZE + ZD - .32) / 2), (.10, .62, ZD - .34 - ZE), a, (1, 4, 5), .01)
    a = k * 2 * PI / NB; w, h, zc = 2.05, .62, (ZE + ZD - .34) / 2
    for dy, dz, sy, sz in ((0, h / 2, w, .05), (0, -h / 2, w, .05), (w / 2, 0, .05, h), (-w / 2, 0, .05, h)): 
        n = 14 if sy > .1 else 1; 
        for i in range(n): b = a + ((i + .5) / n - .5) * sy / R1 + dy / R1; rbox('white', (R1 - .065, 0, zc + dz), (.05, sy / n + .001, sz), b, (1, 1, 2), .004)
innerlathe('white', [(R1 - .05, ZD - .34), (R1 - .12, ZD - .33), (R1 - .12, ZD - .26), *[(R1 - .12 - .14 * math.sin(t), ZD - .26 + .12 * (1 - math.cos(t))) for t in np.linspace(0, PI / 2, 7)], (R1 - .27, ZD - .13), (R1 - .27, ZD - .05), (R1 - .30, ZD - .04), (R1 - .30, ZD), (R1, ZD + .01)])
# =============================================================================== coffered dome
Rd, NC = R1, 32; el = np.radians([5, 19.5, 33, 45.5, 56.5, 66]); OC = math.acos(1.75 / Rd); cen = np.array([0, 0, ZD])
def sph(r, t, e): return np.stack([r * np.cos(e) * np.cos(t), r * np.cos(e) * np.sin(t), ZD + r * np.sin(e)], -1)
def patch(t0, t1, e0, e1, nt, ne, r=Rd, mat='plaster'):
    T, E = np.meshgrid(np.linspace(t0, t1, nt + 1), np.linspace(e0, e1, ne + 1), indexing='ij'); add(mat, sph(r, T, E).reshape(-1, 3), grid_faces(nt + 1, ne + 1), np.c_[(T * Rd * np.cos((e0 + e1) / 2)).ravel(), (E * Rd).ravel()], 'in', cen)
patch(0, 2 * PI, 0, el[0], 160, 3); patch(0, 2 * PI, el[-1], OC, 160, 8)
for r_ in range(5):
    e0, e1 = el[r_], el[r_ + 1]
    for c in range(NC):
        t0, t1 = c * 2 * PI / NC, (c + 1) * 2 * PI / NC; tm, em, ht, he = (t0 + t1) / 2, (e0 + e1) / 2, (t1 - t0) / 2, (e1 - e0) / 2
        steps = [(1, 0), (.83, 0), (.815, .10), (.67, .115), (.655, .20), (.50, .215), (.485, .275), (0.28, .285), (0.0, .285)]; m = 6; P = []
        for q, (k, d) in enumerate(steps):
            sd = np.linspace(-1, 1, m, endpoint=False); x = np.r_[sd, np.ones(m), -sd, -np.ones(m)] * k; y = np.r_[-np.ones(m), sd, np.ones(m), -sd] * k
            if q == 0: x, y = x, y
            P.append(sph(Rd + d * (1 - .11 * r_), tm + x * ht, em + y * he - (.012 * d / .28 if q else 0)))
        V = np.vstack(P); n = 4 * m; F = np.array([(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(steps) - 1) for j in range(n)])
        add('plaster', V, F, np.c_[np.tile(np.arange(n) * .2, len(steps)), np.repeat([s[1] for s in steps], n)], 'in', cen)
        # gilded rosette
        ctr = sph(Rd + .285 * (1 - .11 * r_), tm, em); nn = (cen - ctr) / np.linalg.norm(cen - ctr); e_t = np.array([-math.sin(tm), math.cos(tm), 0]); e_e = np.cross(nn, e_t); V = []; sc = he * Rd * .40
        for i, (rf, dz) in enumerate(((0, .30), (.20, .27), (.30, .12), (.62, .20), (1.0, .0))):
            for q in np.linspace(0, 2 * PI, 32, endpoint=False): rr = rf * sc * (1 + (.16 * math.cos(8 * q) if i > 2 else 0)); V.append(ctr + nn * (dz * sc * .7 + .004) + e_t * rr * math.cos(q) + e_e * rr * math.sin(q))
        add('gilt', V, np.array([(i * 32 + j, i * 32 + (j + 1) % 32, (i + 1) * 32 + (j + 1) % 32, (i + 1) * 32 + j) for i in range(4) for j in range(32)]), np.tile(np.linspace(0, 1, 32), 5)[:, None] * [1, 1], 'in', cen)
zO = ZD + Rd * math.sin(OC); revolve('white', prof_round([(1.98, zO - .10), (1.94, zO - .16), (1.78, zO - .15), (1.72, zO - .06), (1.70, zO + .9), (1.80, zO + .95)], .015), 96, orient='in', ref=(0, 0, zO + .2), ru=1.8)
# =============================================================================== ambulatory: wall bays
def wall_bay(k):
    ac = k * 2 * PI / NB; win = k % 2 == 0; half = PI / NB * R2; w, sill, spring = (.86, 1.15, 4.35) if win else (.80, .95, 3.75); top = 6.45; dep = .55
    cu = bpy.data.curves.new('w', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'FRONT'
    out_ = [(-half, .0), (half, .0), (half, top), (-half, top)]; hole = [(w, sill), *[(w * math.cos(t), spring + w * math.sin(t)) for t in np.linspace(0, PI, 28)], (-w, sill)]
    for L in (out_, hole[::-1]): s = cu.splines.new('POLY'); s.points.add(len(L) - 1); [setattr(p, 'co', (*q, 0, 1)) for p, q in zip(s.points, L)]; s.use_cyclic_u = True
    o = bpy.data.objects.new('w', cu); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    bm = bmesh.new(); bm.from_mesh(me)
    for x in np.arange(-half + .2, half, .2): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
    for y in np.arange(.2, top, .2): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.triangulate(bm, faces=bm.faces); V = np.array([v.co for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    bend = lambda x, z, d=0: np.c_[(R2 + d) * np.cos(ac + np.asarray(x) / R2), (R2 + d) * np.sin(ac + np.asarray(x) / R2), np.asarray(z)]
    ref_ = (0, 0, 3.0); uo = rng.random(2) * 6; add('wall', bend(V[:, 0], V[:, 1]), F, V[:, :2] + uo, 'in', ref_)
    H = np.array(subdiv(hole + [hole[0]], .16)); H = H[:-1]
    # archivolt / surround
    prf = [(0, 0), (0, .05), (.03, .065), (.05, .065), (.06, .05), (.13, .05), (.14, .075), (.17, .085), (.19, .075), (.19, 0)]
    path = np.array(subdiv([(w, .0 if 0 else sill), *[(w * math.cos(t), spring + w * math.sin(t)) for t in np.linspace(0, PI, 28)], (-w, sill)], .2)); T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[T[:, 1], -T[:, 0]]
    V = np.vstack([bend(*(path + N * a).T, -d) for a, d in prf]); m = len(path); F = np.array([(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(prf) - 1) for j in range(m - 1)]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
    add('white', V, F, np.c_[np.tile(s, len(prf)), np.repeat([p[0] for p in prf], m)] + uo, 'in', ref_)
    # keystone
    zt = spring + w + .12; rbox('white', (R2 - .07, 0, zt), (.16, .20, .34), ac, (1, 1, 2), .012); rbox('white', (R2 - .09, 0, sill - .05), (.24, 2 * w + .5, .10), ac, (1, 10, 1), .012)
    if win:
        ds = np.linspace(0, dep, 5); V = np.vstack([bend(*H.T, d) for d in ds]); m = len(H); F = np.array([(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(4) for j in range(m)]); add('white', V, F, np.c_[np.tile(np.arange(m) * .16, 5), np.repeat(ds, m)] + uo, 'in', rotz([[R2 + dep / 2, 0, 3]], ac)[0])
        # glazing (emissive) + bronze muntins
        L = np.array(hole); c0 = np.array([[0, 3.0]]); V = bend(*np.vstack([L, c0]).T, dep - .02); n = len(L); add('window', V, np.array([(j, (j + 1) % n, n) for j in range(n)]), np.vstack([L, c0]), 'in', ref_)
        for x in (-w / 3, w / 3): zt = spring + math.sqrt(w * w - x * x); rbox('bronze', (R2 + dep - .07, 0, (sill + zt) / 2), (.05, .035, zt - sill), ac + x / R2, (1, 1, 10), .005)
        for z in np.arange(sill + .62, spring + .1, .64): rbox('bronze', (R2 + dep - .065, 0, z), (.04, 2 * w, .03), ac, (1, 6, 1), .005)
        for t0_ in (0,): 
            pth = np.array([(w * .985 * math.cos(t), spring + w * .985 * math.sin(t)) for t in np.linspace(0, PI, 28)])
            for (x0, z0), (x1, z1) in zip(pth, pth[1:]): pass
        rbox('bronze', (R2 + dep - .065, 0, spring), (.05, 2 * w, .05), ac, (1, 6, 1), .005)
    else:                                                # niche
        nt = 18; th = np.linspace(0, PI, nt + 1); zz = np.linspace(sill, spring, 14); T, Z = np.meshgrid(th, zz, indexing='ij'); X, D = w * np.cos(T), w * .82 * np.sin(T); V = bend(X.ravel(), Z.ravel(), D.ravel()[:, ])if 0 else np.c_[(R2 + D.ravel()) * np.cos(ac + X.ravel() / R2), (R2 + D.ravel()) * np.sin(ac + X.ravel() / R2), Z.ravel()]
        rfn = rotz([[R2 - 1.0, 0, 3]], ac)[0]; add('niche', V, grid_faces(nt + 1, 14), np.c_[(T * w).ravel(), Z.ravel()] + uo, 'in', rfn)
        ph = np.linspace(0, PI / 2, 10); T, Q = np.meshgrid(th, ph, indexing='ij'); X, D, Z = w * np.cos(T), w * .82 * np.sin(T) * np.cos(Q), spring + w * np.sin(T) * np.sin(Q); X = X; flute = .020 * np.abs(np.sin(T * 9)) * np.sin(np.clip(Q * 2.2, 0, PI)) ; 
        V = np.c_[((R2 + D - flute).ravel()) * np.cos(ac + X.ravel() / R2), ((R2 + D - flute).ravel()) * np.sin(ac + X.ravel() / R2), Z.ravel()]; add('niche', V, grid_faces(nt + 1, 10), np.c_[(T * w).ravel(), (Q * w).ravel()] + uo, 'in', rfn)
        th2 = np.linspace(0, PI, 19); L = np.c_[w * np.cos(th2), w * .82 * np.sin(th2)]; V = np.vstack([np.c_[(R2 + L[:, 1]) * np.cos(ac + L[:, 0] / R2), (R2 + L[:, 1]) * np.sin(ac + L[:, 0] / R2), np.full(19, sill)], rotz([[R2, 0, sill]], ac)]); add('white', V, np.array([(j, j + 1, 19) for j in range(18)]), np.vstack([L, [[0, 0]]]), 'out', rotz([[R2 + .3, 0, sill - 1]], ac)[0])
        # urn on a pedestal
        p = rotz([[R2 + .16, 0, 0]], ac)[0]; rbox('nero', (R2 + .16, 0, sill + .06), (.44, .44, .12), ac); rbox('white', (R2 + .16, 0, sill + .42), (.36, .36, .60), ac, (3, 3, 5), .01); rbox('white', (R2 + .16, 0, sill + .75), (.44, .44, .07), ac, (3, 3, 1), .012)
        z0 = sill + .785; urn = [(0.0, 0), (.15, 0), (.15, .03), (.10, .05), (.055, .10), (.05, .15), (.075, .17), (.055, .19), (.10, .22), (.20, .32), (.265, .46), (.285, .60), (.27, .70), (.20, .77), (.155, .82), (.15, .92), (.17, .97), (.215, 1.0), (.215, 1.02), (.17, 1.03), (.14, .98), (0, .95)]
        U = np.array(urn); tt = np.r_[0, np.cumsum(np.hypot(*np.diff(U, axis=0).T))]; q = np.linspace(0, tt[-1], 70); from_i = np.c_[np.interp(q, tt, U[:, 0]), np.interp(q, tt, U[:, 1])]; k5 = np.array([1, 2, 3, 2, 1]) / 9; sm = np.c_[np.convolve(np.pad(from_i[:, 0], 2, 'edge'), k5, 'valid'), np.convolve(np.pad(from_i[:, 1], 2, 'edge'), k5, 'valid')]; revolve('urn', sm * [1, 1.15], 48, p + [0, 0, z0], uvo=uo)
for k in range(NB): wall_bay(k)
for k in range(NB):                                      # pilasters behind the columns
    a = (k + .5) * 2 * PI / NB; rbox('column', (R2 - .055, 0, 3.4), (.13, .62, 5.3), a, (1, 5, 30), .012); rbox('white', (R2 - .09, 0, .55), (.22, .74, .22), a, (1, 5, 2), .02); rbox('nero', (R2 - .11, 0, .22), (.28, .82, .44), a, (1, 5, 3), .01)
    for z, s in ((6.05, .70), (6.13, .74), (6.24, .80), (6.36, .88)): rbox('white', (R2 - .09 - (s - .7) * .4, 0, z), (.16 + (s - .7) * .8, s, .10), a, (1, 6, 1), .018)
def ring_wall(mat, prof, sub=.25): p = subdiv(prof_round(prof, .008), sub); revolve(mat, p, 224, orient='in', ref=(0, 0, np.mean([q[1] for q in prof])), ru=R2)
ring_wall('nero', [(R2, .34), (R2 - .05, .32), (R2 - .05, 0)]); ring_wall('white', [(R2, .95 - .02), (R2 - .05, .93), (R2 - .06, .90), (R2 - .03, .86), (R2, .85)])
ring_wall('white', [(R2, 6.40), (R2 - .05, 6.41), (R2 - .05, 6.55), (R2 - .09, 6.56), *[(R2 - .09 - .2 * math.sin(t), 6.56 + .2 * (1 - math.cos(t))) for t in np.linspace(0, PI / 2, 7)], (R2 - .30, 6.78), (R2 - .30, 6.86), (R2 - .33, 6.90)])
# ambulatory ceiling with radial beams, outer entablature face
rr = np.linspace(ro, R2 - .33, 12); revolve('plaster', [(r, 6.90) for r in rr], 192, orient='in', ref=(0, 0, 3)); revolve('white', subdiv(prof_round([(ro, ZC), (ro, ZC + .16), (ro + .03, ZC + .17), (ro + .03, ZC + .33), (ro + .07, ZC + .40)], .006), .1), 192, orient='out', ref=(0, 0, 6.7), ru=8.6)
for k in range(NB): a = (k + .5) * 2 * PI / NB; rbox('plaster', ((ro + R2 - .3) / 2, 0, 6.82), (R2 - ro - .3, .60, .20), a, (10, 3, 1), .015)
# =============================================================================== meshes
MAT = dict(white=(.80, .79, .77), column=(.72, .71, .70), nero=(.03, .03, .032), plaster=(.74, .72, .68), wall=(.62, .60, .57), niche=(.42, .42, .43), frieze=(.30, .30, .31), gilt=(.72, .48, .2), bronze=(.09, .065, .045), urn=(.06, .06, .065), window=(0, 0, 0), floor=(.50, .49, .48))
sc = bpy.context.scene; obs = {}
def mk(nm, col, emi=None):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = .55; b.inputs['Specular IOR Level'].default_value = .3
    if nm in ('gilt',): b.inputs['Roughness'].default_value = .5
    return m
for nm, (Vs, Us, Fs, _) in acc.items():
    V, U, F = np.vstack(Vs), np.vstack(Us), np.vstack(Fs); tri = F[:, 2] == F[:, 3]; me = bpy.data.meshes.new(nm); me.from_pydata(V.tolist(), [], [tuple(f[:3]) if t else tuple(f) for f, t in zip(F.tolist(), tri)]); l = me.uv_layers.new(name='UVMap'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', U[vi].ravel())
    o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(34)); m = o.modifiers.new('es', 'EDGE_SPLIT'); m.use_edge_angle = True; m.split_angle = math.radians(34); dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me2; me2.name = nm; me2.materials.clear(); me2.materials.append(mk(nm, MAT[nm])); obs[nm] = o
n = 160; V = [(0, 0, 0)] + [(R2 * math.cos(2 * PI * i / n), R2 * math.sin(2 * PI * i / n), 0) for i in range(n)]; me = bpy.data.meshes.new('floor'); me.from_pydata(V, [], [(0, i + 1, (i + 1) % n + 1) for i in range(n)]); l = me.uv_layers.new(name='UVMap'); 
for lp in me.loops: c = me.vertices[lp.vertex_index].co; l.data[lp.index].uv = (c.x / (2 * R2) + .5, c.y / (2 * R2) + .5)
fo = bpy.data.objects.new('floor', me); sc.collection.objects.link(fo); me.materials.append(mk('floor', MAT['floor'])); obs['floor'] = fo
print('HALL', {k: len(o.data.vertices) for k, o in obs.items()}, sum(len(o.data.vertices) for o in obs.values()), 'tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs.values()))
bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/.cache/geo/hall.blend')
