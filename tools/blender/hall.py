"""
The hall: a domed marble rotunda, 20 m across, eight bays.
  pier    paired fluted columns with gilt capitals on a carved pedestal, entablature breaking forward above them
  window  twin arched french windows, a slender column between them, bronze tracery, terrace balustrade
  upper   lunette storey: deep gilt arches, acanthus spandrels, ring cornice
  dome    ribbed cap and oculus
Every part is modelled once in bay space (x radial, y tangent, z up, metres) and turned into place; light is baked per bay by hall_light.py.
  blender -b -P tools/blender/hall.py            -> .cache/geo/hall.blend
"""
import bpy, bmesh, math, os, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); PI = math.pi; rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
NB = 8; HB = PI / NB                                             # bays, half bay angle
RW, RC, ZP, ZC, ZE = 10.0, 9.22, 1.15, 7.35, 8.92                # wall face, column axis, pedestal top, capital top, entablature top
CW, CR = .62, .31                                                # half column spacing, column radius
RD, ZS, RA, ZR, ZD = 9.75, 9.46, 2.55, 12.62, 13.36              # drum face, lunette spring, arch radius, ring cornice, dome spring
acc = {}; OBJ = 'pier'
def ss(a, b, t): t = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def add(mat, V, F, UV, orient='out', ref=None):
    V, UV, F = np.asarray(V, float), np.asarray(UV, float), np.asarray(F, int)
    if F.shape[1] == 3: F = np.c_[F, F[:, 2]]
    a, b, c, d = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]], V[F[:, 3]]; n = np.cross(c - a, d - b); cen = (a + b + c + d) / 4
    s = np.einsum('ij,ij->', n, cen - (V.mean(0) if ref is None else np.asarray(ref, float)))
    if (s < 0) == (orient == 'out'): F = np.c_[F[:, 1], F[:, 0], F[:, 3], F[:, 2]] if (F[:, 2] != F[:, 3]).all() else np.where((F[:, 2] == F[:, 3])[:, None], np.c_[F[:, 1], F[:, 0], F[:, 2], F[:, 2]], np.c_[F[:, 1], F[:, 0], F[:, 3], F[:, 2]])
    M = acc.setdefault((OBJ, mat), [[], [], [], 0]); M[0].append(V); M[1].append(UV); M[2].append(F + M[3]); M[3] += len(V)
def gridf(nu, nv, cu=False):
    i, j = np.meshgrid(np.arange(nu if cu else nu - 1), np.arange(nv - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); i2 = (i + 1) % nu; return np.c_[i * nv + j, i2 * nv + j, i2 * nv + j + 1, i * nv + j + 1]
def rotz(V, a): c, s = math.cos(a), math.sin(a); V = np.asarray(V, float); return np.c_[V[:, 0] * c - V[:, 1] * s, V[:, 0] * s + V[:, 1] * c, V[:, 2]]
def uvr(): return rng.random(2) * 7
def rev(mat, prof, seg, c=(0, 0, 0), t0=0, t1=2 * PI, orient='out', ref=None, uvo=None, ru=None):
    prof = np.array(prof, float); n = seg + 1; th = np.linspace(t0, t1, n); s = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]; uvo = uvr() if uvo is None else uvo
    T, K = np.meshgrid(th, np.arange(len(prof)), indexing='ij'); r, z = prof[K, 0], prof[K, 1]; V = np.c_[(r * np.cos(T)).ravel(), (r * np.sin(T)).ravel(), z.ravel()] + c
    add(mat, V, gridf(n, len(prof)), np.c_[(T * (ru or max(prof[:, 0].mean(), .05))).ravel() + uvo[0], s[K].ravel() + uvo[1]], orient, ref)
def rnd(P, r=.01, n=3):
    P = [P[0]] + [q for p, q in zip(P, P[1:]) if math.hypot(q[0] - p[0], q[1] - p[1]) > 1e-5]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        a, b, c = map(np.array, (a, b, c)); u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); d = min(r, lu * .45, lv * .45); p, q = b + u / lu * d, b + v / lv * d
        out += [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q) for t in np.linspace(0, 1, n)]
    return out + [P[-1]]
def sub(P, m):
    out = [P[0]]
    for a, b in zip(P, P[1:]): k = max(1, int(math.ceil(math.dist(a, b) / m))); out += [tuple(np.array(a) + (np.array(b) - a) * i / k) for i in range(1, k + 1)]
    return out
def tor(r, z0, z1, bulge, n=9): c, h = (z0 + z1) / 2, (z1 - z0) / 2; return [(r + bulge * math.cos(t), c + h * math.sin(t)) for t in np.linspace(-PI / 2, PI / 2, n)]
def cov(r0, z0, r1, z1, n=7): return [(r0 + (r1 - r0) * (1 - math.cos(t)), z0 + (z1 - z0) * math.sin(t)) for t in np.linspace(0, PI / 2, n)]
def ovo(r0, z0, r1, z1, n=7): return [(r0 + (r1 - r0) * math.sin(t), z0 + (z1 - z0) * (1 - math.cos(t))) for t in np.linspace(0, PI / 2, n)]
def cyma(r0, z0, r1, z1, n=9): return [(r0 + (r1 - r0) * (t - math.sin(2 * PI * t) / 2 / PI * .9), z0 + (z1 - z0) * t) for t in np.linspace(0, 1, n)]
def box(mat, c, size, ang=0, n=(1, 1, 1), bev=.008, uvo=None, M=None):
    """chamfered box; local x radial, y tangent. M: extra 3x3 applied about the centre before turning"""
    hs = np.array(size) / 2; uvo = uvr() if uvo is None else uvo; bev = min(bev, hs.min() * .45)
    for ax in range(3):
        for sg in (-1, 1):
            o = [a for a in range(3) if a != ax]; nu, nv = n[o[0]] + 3, n[o[1]] + 3; f = lambda h, m: np.r_[-h, np.linspace(-h + bev, h - bev, m - 2), h]; U, W = np.meshgrid(f(hs[o[0]], nu), f(hs[o[1]], nv), indexing='ij')
            P = np.zeros((nu * nv, 3)); P[:, o[0]] = U.ravel(); P[:, o[1]] = W.ravel(); ed = (np.abs(P[:, o[0]]) >= hs[o[0]] - 1e-9) | (np.abs(P[:, o[1]]) >= hs[o[1]] - 1e-9); P[:, ax] = sg * (hs[ax] - bev * ed)
            uv = np.c_[P[:, o[0]], P[:, o[1]]]; uv = (uv if ax != 2 else uv[:, ::-1]) + uvo; Q = P if M is None else P @ np.asarray(M).T
            add(mat, rotz(Q + np.asarray(c, float), ang), gridf(nu, nv), uv, 'out', rotz([c], ang)[0])
def bend(x, z, d=0, R=RW, a0=0): x = np.asarray(x, float); return np.c_[(R + d) * np.cos(a0 + x / R), (R + d) * np.sin(a0 + x / R), np.broadcast_to(z, x.shape)]
def tube2(mat, P, w, h, R, d, a0=0, closed=False, uvo=(0, 0), sec=None):
    """rectangular bar along a path in the wall plane (x along the wall, z up)"""
    P = np.asarray(P, float); m = len(P); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; N = np.c_[T[:, 1], -T[:, 0]]
    S = np.array([(-w, h * .4), (-w * .55, -h), (w * .55, -h), (w, h * .4), (w, h), (-w, h)]) if sec is None else np.asarray(sec); k = len(S); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    V = np.vstack([bend(*(p + n * q[0]), d + q[1], R, a0) for p, n in zip(P, N) for q in S]); mm = m if closed else m - 1; F = np.array([(i * k + j, i * k + (j + 1) % k, ((i + 1) % m) * k + (j + 1) % k, ((i + 1) % m) * k + j) for i in range(mm) for j in range(k)])
    c = np.array([bend(*p, d, R, a0)[0] for p in P]); nrm = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); fc = V[F].mean(1) - c[(F[:, 0] // k)];
    if (nrm * fc).sum() < 0: F = F[:, ::-1]
    M = acc.setdefault((OBJ, mat), [[], [], [], 0]); M[0].append(V); M[1].append(np.c_[np.repeat(s, k), np.tile(np.arange(k) * w, m)] + uvo); M[2].append(F + M[3]); M[3] += len(V)
# =============================================================================================================== Corinthian order
def leaf(z0, h, w, ang, curl, bell, lob=5, nu=15, nv=11, k=1.0):
    u = np.linspace(0, 1, nu) ** .92; v = np.linspace(-1, 1, nv); U, W = np.meshgrid(u, v, indexing='ij')
    prof = np.where(U < .55, .80 + .35 * np.sin(U / .55 * PI / 2), 1.15 * np.cos(np.clip((U - .55) / .45, 0, 1) * PI / 2 * .93) ** .62); ser = 1 - .26 * np.abs(np.sin(U * lob * PI + .4)) ** 1.2 * np.abs(W) ** 3 * (U < .98); wd = w * prof * ser
    zz = z0 + h * (np.sin(np.clip(U, 0, .84) / .84 * PI / 2) ** .92 - np.clip(U - .84, 0, 1) * 1.05); rr = bell(zz) + .012 * k + curl * np.clip((U - .42) / .58, 0, 1) ** 2.3
    ridge = .017 * k * np.exp(-(W / .13) ** 2) + .010 * k * np.cos(W * PI * 3.5) * (1 - W * W) * (1 - U * .5); rr = rr + ridge * ss(0, .1, U) - .030 * k * W * W * (1 - .6 * U); th = W * wd / np.maximum(bell(zz) + .02 * k, .05)
    return rotz(np.c_[(rr * np.cos(th)).ravel(), (rr * np.sin(th)).ravel(), zz.ravel()], ang), gridf(nu, nv), np.c_[(W * wd).ravel(), (U * h).ravel()]
def capital(c, ang, zt, H, r, mat='gilt'):
    """r = shaft radius at the neck"""
    k = r / .27; zb = zt - H; f = H / .86; bell = lambda z: np.interp(z, [zb, zb + .55 * f, zb + .74 * f], [r * 1.02, r * 1.12, r * 1.42]); off = np.array([*c, 0.]); uvo = uvr()
    rev('stone', [(bell(z), z) for z in np.linspace(zb, zb + .76 * f, 7)], 28, off, uvo=uvo); rev(mat, tor(r * 1.05, zb - .06 * k, zb, .034 * k, 7), 32, off, uvo=uvo)
    for i in range(8):
        V, F, UV = leaf(zb, .36 * f, .118 * k, i * PI / 4 + PI / 8 + ang, .095 * k, bell, k=k); add(mat, V + off, F, UV + uvo, 'out', off + [0, 0, zb + .1])
        V, F, UV = leaf(zb + .02, .60 * f, .118 * k, i * PI / 4 + ang, .125 * k, bell, k=k); add(mat, V + off, F, UV + uvo, 'out', off + [0, 0, zb + .2])
    for i in range(4):
        for sd in (-1, 1):
            a = ang + PI / 4 + i * PI / 2; n = 30; t = np.linspace(0, 1, n); stem = t < .36; ph = np.clip((t - .36) / .64, 0, 1) * 2.1 * 2 * PI; rad = .088 * k * np.exp(-ph / 6.0); cx, cz = .505 * k, zb + .655 * f; x0 = r * 1.1
            x = np.where(stem, x0 + (cx - x0) * ss(0, .36, t), cx + rad * np.sin(ph)); z = np.where(stem, zb + .34 * f + (cz + .088 * k - zb - .34 * f) * np.sin(np.clip(t / .36, 0, 1) * PI / 2), cz + rad * np.cos(ph)); y = sd * (.012 + .10 * (1 - ss(0, .36, t))) * k + sd * .012 * k * ph / 14
            C = np.c_[x, y, z]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.cross(T, [0, 1, 0]); N /= np.linalg.norm(N, axis=1)[:, None]; m = 5; wv = np.where(stem, .020, .020 * np.exp(-ph / 9)) * k; hv = .027 * k; q = np.linspace(0, 2 * PI, m, endpoint=False)
            V = (C[:, None] + N[:, None] * (np.cos(q)[None] * wv[:, None])[..., None] + np.array([0, 1, 0]) * (np.sin(q) * hv)[None, :, None]).reshape(-1, 3); F = np.array([(e * m + j, e * m + (j + 1) % m, (e + 1) * m + (j + 1) % m, (e + 1) * m + j) for e in range(n - 1) for j in range(m)]); add(mat, rotz(V, a) + off, F, np.c_[np.repeat(t, m), np.tile(q * .03, n)] + uvo, 'out')
    def aba(s, z):
        P = []
        for i in range(4):
            a = PI / 4 + i * PI / 2; p, q = np.array([math.cos(a - .07), math.sin(a - .07)]) * s, np.array([math.cos(a + .07), math.sin(a + .07)]) * s; nx = np.array([math.cos(a + PI / 2 - .07), math.sin(a + PI / 2 - .07)]) * s; P += [(*p, z)]
            for t in np.linspace(0, 1, 9, endpoint=False): m = q * (1 - t) + nx * t; P.append((*(m - (q + nx) / 2 / np.linalg.norm((q + nx) / 2) * .17 * s * math.sin(t * PI)), z))
        return np.array(P)
    pr = [(.565, 0), (.605, .012), (.605, .045), (.625, .055), (.645, .085), (.645, .10)]; n = 40; V = np.vstack([aba(s * k, zt + (z - .10) * f) for s, z in pr]); add('stone', rotz(V, ang) + off, np.array([(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(pr) - 1) for j in range(n)]), np.c_[np.tile(np.arange(n) * .08, len(pr)), np.repeat([p[1] for p in pr], n)] + uvo, 'out')
    B = aba(.565 * k, zt - .10 * f); add('stone', rotz(np.vstack([B, [[0, 0, zt - .10 * f]]]), ang) + off, np.array([(j, (j + 1) % n, n) for j in range(n)]), np.vstack([B[:, :2], [[0, 0]]]) + uvo, 'out', off + [0, 0, zt])
    for i in range(4):
        a = ang + i * PI / 2; V = [(.505 * k + dz * k, rr * k * math.cos(q), zt - .05 * f + rr * k * math.sin(q)) for rf, dz in ((0, .045), (.03, .038), (.055, .022), (.075, 0)) for q in np.linspace(0, 2 * PI, 15, endpoint=False) for rr in [rf * (1 + .22 * math.cos(5 * q))]]
        add(mat, rotz(V, a) + off, np.array([(e * 15 + j, e * 15 + (j + 1) % 15, (e + 1) * 15 + (j + 1) % 15, (e + 1) * 15 + j) for e in range(3) for j in range(15)]), np.array(V)[:, 1:] + uvo, 'out', off + rotz([[.4 * k, 0, zt - .05]], a)[0])
def column(c, ang, z0, zt, R, H, nf=24, seg=40, rows=20, fluted=True, plinth=True, col='column'):
    """attic base, fluted shaft with entasis, Corinthian capital"""
    off = np.array([*c, 0.]); uvo = uvr(); k = R / .31
    if plinth: box('stone', (*c, z0 + .06 * k), (.86 * k, .86 * k, .12 * k), 0, (2, 2, 1), .008)
    b = z0 + (.12 * k if plinth else 0); rev('gilt', [(.39 * k, b), *tor(.365 * k, b, b + .095 * k, .058 * k, 8), (.362 * k, b + .105 * k)], seg, off, uvo=uvo); rev('stone', [(.362 * k, b + .105 * k), *[((.362 - .030 * math.sin(t)) * k, b + (.105 + .062 * t / PI) * k) for t in np.linspace(0, PI, 7)], (.362 * k, b + .175 * k)], seg, off, uvo=uvo)
    rev('gilt', [(.362 * k, b + .175 * k), *tor(.345 * k, b + .175 * k, b + .238 * k, .036 * k, 7), (.342 * k, b + .245 * k)], seg, off, uvo=uvo); rev('stone', [(.342 * k, b + .245 * k), (.342 * k, b + .262 * k), *cov(.342 * k, b + .262 * k, R, b + .33 * k, 5)], seg, off, uvo=uvo)
    zb, ze = b + .33 * k, zt - H - .06 * k; m = 6; Z = zb + (ze - zb) * np.r_[0, .008, .022, np.linspace(.05, .95, rows - 6), .978, .992, 1]; t = (Z - zb) / (ze - zb); Rr = R - R * .13 * ss(.25, 1, t); nn = nf * m if fluted else seg; th = np.linspace(0, 2 * PI, nn + 1); f = (th * nf / 2 / PI) % 1
    d = np.where((f > .12) & (f < .88), np.sqrt(np.clip(1 - ((f - .5) / .38) ** 2, 0, 1)), 0) * (1 if fluted else 0); fade = np.minimum(ss(0, .022, t), ss(1, .978, t)); T, K = np.meshgrid(th, np.arange(len(Z)), indexing='ij'); r = Rr[K] * (1 - .066 * d[:, None] * fade[None])
    add(col, np.c_[(r * np.cos(T)).ravel(), (r * np.sin(T)).ravel(), Z[K].ravel()] + off, gridf(nn + 1, len(Z)), np.c_[(T * R).ravel(), Z[K].ravel()] + uvo, 'out'); capital(c, ang, zt, H, R * .87)
# =============================================================================================================== pier
OBJ = 'pier'
def plan(d, re, rp, w, n_arc=26, n_side=4, n_front=12, h=HB, straight=True):
    """plan line of a moulding that runs round the hall and breaks forward over the pier; d = projection towards the centre"""
    r, q, y = re - d, rp - d, w + d; ts = math.asin(y / r); L = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(-h, -ts, n_arc)]; L += [(r * math.cos(ts) + (q - r * math.cos(ts)) * t, -y) for t in np.linspace(0, 1, n_side + 1)]; L += [(q, y * t) for t in np.linspace(-1, 1, n_front + 1)]; L += [(q + (r * math.cos(ts) - q) * t, y) for t in np.linspace(0, 1, n_side + 1)]; return np.array(L + [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(ts, h, n_arc)])
def sweep(mat, prof, re, rp, w, uvfn=None, **kw):
    P = [plan(d, re, rp, w, **kw) for d, z in prof]; n = len(P[0]); ref = P[0]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(ref, axis=0).T))]; s -= s[-1] / 2; c = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))]; uvo = uvr()
    V = np.vstack([np.c_[p, np.full(n, z)] for p, (d, z) in zip(P, prof)]); m = len(prof); F = gridf(m, n); UV = np.c_[np.tile(s, m), np.repeat(c, n)]; UV = UV + uvo if uvfn is None else uvfn(UV, V); add(mat, V, F, UV, 'in', (0, 0, np.mean([q[1] for q in prof])))
def along(d, z, re, rp, w, step, fn, h=HB, corner=0.0):
    """fn(position, inward angle) at even spacing on each straight or curved run"""
    r, q, y = re - d, rp - d, w + d; ts = math.asin(y / r); runs = [(r * (h - ts), lambda t: (r * math.cos(-h + (h - ts) * t), r * math.sin(-h + (h - ts) * t), -h + (h - ts) * t)), (r * math.cos(ts) - q, lambda t: (r * math.cos(ts) + (q - r * math.cos(ts)) * t, -y, PI / 2)), (2 * y, lambda t: (q, -y + 2 * y * t, 0)), (r * math.cos(ts) - q, lambda t: (r * math.cos(ts) + (q - r * math.cos(ts)) * t, y, -PI / 2)), (r * (h - ts), lambda t: (r * math.cos(ts + (h - ts) * t), r * math.sin(ts + (h - ts) * t), ts + (h - ts) * t))]
    for i, (L, f) in enumerate(runs):
        m = corner if i in (1, 2, 3) else 0; n = max(1, int(round((L - 2 * m) / step)))
        for j in range(n): x, yy, a = f((m + (j + .5) * (L - 2 * m) / n) / L); fn((x, yy, z), a)
RE, RPE, WE = 9.62, 8.93, .94
sweep('stone', [(-.44, ZC), (-.22, ZC), (0, ZC)], RE, RPE, WE)
for x0, x1, y, z, up in ((RPE + .40, RW + .10, WE - .40, ZC + .002, 0), (RPE + .26, RW + .10, WE - .26, ZC + 1.605, 1)): X, Y = np.meshgrid(np.linspace(x0, x1, 5), np.linspace(-y, y, 8), indexing='ij'); add('stone', np.c_[X.ravel(), Y.ravel(), np.full(X.size, z)], gridf(5, 8), np.c_[X.ravel(), Y.ravel()], 'out', (9.5, 0, z + (1 if not up else -1)))
sweep('stone', rnd([(0, ZC), (0, ZC + .13), (.018, ZC + .135), (.018, ZC + .27), (.036, ZC + .275), (.036, ZC + .39)], .004), RE, RPE, WE); sweep('gilt', rnd([(.036, ZC + .39), *ovo(.036, ZC + .39, .085, ZC + .44, 5), (.085, ZC + .47), (.015, ZC + .485)], .003), RE, RPE, WE)
def fr_uv(UV, V): return np.c_[UV[:, 0] * .5 / .47 * .44 , (V[:, 2] - ZC - .485) / .455 * .22]
sweep('frieze', [(.015, z) for z in np.linspace(ZC + .485, ZC + .94, 4)], RE, RPE, WE, fr_uv, n_arc=30)
sweep('gilt', rnd([(.015, ZC + .94), *cyma(.02, ZC + .945, .075, ZC + 1.0, 6), (.09, ZC + 1.005)], .003), RE, RPE, WE); sweep('stone', rnd([(.09, ZC + 1.005), (.09, ZC + 1.115), (.16, ZC + 1.12)], .004), RE, RPE, WE)
sweep('gilt', [(.16, ZC + 1.12), *ovo(.165, ZC + 1.125, .225, ZC + 1.185, 6), (.235, ZC + 1.19)], RE, RPE, WE); sweep('stone', rnd([(.235, ZC + 1.19), (.235, ZC + 1.285), (.60, ZC + 1.29), (.60, ZC + 1.40)], .005), RE, RPE, WE)
sweep('gilt', rnd([(.60, ZC + 1.40), (.625, ZC + 1.405), *cyma(.63, ZC + 1.41, .735, ZC + 1.53, 9), (.745, ZC + 1.535), (.745, ZC + 1.57)], .003), RE, RPE, WE); sweep('stone', [(.745, ZC + 1.57), (.35, ZC + 1.60), (-.30, ZC + 1.61)], RE, RPE, WE)
along(.125, ZC + 1.062, RE, RPE, WE, .125, lambda p, a: box('gilt', p, (.075, .075, .095), 0, (0, 0, 0), .006, M=[[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]), corner=.03)
def egg(p, a, s=1.0, mat='gilt'):
    n, m = 9, 6; A, B = np.meshgrid(np.linspace(0, PI, n), np.linspace(-PI / 2, PI / 2, m), indexing='ij'); V = np.c_[(-.026 * np.sin(A) * np.cos(B)).ravel(), (.030 * np.cos(A) * np.cos(B) * (1 + .25 * np.sin(B))).ravel(), (.037 * np.sin(B)).ravel()] * s; add(mat, rotz(V, a) + p, gridf(n, m), V[:, 1:], 'out', np.array(p) + rotz([[.03, 0, 0]], a)[0])
along(.198, ZC + 1.158, RE, RPE, WE, .094, egg, corner=.02)
def modillion(p, a):
    """scroll bracket under the corona"""
    n = 15; t = np.linspace(0, 1, n); L, H = .30, .085; top = np.c_[-L / 2 + L * t, np.full(n, H * .5)]; low = np.c_[-L / 2 + L * t, H * .5 - H * (.55 + .45 * np.cos(t * PI * 1.0 + PI) * -1) * (1 - .12 * np.sin(t * PI)) ]; low[:, 1] = H * .5 - H * (1.0 - .62 * ss(.15, .75, 1 - t)) - .012 * np.sin(t * 3 * PI); w = np.array([-.058, -.040, -.014, 0, .014, .040, .058]); g = np.array([0, -.004, -.014, -.017, -.014, -.004, 0]); V = []
    for i in range(n):
        for q, e in zip(w, g): V.append((-low[i, 0], q, low[i, 1] + e))
    V = np.array(V); add('gilt', rotz(V, a) + p, gridf(n, 7), V[:, :2], 'out', np.array(p) + [0, 0, .12])
    for sg in (-1, 1): S = np.vstack([np.c_[-low[:, 0], np.full(n, sg * .058), low[:, 1]], np.c_[-top[:, 0], np.full(n, sg * .058), top[:, 1]]]); add('gilt', rotz(S, a) + p, gridf(2, n), S[:, ::2], 'out', p)
    for e, r in ((-L / 2 + .035, .040), (L / 2 - .028, .024)):
        q = np.linspace(0, 2 * PI, 13); W = np.linspace(-.066, .066, 5); A, B = np.meshgrid(q, W, indexing='ij'); rr = r * (1 - .16 * np.cos(B / .066 * PI) * .5); V = np.c_[(-e + rr * np.cos(A)).ravel(), B.ravel(), (H * .5 - H * (.62 if e < 0 else .28) + rr * np.sin(A)).ravel()]; add('gilt', rotz(V, a) + p, gridf(13, 5), V[:, :2], 'out', np.array(p) + rotz([[-e, 0, 0]], a)[0])
        for sg in (-1, 1): k = [(0, sg * .072, 0)] + [(r * math.cos(u), sg * .066, r * math.sin(u)) for u in q[:-1]]; V = np.array(k) + [-e, 0, H * .5 - H * (.62 if e < 0 else .28)]; add('gilt', rotz(V, a) + p, np.array([(0, j + 1, (j + 1) % 12 + 1) for j in range(12)]), V[:, ::2], 'out', np.array(p) + rotz([[-e, 0, 0]], a)[0])
along(.40, ZC + 1.285 - .045, RE, RPE, WE, .235, modillion, corner=.10)
def coffer(p, a): rosette_at(p, a)
# lion-less water spouts: small gilt palmettes standing on the cornice over the pier
for y in (-.80, 0, .80):
    pass
# --- columns
for sg in (-1, 1): column((RC, sg * CW), 0, ZP, ZC, CR, .74)
# --- pedestal: moulded block with a carved panel
def plinth_sweep(mat, prof, rp, w, re=RW + .02, nf=16, ns=6):
    P = [];
    for d, z in prof: q, y = rp - d, w + d; xs = math.sqrt(re * re - y * y); P.append(np.array([(xs + (q - xs) * t, -y) for t in np.linspace(0, 1, ns + 1)] + [(q, y * t) for t in np.linspace(-1, 1, nf + 1)] + [(q + (xs - q) * t, y) for t in np.linspace(0, 1, ns + 1)]))
    n = len(P[0]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P[0], axis=0).T))]; c = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))]; add(mat, np.vstack([np.c_[p, np.full(n, z)] for p, (d, z) in zip(P, prof)]), gridf(len(prof), n), np.c_[np.tile(s, len(prof)), np.repeat(c, n)] + uvr(), 'in' if False else 'out', (rp + .7, 0, np.mean([q[1] for q in prof])))
RP, WP = 8.74, 1.44
plinth_sweep('nero', rnd([(.10, 0), (.10, .17), (.085, .185)], .008), RP, WP); plinth_sweep('gilt', rnd([(.085, .185), *tor(.055, .185, .245, .030, 7), (.045, .25)], .002), RP, WP); plinth_sweep('stone', rnd([(.045, .25), *cyma(.045, .25, .004, .33, 6), (0, .335), (0, .60), (0, .93)], .004), RP, WP)
plinth_sweep('gilt', rnd([(0, .93), *cyma(.004, .935, .045, .985, 6), (.05, .99)], .002), RP, WP); plinth_sweep('stone', rnd([(.05, .99), (.085, .995), (.085, 1.07), (.105, 1.085), (.105, ZP - .008), (.09, ZP)], .006), RP, WP)
V = np.array([(x, y, ZP) for x in np.linspace(RP - .09, RW - .02, 8) for y in np.linspace(-WP - .09, WP + .09, 15)]); add('stone', V, gridf(8, 15), V[:, :2] + uvr(), 'out', (9, 0, 0))
def panel(mat, x, y0, y1, z0, z1, uv0, uv1, n=(18, 9), bow=0.0, sg=1):
    Y, Z = np.meshgrid(np.linspace(y0, y1, n[0]), np.linspace(z0, z1, n[1]), indexing='ij'); V = np.c_[np.full(Y.size, x), Y.ravel(), Z.ravel()]; U = np.c_[np.interp(Y.ravel(), [y0, y1], [uv0[0], uv1[0]]), np.interp(Z.ravel(), [z0, z1], [uv0[1], uv1[1]])]; add(mat, V, gridf(*n), U, 'out', (x + 1, 0, (z0 + z1) / 2))
panel('relief', RP - .006, .44, -.44, .355, .915, (1.05, .47), (1.97, 1.10));
for sg in (-1, 1): panel('rosso', RP - .004, sg * .54, sg * 1.34, .385, .885, (0, 0), (.8, .5), (10, 6))
def frame(x, y0, y1, z0, z1, w=.028, h=.016, mat='gilt'):
    for a, b, c, d in ((y0, z0, y1, z0), (y1, z0, y1, z1), (y1, z1, y0, z1), (y0, z1, y0, z0)):
        L = math.hypot(c - a, d - b); hor = abs(d - b) < 1e-6; box(mat, (x - h / 2 + .002, (a + c) / 2, (b + d) / 2), (h, (L + w) if hor else w, w if hor else (L - w)), 0, (0, 4 if hor else 0, 0 if hor else 2), .006)
frame(RP, -.47, .47, .345, .925);
for sg in (-1, 1): a, b = sorted((sg * .53, sg * 1.35)); frame(RP, a, b, .375, .895, .022)
# --- wall behind the columns, flanking pilasters with carved strips
def wallgrid(mat, x0, x1, z0, z1, d, m=.2, R=RW, a0=0, uvfn=None):
    nx, nz = max(2, int(abs(x1 - x0) / m) + 2), max(2, int((z1 - z0) / m) + 2); X, Z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz), indexing='ij'); UV = np.c_[X.ravel(), Z.ravel()]; add(mat, bend(X.ravel(), Z.ravel(), d, R, a0), gridf(nx, nz), UV + uvr() if uvfn is None else uvfn(UV), 'in', (R - 3, 0, (z0 + z1) / 2))
XP = 1.62
wallgrid('rosso', -1.06, 1.06, 1.55, 6.75, -.20);
for z0, z1 in ((ZP, 1.55), (6.75, ZC)): wallgrid('wall', -1.06, 1.06, z0, z1, -.20)
tube2('gilt', [(-.98, 1.55), (.98, 1.55), (.98, 6.75), (-.98, 6.75)], .030, .020, RW, -.21, closed=True) if False else None
for z in (1.55, 6.75): box('gilt', (RW - .215, 0, z), (.035, 1.96, .055), 0, (0, 8, 0), .010)
for sg in (-1, 1):
    box('stone', (RW - .21, sg * 1.02, (ZP + ZC) / 2), (.10, .10, ZC - ZP), 0, (0, 0, 24), .010)
    x = 1.33; box('stone', (RW - .17, sg * x, (ZP + ZC) / 2), (.34, .54, ZC - ZP), 0, (1, 3, 26), .010); y0, y1 = sg * x - .17, sg * x + .17
    for i in range(7): z0 = ZP + .42 + i * .765; panel('strip', RW - .345, y1, y0, z0, z0 + .765, (1.03, 1.15), (1.37, 1.99), (4, 6))
    box('gilt', (RW - .18, sg * x, ZP + .13), (.38, .60, .10), 0, (1, 2, 0), .03); box('gilt', (RW - .18, sg * x, ZP + .24), (.36, .57, .05), 0, (1, 2, 0), .02); box('gilt', (RW - .18, sg * x, ZC - .07), (.44, .66, .12), 0, (1, 2, 0), .03); box('stone', (RW - .18, sg * x, ZC - .17), (.38, .60, .08), 0, (1, 2, 0), .02)
    for j in range(3): V, F, UV = leaf(0, .34, .105, 0, .07, lambda z: np.full_like(np.asarray(z, float), .17), k=.8); add('gilt', np.c_[RW - .20 - V[:, 0] + .02, sg * x + (j - 1) * .175 + V[:, 1], V[:, 2] + ZC - .60], F, UV, 'out', (RW + .2, sg * x, ZC - .4))
# =============================================================================================================== twin windows
OBJ = 'window'; WX, WHW, SILL, SPR = 1.12, .78, .42, 5.52; XW = HB * RW * 2 - XP                      # x measured along the wall from the bay axis; window bay reaches +-XW2
XB = (2 * HB * RW - 2 * XP) / 2 + .02; DEP = .62
def archpts(cx, hw, z0, zs, n=22): return [(cx + hw, z0), *[(cx + hw * math.cos(t), zs + hw * math.sin(t)) for t in np.linspace(0, PI, n)], (cx - hw, z0)]
def holed(outer, holes, m):
    cu = bpy.data.curves.new('w', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'FRONT'
    for L in [outer] + [h[::-1] for h in holes]: s = cu.splines.new('POLY'); s.points.add(len(L) - 1); [setattr(p, 'co', (*q, 0, 1)) for p, q in zip(s.points, L)]; s.use_cyclic_u = True
    o = bpy.data.objects.new('w', cu); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); bm = bmesh.new(); bm.from_mesh(me); xs = np.array(outer)
    for ax in (0, 1):
        for x in np.arange(xs[:, ax].min() + m, xs[:, ax].max() - m * .3, m): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0) if ax == 0 else (0, x, 0), plane_no=(1, 0, 0) if ax == 0 else (0, 1, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.triangulate(bm, faces=bm.faces); V = np.array([v.co for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); return V, F
H = [archpts(s * WX, WHW, SILL, SPR) for s in (-1, 1)]; V, F = holed([(-XB, .30), (XB, .30), (XB, ZC + .02), (-XB, ZC + .02)], H, .24); add('wall', bend(V[:, 0], V[:, 1]), F, V[:, :2], 'in', (0, 0, 3))
arv = [(0, -.02), (0, .045), (.022, .060), (.040, .060), (.050, .045), (.130, .045), (.140, .070), (.165, .085), (.195, .085), (.215, .060), (.225, 0)]
def moulding(mat, path, prf, R=RW, closed=False, m=.2):
    path = np.array(path); T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[T[:, 1], -T[:, 0]]; V = np.vstack([bend(*(path + N * a).T, -d, R) for a, d in prf]); n = len(path); s = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]; c = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prf), axis=0).T))]
    add(mat, V, gridf(len(prf), n), np.c_[np.tile(s, len(prf)), np.repeat(c, n)] + uvr(), 'in', (0, 0, path[:, 1].mean()))
for s in (-1, 1):
    A = [(s * WX + WHW * math.cos(t), SPR + WHW * math.sin(t)) for t in np.linspace(0, PI, 26)]; side = s * (WX + WHW); J = sub([(side, SILL), (side, SPR)], .35); jr = J if s > 0 else [(s * WX + WHW, z) for z in (SPR - .02,)]
    P = (sub([(s * WX + WHW, SILL if s > 0 else SPR - .02), (s * WX + WHW, SPR)], .35)[:-1] + A + sub([(s * WX - WHW, SPR), (s * WX - WHW, SILL if s < 0 else SPR - .02)], .35)[1:]); moulding('stone', P, arv[:6]); moulding('gilt', P, arv[5:9]); moulding('stone', P, arv[8:])
    L = np.array(sub(H[0 if s < 0 else 1] + [H[0 if s < 0 else 1][0]], .30))[:-1]; ds = [0, .14, .32, DEP]; n = len(L); V = np.vstack([bend(*L.T, d) for d in ds]); add('stone', V, np.array([(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)]), np.c_[np.tile(np.arange(n) * .28, 4), np.repeat(ds, n)] + uvr(), 'in', bend([s * WX], 3, DEP / 2)[0])
    # keystone: an acanthus console
    box('gilt', bend([0], SPR + WHW + .115, -.075)[0] - [0, 0, 0], (.13, .17, .30), s * WX / RW, (1, 1, 2), .02); V, F_, UV = leaf(0, .34, .085, 0, .07, lambda z: np.full_like(np.asarray(z, float), .10), k=.8); V = np.c_[RW - .10 - V[:, 0], V[:, 1], SPR + WHW + .28 - V[:, 2]]; add('gilt', rotz(V, s * WX / RW), F_, UV, 'out', rotz([[RW, 0, SPR + WHW + .1]], s * WX / RW)[0])
# spandrel between the arches: carved roundel and gilt band
def disc_relief(mat, x, z, r, uvc, uvr_, d=-.01, n=28, R=RW):
    q = np.linspace(0, 2 * PI, n, endpoint=False); K = [0, .5, 1]; P = np.array([(x, z)] + [(x + r * k * math.cos(t), z + r * k * math.sin(t)) for k in K[1:] for t in q]); U = np.array([uvc] + [(uvc[0] - uvr_ * k * math.cos(t), uvc[1] + uvr_ * k * math.sin(t)) for k in K[1:] for t in q]); F = [(0, 1 + j, 1 + (j + 1) % n, 1 + (j + 1) % n) for j in range(n)] + [(1 + j, 1 + n + j, 1 + n + (j + 1) % n, 1 + (j + 1) % n) for j in range(n)]; add(mat, bend(P[:, 0], P[:, 1], d, R), np.array(F), U, 'in', (0, 0, z))
disc_relief('relief', 0, 6.62, .30, (1.71, 1.43), .29); ring = lambda x, z, r, n=28: [(x + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, 2 * PI, n, endpoint=False)]; tube2('gilt', ring(0, 6.62, .325), .028, .022, RW, -.012, closed=True)
for s in (-1, 1): disc_relief('relief', s * 1.98, 6.72, .22, (1.71, 1.43), .29); tube2('gilt', ring(s * 1.98, 6.72, .24), .022, .020, RW, -.012, closed=True)
# base step under the windows
base = [(.16, 0), (.16, .13), (.14, .145), (.10, .15), (.10, .27), (.075, .29), (.075, .40), (.09, .405), (.09, SILL + .005), (-DEP, SILL + .012)]
for (m0, i0, i1) in (('nero', 0, 4), ('stone', 3, 10)): P = np.array(base[i0:i1]); X = np.linspace(-XB, XB, 24); V = np.vstack([bend(X, z, -d) for d, z in P]); add(m0, V, gridf(len(P), 24), np.c_[np.tile(X, len(P)), np.repeat(np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))], 24)] + uvr(), 'in' if i0 == 0 else 'in', (0, 0, .2) if i0 == 0 else (4, 0, 2.2))
# slender column between the windows on its own pedestal
cx = RW - .16; box('nero', (cx, 0, .10), (.62, .62, .20), 0, (1, 1, 0), .012); box('stone', (cx, 0, .58), (.50, .50, .76), 0, (2, 2, 3), .010); box('gilt', (cx, 0, .235), (.56, .56, .07), 0, (1, 1, 0), .022); box('gilt', (cx, 0, .945), (.55, .55, .05), 0, (1, 1, 0), .018); box('stone', (cx, 0, 1.0), (.62, .62, .07), 0, (1, 1, 0), .014);
panel('rosso', cx - .252, .17, -.17, .36, .84, (0, 0), (.34, .48), (4, 4)); frame(cx - .25, -.18, .18, .35, .85, .018, .012); column((cx, 0), 0, 1.035, SPR + .02, .185, .44, 20, 32, 16, True, True)
box('stone', (cx + .02, 0, SPR + .09), (.52, .66, .14), 0, (1, 2, 1), .012); box('gilt', (cx + .02, 0, SPR + .175), (.58, .72, .05), 0, (1, 2, 0), .018)
# bronze joinery and tracery
dW = DEP - .16
for s in (-1, 1):
    c = s * WX; fr = archpts(c, WHW - .035, SILL + .03, SPR, 26); fr = sub(fr, .5); tube2('bronze', fr + [], .038, .05, RW, dW); tube2('bronze', sub([(c - WHW + .02, SILL + .05), (c + WHW - .02, SILL + .05)], .4), .045, .05, RW, dW); tube2('gilt', [(p[0] + (c - p[0]) * .058, p[1] - (.0 if p[1] < SPR else (p[1] - SPR) * .058)) for p in fr], .007, .010, RW, dW - .05)
    zz = [.95, 2.10, 3.02, 3.94, 4.86]
    for x in (-.27, .27): tube2('bronze', sub([(c + x, SILL + .05), (c + x, SPR + .02)], .6), .011, .022, RW, dW)
    tube2('bronze', sub([(c, SILL + .05), (c, SPR + .0)], .6), .021, .034, RW, dW)
    for z in zz: tube2('bronze', sub([(c - WHW + .03, z), (c + WHW - .03, z)], .5), .011, .022, RW, dW)
    tube2('bronze', sub([(c - WHW + .03, SPR), (c + WHW - .03, SPR)], .5), .024, .034, RW, dW)
    r0 = .335; o = (c, SPR + .385); tube2('bronze', ring(*o, r0, 36), .015, .026, RW, dW, closed=True); tube2('bronze', ring(*o, .085, 18), .012, .024, RW, dW, closed=True)
    for i in range(6): a = i * PI / 3 + PI / 6; tube2('bronze', [(o[0] + math.cos(a) * r0 * .635 + .105 * math.cos(q), o[1] + math.sin(a) * r0 * .635 + .105 * math.sin(q)) for q in np.linspace(0, 2 * PI, 18, endpoint=False)], .008, .018, RW, dW, closed=True)
    for q in (-1, 1): tube2('bronze', [(c + q * (.27 + .02 * t), SPR + .02 + .42 * t) for t in np.linspace(0, 1, 6)] + [(c + q * (.32 + .12 * math.sin(t)), SPR + .44 + .10 * (1 - math.cos(t))) for t in np.linspace(.3, 1.4, 5)] if False else [(c + q * .50, SPR), (c + q * .47, SPR + .14), (c + q * .385, SPR + .24)], .009, .018, RW, dW)
    o = (c, 1.525); tube2('bronze', ring(*o, .345, 36), .014, .024, RW, dW, closed=True); tube2('gilt', ring(*o, .285, 32), .007, .014, RW, dW - .006, closed=True)
    for i in range(8): a = i * PI / 4; tube2('gilt', [(o[0] + math.cos(a + .55 * math.sin(t * PI)) * .285 * t, o[1] + math.sin(a + .55 * math.sin(t * PI)) * .285 * t) for t in np.linspace(.18, 1, 8)], .006, .012, RW, dW - .004)
    disc_relief('gilt', *o, .055, (.5, .5), .05, dW - .03, 14); box('gilt', bend([0], 2.95, dW - .055)[0], (.03, .035, .16), c / RW, (0, 0, 0), .008); box('gilt', bend([.0], 2.86, dW - .085)[0], (.025, .11, .018), (c + .05) / RW, (0, 0, 0), .006)
    P = np.array([(c - WHW + .03, SILL + .05), (c + WHW - .03, SILL + .05)] + [(c + (WHW - .03) * math.cos(t), SPR + (WHW - .03) * math.sin(t)) for t in np.linspace(0, PI, 18)]); V = np.vstack([bend(*P.T, dW + .005), bend([c], 3.0, dW + .005)]); n = len(P); add('glass', V, np.array([(j, (j + 1) % n, n) for j in range(n)]), np.vstack([P, [[c, 3.0]]]), 'in', (0, 0, 3))
# terrace and balustrade outside
X = np.linspace(-1.02, 1.02, 14) * HB; Rr = np.linspace(RW + DEP - .02, 13.9, 8); A, B = np.meshgrid(X, Rr, indexing='ij'); add('extfloor', np.c_[(B * np.cos(A)).ravel(), (B * np.sin(A)).ravel(), np.full(A.size, .02)], gridf(14, 8), np.c_[(A * 12).ravel(), B.ravel()], 'out', (12, 0, -2))
bal = [(.060, 0), (.060, .035), (.040, .05), (.030, .085), (.045, .13), (.066, .20), (.060, .28), (.036, .38), (.028, .44), (.040, .46), (.040, .49), (.055, .50), (.055, .54)]; RB = 13.45; nb = 26
for i in range(nb):
    a = (i + .5) / nb * 2 * HB - HB
    if i % 13 == 6: box('ext', (RB, 0, .50), (.42, .42, 1.0), a, (1, 1, 2), .015); box('ext', (RB, 0, 1.06), (.52, .52, .10), a, (0, 0, 0), .02); rev('ext', [(0, 1.62), (.05, 1.61), (.13, 1.56), (.19, 1.46), (.20, 1.38), (.16, 1.28), (.09, 1.22), (.07, 1.17), (.12, 1.14), (.12, 1.10)], 16, (RB * math.cos(a), RB * math.sin(a), 0))
    else: rev('ext', [(r * 1.15, z + .24) for r, z in bal], 9, (RB * math.cos(a), RB * math.sin(a), 0))
for prof in ([(RB - .20, .02), (RB - .20, .22), (RB - .15, .25), (RB + .15, .25), (RB + .20, .02)], [(RB - .13, .78), (RB - .17, .81), (RB - .17, .90), (RB - .13, .935), (RB + .13, .935), (RB + .17, .90), (RB + .17, .81), (RB + .13, .78), (RB - .13, .78)]): rev('ext', prof, 22, (0, 0, 0), -HB, HB, 'out', (RB, 0, np.mean([q[1] for q in prof])), ru=RB)
# =============================================================================================================== lunette storey
OBJ = 'upper'; XU = HB * RD
def ubend(x, z, d=0): return bend(x, z, d, RD)
bl = [(-.02, ZE - .01), (-.02, ZE + .20), (0.0, ZE + .22), (0, ZS - .07), (-.05, ZS - .05), (-.05, ZS)]; X = np.linspace(-XU, XU, 40)
for pr, m0 in ((bl[:4], 'stone'), (bl[3:], 'gilt')): P = np.array(sub(pr, .2)); V = np.vstack([ubend(X, z, d) for d, z in P]); add(m0, V, gridf(len(P), 40), np.c_[np.tile(X, len(P)), np.repeat(np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))], 40)] + uvr(), 'in', (0, 0, 9.2))
RO = RA + .44; hole = [(RO, ZS), *[(RO * math.cos(t), ZS + RO * math.sin(t)) for t in np.linspace(0, PI, 48)][1:], ]; V, F = holed([(-XU, ZS), (-RO - 1e-3, ZS), *[(-(RO + 1e-3) * math.cos(t), ZS + (RO + 1e-3) * math.sin(t)) for t in np.linspace(0, PI, 48)][1:-1], (RO + 1e-3, ZS), (XU, ZS), (XU, ZR), (-XU, ZR)], [], .22)
def spuv(UV):
    s = np.sign(UV[:, 0]); u = (XU - np.abs(UV[:, 0])) / 2.12; v = .46 + (UV[:, 1] - ZS + .05) / 2.12; return np.c_[np.clip(u, 0, 1.0), np.clip(v, .465, 1.995)]
add('spandrel', ubend(V[:, 0], V[:, 1]), F, spuv(V), 'in', (0, 0, ZS))
A = [(math.cos(t), math.sin(t)) for t in np.linspace(0, PI, 54)]
def arch(mat, prf):
    V = np.vstack([ubend([r * c for c, s in A], np.array([ZS + r * s for c, s in A]), -d) for r, d in prf]); n = len(A); q = np.linspace(0, PI * RA, n); c = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prf), axis=0).T))]; add(mat, V, gridf(len(prf), n), np.c_[np.tile(q, len(prf)), np.repeat(c, n)] + uvr(), 'in', (0, 0, ZS + .5))
arch('stone', rnd([(RO, 0), (RO, .10), (RO - .06, .13)], .01)); arch('gilt', [(RO - .06, .13), (RO - .09, .155), (RO - .13, .155), (RO - .16, .12), (RO - .17, .09)]); arch('stone', rnd([(RO - .17, .09), (RO - .32, .09)], .004)); arch('gilt', [(RO - .32, .09), (RO - .335, .12), (RO - .37, .135), (RO - .405, .12), (RO - .42, .08), (RA, .05)]); arch('stone', [(RA, .05), (RA, -.05)]); arch('coffer', [(RA, -.05), (RA, -.38), (RA, -.72)]); arch('gilt', [(RA, -.72), (RA - .03, -.73), (RA - .05, -.76), (RA - .05, -.80), (RA - .03, -.84)]); arch('stone', [(RA - .03, -.84), (RA - .10, -.85), (RA - .10, -.92)])
for i in range(46):                                                                              # egg moulding on the great arches
    t = (i + .5) / 46 * PI; r = RO - .245; p = ubend([r * math.cos(t)], ZS + r * math.sin(t), -.09)[0]; V = np.array([(-.030 * math.sin(a) * math.cos(b), .052 * math.cos(a) * math.cos(b), .040 * math.sin(b)) for a in np.linspace(0, PI, 9) for b in np.linspace(-PI / 2, PI / 2, 6)]); c, s = math.cos(t - PI / 2), math.sin(t - PI / 2); V = np.c_[V[:, 0], V[:, 1] * c - V[:, 2] * s, V[:, 1] * s + V[:, 2] * c]; add('gilt', rotz(V, r * math.cos(t) / RD) + p, gridf(9, 6), V[:, 1:], 'out', p * [1.004, 1.004, 1])
LR = RD + .92; hw, s0, s1 = .56, 9.86, 10.78; HL = archpts(0, hw, s0, s1, 20); rl = RA - .09; kl = LR / RD; V, F = holed([(-rl * kl, ZS), (rl * kl, ZS), *[(rl * kl * math.cos(t), ZS + rl * math.sin(t)) for t in np.linspace(0, PI, 40)][1:-1]], [HL], .24); add('wall', bend(V[:, 0], V[:, 1], 0, LR), F, V[:, :2], 'in', (0, 0, 10))
moulding('stone', sub([(hw, s0), (hw, s1)], .3)[:-1] + [(hw * math.cos(t), s1 + hw * math.sin(t)) for t in np.linspace(0, PI, 22)] + sub([(-hw, s1), (-hw, s0)], .3)[1:], [(0, -.02), (0, .05), (.03, .07), (.10, .07)], LR); moulding('gilt', sub([(hw, s0), (hw, s1)], .3)[:-1] + [(hw * math.cos(t), s1 + hw * math.sin(t)) for t in np.linspace(0, PI, 22)] + sub([(-hw, s1), (-hw, s0)], .3)[1:], [(.10, .07), (.115, .095), (.145, .095), (.16, .06), (.165, 0)], LR); box('stone', (LR - .06, 0, s0 - .05), (.22, 2 * hw + .42, .10), 0, (1, 6, 0), .015); box('gilt', (LR - .05, 0, s0 - .12), (.16, 2 * hw + .32, .05), 0, (1, 6, 0), .015)
L = np.array(sub(HL + [HL[0]], .25))[:-1]; n = len(L); V = np.vstack([bend(*L.T, d, LR) for d in (0, .2, .42)]); add('stone', V, np.array([(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)]), np.c_[np.tile(np.arange(n) * .24, 3), np.repeat([0, .2, .42], n)], 'in', bend([0], 10.4, .2, LR)[0])
tube2('bronze', sub(HL, .4), .03, .035, LR, .32); [tube2('bronze', sub([(x, s0), (x, s1 + math.sqrt(hw * hw - x * x))], .4), .012, .02, LR, .32) for x in (-.19, .19)]; [tube2('bronze', sub([(-hw, z), (hw, z)], .3), .012, .02, LR, .32) for z in (s0 + .46, s1)]
X, Rr = np.meshgrid(np.linspace(-RA - .1, RA + .1, 22), np.linspace(RD - .02, LR + .02, 5), indexing='ij'); add('stone', np.c_[(Rr * np.cos(X / RD)).ravel(), (Rr * np.sin(X / RD)).ravel(), np.full(X.size, ZS)], gridf(22, 5), np.c_[X.ravel(), Rr.ravel()], 'out', (RD, 0, 8))
# ring cornice under the dome
for m0, pr in (('gilt', [(0, ZR), *ovo(-.01, ZR + .005, -.075, ZR + .07, 5), (-.085, ZR + .075)]), ('stone', rnd([(-.085, ZR + .075), (-.085, ZR + .19), (-.13, ZR + .195)], .004)), ('gilt', [(-.13, ZR + .195), *ovo(-.135, ZR + .20, -.215, ZR + .28, 6), (-.225, ZR + .285)]), ('stone', rnd([(-.225, ZR + .285), (-.46, ZR + .30), (-.46, ZR + .42)], .005)), ('gilt', rnd([(-.46, ZR + .42), *cyma(-.475, ZR + .425, -.60, ZR + .56, 8), (-.61, ZR + .60)], .003)), ('stone', [(-.61, ZR + .60), (-.40, ZR + .62), (-.40, ZD)])):
    P = np.array(pr); X = np.linspace(-XU, XU, 40); V = np.vstack([ubend(X, z, d) for d, z in P]); add(m0, V, gridf(len(P), 40), np.c_[np.tile(X, len(P)), np.repeat(np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))], 40)] + uvr(), 'in', (0, 0, P[:, 1].mean()))
for i in range(60): a = ((i + .5) / 60 * 2 - 1) * HB; box('gilt', (RD - .155, 0, ZR + .14), (.09, .075, .085), a, (0, 0, 0), .006)
for i in range(30): a = ((i + .5) / 30 * 2 - 1) * HB; modillion_ = rotz([[RD - .345, 0, ZR + .255]], a)[0]; modillion(tuple(modillion_), a)
# =============================================================================================================== dome
OBJ = 'dome'; RO_, HD = RD - .40, 5.3; ER = 1.62 / RO_; e1 = math.acos(ER); NR = 8                                    # flutes per bay
def dm(t, e, d=0): c, s = np.cos(e), np.sin(e); n = np.stack([c / RO_, s / HD]); n = n / np.linalg.norm(n, axis=0); r, z = RO_ * c + n[0] * d, HD * s + n[1] * d; return np.stack([r * np.cos(t), r * np.sin(t), ZD + z], -1)
def dpatch(mat, t0, t1, e0_, e1_, nt, ne, d=0): T, E = np.meshgrid(np.linspace(t0, t1, nt + 1), np.linspace(e0_, e1_, ne + 1), indexing='ij'); add(mat, dm(T.ravel(), E.ravel(), d if np.isscalar(d) else d(T, E).ravel()), gridf(nt + 1, ne + 1), np.c_[(T * 5).ravel(), (E * RO_).ravel()], 'in', (0, 0, ZD))
bands = [(.0, .055, 'stone'), (.055, .085, 'gilt'), (.085, .72, 'f'), (.72, .755, 'gilt'), (.755, .80, 'stone'), (.80, .83, 'gilt'), (.83, 1.225, 'f'), (1.225, 1.26, 'gilt'), (1.26, e1, 'stone')]
for a, b, m0 in bands:
    if m0 != 'f': dpatch(m0, -HB, HB, a, b, 40, 2 if m0 == 'gilt' else 3, (lambda T, E, a=a, b=b: -.055 * np.clip(np.sin((E - a) / (b - a) * PI), 0, 1) ** .7) if m0 == 'gilt' else 0); continue
    w = 2 * HB / NR;
    for i in range(NR):                                                                            # deep fluted panels with round heads
        t0 = -HB + i * w; g = 13; ee = np.linspace(a, b, 16); T, E = np.meshgrid(np.linspace(0, 1, g), ee, indexing='ij'); rr = RO_ * np.cos(E) * w / 2; y = np.abs(T - .5) * 2 * rr; rad = rr * .80; asp = RO_ * .80; dz0, dz1 = (E - a) * asp, (b - E) * asp
        cap = np.where(dz1 < rad, np.sqrt(np.clip(rad ** 2 - (rad - dz1) ** 2, 0, None)), rad); cap = np.where(dz0 < rad, np.minimum(cap, np.sqrt(np.clip(rad ** 2 - (rad - dz0) ** 2, 0, None))), cap); inside = cap - y; dep = .17 * ss(0, .10, inside) + .02 * ss(-.02, .0, inside); add('wall', dm((t0 + T * w).ravel(), E.ravel(), dep.ravel()), gridf(g, 16), np.c_[(T * 1.1).ravel(), (E * RO_).ravel()] + uvr(), 'in', (0, 0, ZD))
zo = ZD + HD * math.sin(e1); rev('gilt', [(1.62, zo), (1.56, zo - .05), (1.48, zo - .05), (1.42, zo + .01)], 12, (0, 0, 0), -HB, HB, 'in', (0, 0, zo - 1), ru=1.5); rev('stone', [(1.42, zo + .01), (1.42, zo + 1.3)], 12, (0, 0, 0), -HB, HB, 'in', (0, 0, zo), ru=1.4)
# =============================================================================================================== floor: raised gilt rings, carpet bed
OBJ = 'ring'; seg = 256
def fl(mat, prof, sg=seg, m=.2): rev(mat, prof, sg, ru=prof[0][0], ref=(0, 0, -30), uvo=(0, 0))
fl('stone', rnd([(5.98, .0), (5.98, .030), (5.955, .040), (5.86, .042)], .006)); fl('gilt', [(5.86, .042), (5.85, .062), (5.83, .080), (5.80, .088), (5.77, .080), (5.75, .062), (5.745, .046)]); fl('nero', [(5.745, .046), (5.53, .046)]); fl('gilt', [(5.53, .046), (5.525, .060), (5.505, .073), (5.48, .078), (5.455, .072), (5.435, .058), (5.425, .012)])
NG = 300
for i in range(NG):
    a = i / NG * 2 * PI; r = 5.637; q, w = np.linspace(0, 2 * PI, 13), np.linspace(0, PI / 2, 5); Q, B = np.meshgrid(q, w, indexing='ij'); V = np.c_[(.062 * np.cos(Q) * np.cos(B) * 1.0).ravel(), (.040 * np.sin(Q) * np.cos(B) * (1 - .28 * np.cos(Q))).ravel(), (.034 * np.sin(B)).ravel()]; add('gilt', rotz(V + [r, 0, .046], a), gridf(13, 5), V[:, :2], 'out', (r * math.cos(a), r * math.sin(a), 0))
    b = (i + .5) / NG * 2 * PI; D = np.array([(-.080, 0, 0), (-.050, .010, 0), (.082, .015, 0), (.082, -.015, 0), (-.050, -.010, 0), (-.045, 0, .016), (.082, 0, .026)]); add('gilt', rotz(D + [r, 0, .046], b), np.array([(0, 1, 5, 5), (1, 2, 6, 5), (2, 3, 6, 6), (3, 4, 5, 6), (4, 0, 5, 5)]), D[:, :2], 'out', (r * math.cos(b), r * math.sin(b), 0))
fl('gilt', [(2.72, .012), (2.71, .030), (2.69, .040), (2.665, .043), (2.64, .040), (2.62, .030), (2.61, .024)]); fl('nero', [(2.61, .024), (2.53, .022)]); fl('gilt', [(2.53, .022), (2.525, .028), (2.51, .032), (2.495, .028), (2.485, .0)])
# =============================================================================================================== meshes
SMOOTH = 36; sc = bpy.context.scene; tot = 0; stat = {}
for (ob, mat), (Vs, Us, Fs, _) in acc.items():
    V, U, F = np.vstack(Vs), np.vstack(Us), np.vstack(Fs); tri = F[:, 2] == F[:, 3]; me = bpy.data.meshes.new(f'{ob}.{mat}'); me.from_pydata(V.tolist(), [], [tuple(f[:3]) if t else tuple(f) for f, t in zip(F.tolist(), tri)]); l = me.uv_layers.new(name='UVMap'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', U[vi].ravel().astype(np.float32))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(f'{ob}.{mat}', me); sc.collection.objects.link(o); me.shade_smooth()
    m = o.modifiers.new('es', 'EDGE_SPLIT'); m.use_edge_angle = True; m.split_angle = math.radians(SMOOTH); dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me2; me2.name = f'{ob}.{mat}'; n = len(me2.vertices); t = sum(len(p.vertices) - 2 for p in me2.polygons); s = stat.setdefault(ob, [0, 0]); s[0] += n; s[1] += t
for k, (n, t) in stat.items(): c = 1 if k == 'ring' else NB; tot += t * c; print(f'HALL {k:8} {n:7} verts {t:7} tris  x{c}')
print('HALL total tris', tot); bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/.cache/geo/hall.blend', compress=False)
