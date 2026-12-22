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
sweep('gilt', [(.600, ZC + 1.398), (.617, ZC + 1.401), (.629, ZC + 1.410), (.633, ZC + 1.422), (.629, ZC + 1.434), (.618, ZC + 1.442)], RE, RPE, WE); sweep('stucco', rnd([(.618, ZC + 1.441), (.626, ZC + 1.446), *cyma(.630, ZC + 1.450, .728, ZC + 1.532, 11), (.734, ZC + 1.534)], .002), RE, RPE, WE)      # crown moulding: ivory between a gilt bead and a gilt fillet
sweep('gilt', [(.734, ZC + 1.533), (.747, ZC + 1.537), (.754, ZC + 1.548), (.754, ZC + 1.560), (.747, ZC + 1.571), (.736, ZC + 1.574)], RE, RPE, WE); sweep('stone', [(.738, ZC + 1.573), (.35, ZC + 1.60), (-.30, ZC + 1.61)], RE, RPE, WE)
along(.125, ZC + 1.062, RE, RPE, WE, .125, lambda p, a: box('gilt', p, (.075, .075, .095), 0, (0, 0, 0), .006, M=[[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]), corner=.03)
def egg(p, a, s=1.0, mat='gilt'):
    n, m = 9, 6; A, B = np.meshgrid(np.linspace(0, PI, n), np.linspace(-PI / 2, PI / 2, m), indexing='ij'); V = np.c_[(-.026 * np.sin(A) * np.cos(B)).ravel(), (.030 * np.cos(A) * np.cos(B) * (1 + .25 * np.sin(B))).ravel(), (.037 * np.sin(B)).ravel()] * s; add(mat, rotz(V, a) + p, gridf(n, m), V[:, 1:], 'out', np.array(p) + rotz([[.03, 0, 0]], a)[0])
along(.198, ZC + 1.158, RE, RPE, WE, .094, egg, corner=.02)
def modillion(p, a, mat='gilt', k=1.):
    """scroll bracket under the corona: the great volute at the wall, the small one in front, a leaf along its belly"""
    n = 15; t = np.linspace(0, 1, n); L, H = .30, .085; top = np.c_[-L / 2 + L * t, np.full(n, H * .5)]; low = np.c_[-L / 2 + L * t, H * .5 - H * (.55 + .45 * np.cos(t * PI * 1.0 + PI) * -1) * (1 - .12 * np.sin(t * PI)) ]; low[:, 1] = H * .5 - H * (1.0 - .62 * ss(.15, .75, t)) - .012 * np.sin(t * 3 * PI); w = np.array([-.058, -.040, -.014, 0, .014, .040, .058]); g = np.array([0, -.004, -.014, -.017, -.014, -.004, 0]); V = []
    for i in range(n):
        for q, e in zip(w, g): V.append((-low[i, 0], q, low[i, 1] + e))
    V = np.array(V); add(mat, rotz(V * k, a) + p, gridf(n, 7), V[:, :2], 'out', np.array(p) + [0, 0, .12])
    for sg in (-1, 1): S = np.vstack([np.c_[-low[:, 0], np.full(n, sg * .058), low[:, 1]], np.c_[-top[:, 0], np.full(n, sg * .058), top[:, 1]]]); add(mat, rotz(S * k, a) + p, gridf(2, n), S[:, ::2], 'out', p)
    for e, r in ((-L / 2 + .035, .040), (L / 2 - .028, .024)):
        q = np.linspace(0, 2 * PI, 13); W = np.linspace(-.066, .066, 5); A, B = np.meshgrid(q, W, indexing='ij'); rr = r * (1 - .16 * np.cos(B / .066 * PI) * .5); V = np.c_[(-e + rr * np.cos(A)).ravel(), B.ravel(), (H * .5 - H * (.62 if e < 0 else .28) + rr * np.sin(A)).ravel()]; add(mat, rotz(V * k, a) + p, gridf(13, 5), V[:, :2], 'out', np.array(p) + rotz([[-e * k, 0, 0]], a)[0])
        for sg in (-1, 1): D = [(0, sg * .072, 0)] + [(r * math.cos(u), sg * .066, r * math.sin(u)) for u in q[:-1]]; V = np.array(D) + [-e, 0, H * .5 - H * (.62 if e < 0 else .28)]; add(mat, rotz(V * k, a) + p, np.array([(0, j + 1, (j + 1) % 12 + 1) for j in range(12)]), V[:, ::2], 'out', np.array(p) + rotz([[-e * k, 0, 0]], a)[0])
def bracket(p, a):
    modillion(p, a); M = [[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]; box('gilt', p + rotz([[-.004, 0, .0385]], a)[0], (.332, .150, .018), 0, (0, 0, 0), .004, M=M); box('gilt', p + rotz([[.0, 0, .024]], a)[0], (.312, .128, .014), 0, (0, 0, 0), .004, M=M)
    V, F, UV = leaf(0, .225, .066, 0, .030, lambda z: np.full_like(np.asarray(z, float), 1.), k=.62, nu=13, nv=9); t = V[:, 2] / .30 + .12; z = .0425 - .085 * (1.0 - .62 * ss(.15, .75, t)) - .012 * np.sin(np.clip(t, 0, 1) * 3 * np.pi) - (V[:, 0] - .992); add('gilt', rotz(np.c_[.15 - t * .30, V[:, 1], z], a) + p, F, UV, 'out', np.array(p) + [0, 0, .12])
along(.40, ZC + 1.285 - .045, RE, RPE, WE, .235, bracket, corner=.10)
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
    Y, Z = np.meshgrid(np.linspace(y0, y1, n[0]), np.linspace(z0, z1, n[1]), indexing='ij'); V = np.c_[np.full(Y.size, x), Y.ravel(), Z.ravel()]; f = lambda v, a, b, p, q: p + (q - p) * (v - a) / (b - a); U = np.c_[f(Y.ravel(), y0, y1, uv0[0], uv1[0]), f(Z.ravel(), z0, z1, uv0[1], uv1[1])]; add(mat, V, gridf(*n), U, 'out', (x + 1, 0, (z0 + z1) / 2))        # not np.interp: y may run downwards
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
# =============================================================================================================== vault: everything above the great cornice is modelled plaster, gold only in hairlines
# Bays of the storey are centred on the windows, bays of the dome on the piers. Heights p are metres in front of the surface.
OBJ = 'upper'; XU = HB * RD; WALL = -.86                                                        # wall of the lunette
def ubend(x, z, d=0): return bend(x, z, d, RD)
def leng(P): return np.r_[0, np.cumsum(np.hypot(*np.diff(np.asarray(P, float), axis=0).T))]
def run(mat, pr, n=64, half=XU):
    """horizontal moulding, pr = (p, z)"""
    P = np.array(pr); X = np.linspace(-half, half, n); add(mat, np.vstack([ubend(X, z, -p) for p, z in P]), gridf(len(P), n), np.c_[np.tile(X, len(P)), np.repeat(leng(P), n)] + uvr(), 'in', (0, 0, P[:, 1].mean()))
def arch(mat, prf, n=72, flat=False):
    """moulding round the great arch, prf = (radius, p)"""
    t = np.linspace(0, PI, n); V = np.vstack([ubend(r * np.cos(t), ZS + r * np.sin(t), -p) for r, p in prf]); add(mat, V, gridf(len(prf), n), np.c_[np.tile(t * np.mean([r for r, _ in prf]), len(prf)), np.repeat(leng(prf), n)] + uvr(), 'in', (0, 0, ZS + .5))
def tongue(mat, S, a, hw, b0, b1, h, ref, nu=7, nv=3, f0=.2, f1=.2, sa=1., sb=1., e=1.):
    """a half-round rib with rounded ends on the surface S(a, b, p); hw = half width in a, may depend on b"""
    q = 1 - np.cos(np.linspace(0, PI / 2, 5)); v = np.r_[f0 * q if f0 else [0.], np.linspace(f0, 1 - f1, nv + 2)[1:-1], 1 - f1 * q[::-1] if f1 else [1.]]; cap = lambda x, f: np.sqrt(np.clip(1 - (1 - np.clip(x / f, 0, 1)) ** 2, 1e-3, 1)) if f else np.ones_like(x)
    c = np.minimum(cap(v, f0), cap(1 - v, f1)); U, K = np.meshgrid(np.sin(np.linspace(-PI / 2, PI / 2, nu)), np.arange(len(v)), indexing='ij'); b = b0 + (b1 - b0) * v[K]; w = hw(b) if callable(hw) else hw; A = a + U * w * c[K]
    add(mat, S(A.ravel(), b.ravel(), (h * np.sqrt(np.clip(1 - U * U, 0, 1)) ** e * c[K]).ravel()), gridf(nu, len(v)), np.c_[(A * sa).ravel(), (b * sb).ravel()], 'in', ref)
def on_arch(base): return lambda t, r, p: ubend(r * np.cos(t), ZS + r * np.sin(t), -(np.interp(r, *base) + p))
# blocking course the arches spring from
run('stucco', rnd([(.02, ZE - .01), (.02, ZE + .20), (0, ZE + .22), (0, ZS - .10), (.045, ZS - .085), (.045, ZS)], .008)); run('gilt', [(.045, ZS - .083), (.058, ZS - .076), (.062, ZS - .066), (.058, ZS - .056), (.045, ZS - .049)])
# spandrels: carved scrolls in a moulded frame (relief atlas, x 1 unit = 2.12 m)
RO, RH = 2.99, 2.975; V, F = holed([(-XU, ZS - .11), (-RH, ZS - .11), *[(-RH * math.cos(t), ZS + RH * math.sin(t)) for t in np.linspace(0, PI, 72)], (RH, ZS - .11), (XU, ZS - .11), (XU, ZR + .02), (-XU, ZR + .02)], [], .15)
def spuv(UV): return np.c_[np.clip((XU - np.abs(UV[:, 0])) / 2.12, 0, 1.0), np.clip(.46 + (UV[:, 1] - ZS + .05) / 2.12, .465, 1.995)]
add('spandrel', ubend(V[:, 0], V[:, 1]), F, spuv(V), 'in', (0, 0, ZS))
# great arch, from the outside in: fillet, ribbed ovolo, gold hairline, half round, then the plain splay that lets the light in
arch('stucco', rnd([(RO, -.01), (RO, .045), (2.945, .052), (2.932, .040)], .006)); band = [(2.932, .040), (2.89, .048), (2.84, .064), (2.79, .086), (2.745, .110), (2.722, .118)]; arch('stucco', band); base = np.array(band[::-1]).T; NT = 66
for i in range(NT): t = (i + .5) / NT * PI; tongue('stucco', on_arch(base), t, lambda r: PI / NT / 2 * .90, 2.926, 2.728, .058, (0, 0, ZS + .5), f0=.34, f1=.14, sa=2.8)
arch('gilt', [(2.722, .112), (2.720, .134), (2.708, .147), (2.694, .147), (2.683, .134), (2.681, .112)]); arch('stucco', rnd([(2.683, .100), (2.672, .150), (2.648, .172), (2.615, .172), (2.588, .150), (2.576, .112), (2.562, .108), (2.552, .085), (2.550, .040)], .006, 3))
SPL = lambda s, h=0.: (2.550 - .42 * s - .898 * h, .040 - .86 * s + .439 * h); arch('stucco', [SPL(s) for s in np.linspace(0, .10, 3)]); arch('gilt', [SPL(.096 + .036 * u, .017 * math.sin(PI * u) - .003) for u in np.linspace(0, 1, 6)]); arch('stucco', [SPL(s) for s in np.linspace(.128, .90, 9)]); a0 = SPL(.90); arch('stucco', rnd([a0, (a0[0] - .030, a0[1] - .004), (a0[0] - .040, a0[1] - .030), (2.120, WALL + .04)], .008))
# second band against the lunette: white ribs over gold
arch('gilt', [(2.128, WALL + .040), (2.118, WALL + .062), (2.104, WALL + .068), (2.090, WALL + .060), (2.084, WALL + .036), (1.910, WALL + .036), (1.904, WALL + .060), (1.890, WALL + .068), (1.876, WALL + .062), (1.868, WALL + .036)]); NT = 54
for i in range(NT): tongue('stucco', lambda t, r, p: ubend(r * np.cos(t), ZS + r * np.sin(t), -(WALL + .034 + p)), (i + .5) / NT * PI, PI / NT / 2 * .80, 2.078, 1.916, .034, (0, 0, ZS + .5), f0=.2, f1=.2, sa=2.)
arch('stucco', rnd([(1.874, WALL + .030), (1.866, WALL + .040), (1.850, WALL + .040), (1.842, WALL + .012), (1.842, WALL - .01)], .006))
# lunette wall and its window
LR = RD - WALL; kl = LR / RD; hw, s0, s1, rl = .47, 9.84, 10.42, 1.85; HL = archpts(0, hw, s0, s1, 24); V, F = holed([(-rl * kl, ZS), (rl * kl, ZS), *[(rl * kl * math.cos(t), ZS + rl * math.sin(t)) for t in np.linspace(0, PI, 48)][1:-1]], [HL], .13); add('stucco', bend(V[:, 0], V[:, 1], 0, LR), F, V[:, :2], 'in', (0, 0, 10))
P = sub([(hw, s0), (hw, s1)], .15)[:-1] + [(hw * math.cos(t), s1 + hw * math.sin(t)) for t in np.linspace(0, PI, 28)] + sub([(-hw, s1), (-hw, s0)], .15)[1:]
moulding('stucco', P, rnd([(0, -.03), (0, .030), (.030, .045), (.055, .045), (.060, .030), (.105, .030)], .006), LR); moulding('gilt', P, [(.105, .028), (.108, .040), (.117, .047), (.127, .044), (.131, .032)], LR); moulding('stucco', P, rnd([(.131, .030), (.140, .062), (.170, .070), (.196, .050), (.200, 0)], .008, 4), LR)
box('stucco', (LR - .075, 0, s0 - .045), (.19, 2 * hw + .56, .075), 0, (1, 8, 0), .012); box('stucco', (LR - .045, 0, s0 - .105), (.11, 2 * hw + .46, .045), 0, (0, 8, 0), .010)
for s in (-1, 1): box('stucco', (LR - .05, s * (hw + .10), s0 - .20), (.10, .11, .15), 0, (0, 0, 1), .014)
L = np.array(sub(HL + [HL[0]], .15))[:-1]; n = len(L); V = np.vstack([bend(*L.T, d, LR) for d in (0, .12, .26, .42)]); add('stucco', V, np.array([(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)]), np.c_[np.tile(np.arange(n) * .15, 4), np.repeat([0, .12, .26, .42], n)], 'in', bend([0], 10.2, .2, LR)[0])
tube2('bronze', sub(HL, .3), .026, .032, LR, .32); [tube2('bronze', sub([(x, s0), (x, s1 + math.sqrt(hw * hw - x * x))], .4), .010, .018, LR, .32) for x in (-.157, .157)]; [tube2('bronze', sub([(-hw, z), (hw, z)], .3), .010, .018, LR, .32) for z in (s0 + .29, s1)]; tube2('bronze', [(hw * .52 * math.cos(t), s1 + hw * .52 * math.sin(t)) for t in np.linspace(0, PI, 18)], .010, .018, LR, .32)
X, Rr = np.meshgrid(np.linspace(-RA - .05, RA + .05, 40), np.linspace(RD - .05, LR + .02, 8), indexing='ij'); add('stucco', np.c_[(Rr * np.cos(X / RD)).ravel(), (Rr * np.sin(X / RD)).ravel(), np.full(X.size, ZS)], gridf(40, 8), np.c_[X.ravel(), Rr.ravel()], 'out', (RD, 0, 8))
# ring cornice: broad quiet mouldings and one bold row of eggs. Seen from the floor, anything smaller than a hand turns into noise
up_ = lambda P: [(p, ZR + z) for p, z in P]; GILD = lambda p, z: [(p, z), (p + .014, z + .003), (p + .018, z + .010), (p + .014, z + .017), (p - .008, z + .020)]
run('gilt', up_([(0, 0), (.026, .006), (.036, .022), (.026, .038), (.008, .044)])); run('stucco', up_(rnd([(.008, .044), (.008, .058), (.022, .064), (.022, .100), (.030, .104)], .004))); run('stucco', up_(ovo(.030, .104, .120, .228, 9))); run('gilt', up_(GILD(.120, .228))); run('stucco', up_([(.112, .248), (.112, .262)] + cov(.112, .262, .228, .366, 9)[1:]))
run('stucco', up_(rnd([(.228, .366), (.242, .367), (.242, .386), (.445, .393), (.445, .381), (.456, .381), (.456, .462), (.467, .468)], .004))); run('stucco', up_(cyma(.467, .468, .580, .598, 11))); run('gilt', up_(GILD(.580, .598))); run('stucco', up_(rnd([(.572, .618), (.45, .668), (.400, ZD - ZR + .01)], .01)))
TR, WR = .048, .0255; KE = HB - TR - WR * 1.08                                                      # ribs of the dome: axis from the pier, half width; the row runs free up to their consoles
def spread(step): n = int(round(2 * KE / step)); g = 2 * (TR - WR * 1.08); k = max(1, int(g / step)); return [((i + .5) / n * 2 - 1) * KE for i in range(n)] + [HB + ((i + .5) / k - .5) * g for i in range(k)]
for a in spread(.0186):
    n, m = 13, 9; A, B = np.meshgrid(np.linspace(0, PI, n), np.linspace(-PI / 2, PI / 2, m), indexing='ij'); d, w, t = np.sin(A) * np.cos(B), np.cos(A) * np.cos(B) * (1 + .20 * np.sin(B)), np.sin(B); p = .095 + .048 * .891 * d + .066 * .453 * t; z = .161 - .048 * .453 * d + .066 * .891 * t; add('stucco', rotz(np.c_[(RD - p).ravel(), (.064 * w).ravel(), (ZR + z).ravel()], a), gridf(n, m), np.c_[(.064 * w).ravel(), z.ravel()], 'in', (0, 0, ZR - 2))
# the masonry behind the plaster: whatever hairline is left between two mouldings must not show the sky
V, F = holed([(-XU, ZS - .3), (-2.74, ZS - .3), *[(-2.74 * math.cos(t), ZS + 2.74 * math.sin(t)) for t in np.linspace(0, PI, 24)], (2.74, ZS - .3), (XU, ZS - .3), (XU, ZD + .2), (-XU, ZD + .2)], [], .6); add('stucco', ubend(V[:, 0], V[:, 1], .22), F, V[:, :2], 'in', (0, 0, ZS)); arch('stucco', [(2.76, -.16), (2.42, -.99), (1.58, -.99)], 24)
# =============================================================================================================== dome: a band of flutes, five rows of coffers between paired ribs, a wreath of tongues round the oculus
OBJ = 'dome'; RO_, HD = RD - .40, 5.3; ER = 1.62 / RO_; e1 = math.acos(ER); ref = (0, 0, ZD)
def dm(t, e, d=0): c, s = np.cos(e), np.sin(e); n = np.stack([c / RO_, s / HD]); n = n / np.linalg.norm(n, axis=0); r, z = RO_ * c + n[0] * d, HD * s + n[1] * d; return np.stack([r * np.cos(t), r * np.sin(t), ZD + z], -1)
def ds(e): return math.hypot(RO_ * math.sin(e), HD * math.cos(e))                                  # metres per radian along a meridian
def on_dome(t, e, p): return dm(t, e, -np.asarray(p, float))
def ring(mat, pr, t0=-HB, t1=HB, n=56):
    """horizontal moulding of the dome, pr = (e, p)"""
    P = np.array(pr); T = np.linspace(t0, t1, n); add(mat, np.vstack([on_dome(T, np.full(n, e), p) for e, p in P]), gridf(len(P), n), np.c_[np.tile(T * RO_ * math.cos(P[:, 0].mean()), len(P)), np.repeat(leng(P * [7, 1]), n)] + uvr(), 'in', ref)
def field(mat, t0, t1, a, b, nt, ne): T, E = np.meshgrid(np.linspace(t0, t1, nt + 1), np.linspace(a, b, ne + 1), indexing='ij'); add(mat, on_dome(T.ravel(), E.ravel(), 0), gridf(nt + 1, ne + 1), np.c_[(T * RO_ * math.cos((a + b) / 2)).ravel(), (E * 7).ravel()], 'in', ref)
def rings(mat, L):
    """closed loops of equal length, one inside the other"""
    n = len(L[0]); m = len(L); F = np.array([(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]); Q = np.vstack(L); add(mat, on_dome(Q[:, 0], Q[:, 1], Q[:, 2]), F, np.c_[Q[:, 0] * 7, Q[:, 1] * 7], 'in', ref)
def flute(tc, ht, a, b, k=.80, dep=.092):
    """one cell of the fluted band: a channel with round heads in a flat field"""
    ph = np.r_[np.linspace(0, PI, 9), np.linspace(PI, 2 * PI, 9)]; em = (a + b) / 2; R = k * ht * RO_ * math.cos(em); re_ = R / ds(em); lo, hi = a + re_ * 1.28, b - re_ * 1.28; side = np.linspace(0, 1, 6)[1:-1]; pts = [(math.cos(p), math.sin(p), hi, 1) for p in ph[:9]] + [(-1., 0., hi + (lo - hi) * s, 0) for s in side] + [(math.cos(p), math.sin(p), lo, -1) for p in ph[9:]] + [(1., 0., lo + (hi - lo) * s, 0) for s in side]
    def loop(s, d): return np.array([(tc + s * k * ht * x, m + s * re_ * y, d) for x, y, m, _ in pts])
    out = np.array([(tc + ht * x / max(abs(x), abs(y)), {1: hi + (b - hi) * y / max(abs(x), abs(y)), -1: lo + (lo - a) * y / max(abs(x), abs(y)), 0: m}[c], 0.) for x, y, m, c in pts]); rings('stucco', [out, loop(1.03, 0), loop(1, -.004)] + [loop(s, -.004 - dep * math.sqrt(1 - s * s)) for s in (.965, .87, .70, .48, .24, 0)])
def coffer(tc, ht, ec, he, boss):
    """three steps and a rosette"""
    q = np.linspace(-1, 1, 6)[:-1]; sq = np.array([(-x, 1) for x in -q[::-1][::-1]][:0] + [(x, 1) for x in q] + [(1, -x) for x in q] + [(-x, -1) for x in q] + [(-1, x) for x in q]); rt, r_e = RO_ * math.cos(ec) * ht, ds(ec) * he; hm = min(rt, r_e)
    pr = rnd([(1.0, 0), (.80, 0), (.785, -.085), (.670, -.090), (.655, -.175), (.545, -.181), (.530, -.285), (.34, -.290)], .011 / hm, 4); loops = [np.array([(tc + (1 - (1 - k) * hm / rt) * ht * x, ec + (1 - (1 - k) * hm / r_e) * he * y, d) for x, y in sq]) for k, d in pr]; mid = [np.array([(tc + s * ht * x, ec + s * he * y, -.290) for x, y in sq]) for s in (.17, 0)]; rings('stucco', loops + mid)
    R = .335 * hm; n = 32; th = np.linspace(0, 2 * PI, n + 1); rr = np.array([.0, .30, .55, .80, .95, 1.0]); T, K = np.meshgrid(th, np.arange(6), indexing='ij'); lob = 1 - .20 * np.abs(np.sin(T * 4)) ** 3 * (rr[K] > .4); hgt = np.array([.052, .046, .058, .050, .030, .0])[K] + .012 * np.cos(T * 8) * np.array([0, .2, 1, 1, .5, 0])[K]; add('stucco', on_dome((tc + R * rr[K] * lob * np.cos(T) / rt * ht).ravel(), (ec + R * rr[K] * lob * np.sin(T) / r_e * he).ravel(), (-.290 + hgt).ravel()), gridf(n + 1, 6), np.c_[(R * rr[K] * np.cos(T)).ravel(), (R * rr[K] * np.sin(T)).ravel()], 'in', ref)
    n = 14; T, K = np.meshgrid(np.linspace(0, 2 * PI, n + 1), np.linspace(0, PI / 2, 5), indexing='ij'); q = R * .24; add('gilt', on_dome((tc + q * np.cos(K) * np.cos(T) / rt * ht).ravel(), (ec + q * np.cos(K) * np.sin(T) / r_e * he).ravel(), (-.248 + q * .9 * np.sin(K)).ravel()), gridf(n + 1, 5), np.c_[(q * np.cos(K) * np.cos(T)).ravel(), (q * np.cos(K) * np.sin(T)).ravel()], 'in', ref)
T0 = .0855; NF = 12; EC = [.402]                                             # rib axis and half width, start of the field, flutes per half bay, coffer rows
while len(EC) < 6: EC.append(EC[-1] + (HB - T0) / 2 * RO_ * math.cos(EC[-1] + .07) / ds(EC[-1] + .07))
ring('stucco', rnd([(-.02, 0), (-.02, .10), (.018, .105), (.026, .085), (.034, .040), (.048, .034), (.052, 0)], .004)); [field('stucco', a, b, .052, EC[-1] + .01, 3, 48) for a, b in ((-TR + WR - .003, TR - WR + .003), (TR + WR - .003, T0), (-T0, -TR - WR + .003))]
wf = (HB - T0) / NF
for s in (-1, 1):
    a, b = sorted((s * T0, s * HB)); field('stucco', a, b, .052, .072, 24, 1); a, b = sorted((s * (TR + WR - .004), s * HB))                       # mouldings die into the ribs
    for i in range(NF): flute(s * (T0 + (i + .5) * wf), wf / 2, .072, .335)
    ring('stucco', rnd([(.335, 0), (.341, 0), (.343, .030), (.349, .036), (.351, .020), (.3545, .020)], .003), a, b, 26); ring('gilt', [(.3545, .018), (.3552, .034), (.3572, .041), (.3592, .034), (.360, .018)], a, b, 26); ring('stucco', [(.3596, .008), (.3615, .045), (.3655, .062), (.371, .066), (.3765, .058), (.380, .038), (.381, .016), (.386, .012), (.388, 0), (EC[0], 0)], a, b, 26)
    for j in range(5):
        for i in range(2): coffer(s * (T0 + (i + .5) * (HB - T0) / 2), (HB - T0) / 4, (EC[j] + EC[j + 1]) / 2, (EC[j + 1] - EC[j]) / 2, j)
    # ribs: a flat with three reeds between fillets
    E = np.linspace(.0, EC[-1] + .012, 48); sec = rnd([(-1.0, 0), (-1.0, .075), (-.90, .088), (-.80, .075), (-.74, .055), (-.68, .055), (-.66, .088)], .004, 3) + [(-.44 + .22 * math.sin(u) * 1.0, .075 + .035 * math.cos(u)) for u in np.linspace(-PI / 2, PI / 2, 7)] + [(.22 * math.sin(u), .075 + .035 * math.cos(u)) for u in np.linspace(-PI / 2, PI / 2, 7)] + [(.44 + .22 * math.sin(u), .075 + .035 * math.cos(u)) for u in np.linspace(-PI / 2, PI / 2, 7)] + rnd([(.66, .088), (.68, .055), (.74, .055), (.80, .075), (.90, .088), (1.0, .075), (1.0, 0)], .004, 3)
    sec = np.array(sec); K, Q = np.meshgrid(np.arange(len(sec)), E, indexing='ij'); add('stucco', on_dome((s * TR + sec[K, 0] * WR).ravel(), Q.ravel(), sec[K, 1].ravel()), gridf(len(sec), len(E)), np.c_[(sec[K, 0] * WR * RO_).ravel(), (Q * 7).ravel()], 'in', ref)
    # the ribs stand on consoles that break through the ring cornice
    for t_, sg in ((s * TR, 1),):
        prf = np.array(up_(rnd([(.05, .045), (.125, .050), (.150, .110), (.175, .19), (.225, .28), (.315, .372), (.522, .385), (.522, .375), (.535, .375), (.535, .466), (.547, .472)], .012, 4) + cyma(.547, .472, .660, .602, 9) + [(.676, .607), (.676, .628), (.50, .672), (.40, ZD - ZR + .02)])); q = np.linspace(-WR * 1.08, WR * 1.08, 9); V = np.vstack([np.c_[(RD - p) * np.cos(t_ + q), (RD - p) * np.sin(t_ + q), np.full(9, z)] for p, z in prf]); add('stucco', V, gridf(len(prf), 9), np.c_[np.tile(q * RD, len(prf)), np.repeat(leng(prf), 9)], 'in', (0, 0, ZR + .3))
        for e in (-1, 1): a_ = t_ + e * WR * 1.08; W_ = np.vstack([np.c_[(RD - p) * math.cos(a_), (RD - p) * math.sin(a_), z] for p, z in prf] + [np.c_[(RD + .02) * math.cos(a_), (RD + .02) * math.sin(a_), z] for p, z in prf]); m = len(prf); add('stucco', W_, gridf(2, m), np.c_[np.tile(leng(prf), 2), np.repeat([0, .5], m)], 'out', rotz([[RD - .3, 0, ZR + .3]], t_)[0])
        hw_ = WR * RD * 1.02; q = np.linspace(0, 2 * PI, 21); Y_ = np.linspace(-hw_, hw_, 7); A, B = np.meshgrid(q, Y_, indexing='ij'); rr = .064 - .010 * np.cos(B / hw_ * PI * 2) * .5; add('stucco', rotz(np.c_[(RD - .112 + rr * np.cos(A)).ravel(), B.ravel(), (ZR + .058 + rr * np.sin(A)).ravel()], t_), gridf(21, 7), np.c_[(A * .064).ravel(), B.ravel()], 'out', rotz([[RD - .112, 0, ZR + .058]], t_)[0])      # the scroll it ends in
        for e in (-1, 1): rr = np.array([.064, .056, .050, .036, .030, .012, 0]); hh = np.array([0, .012, .004, .004, .016, .020, .020]); A, K = np.meshgrid(q, np.arange(7), indexing='ij'); add('stucco', rotz(np.c_[(RD - .112 + rr[K] * np.cos(A)).ravel(), (e * (hw_ + hh[K])).ravel(), (ZR + .058 + rr[K] * np.sin(A)).ravel()], t_), gridf(21, 7), np.c_[(rr[K] * np.cos(A)).ravel(), (rr[K] * np.sin(A)).ravel()], 'out', rotz([[RD - .112, e * (hw_ - .05), ZR + .058]], t_)[0])
        LV, LF, LU = leaf(0, .30, .150, 0, .045, lambda z: np.full_like(np.asarray(z, float), 1.), k=1.5, nu=21, nv=15); q = LV[:, 2]; low = prf[prf[:, 1] < ZR + .374]; x = np.interp(ZR + .366 - q, low[:, 1], low[:, 0]) + LV[:, 0] - .988; add('stucco', rotz(np.c_[RD - x, LV[:, 1], ZR + .366 - q], t_), LF, LU, 'in', (0, 0, ZR - 3))
# wreath of tongues and the frame of the oculus
E5 = EC[-1]; ring('stucco', rnd([(E5, 0), (E5, .100), (E5 + .010, .118), (E5 + .018, .118), (E5 + .020, .090)], .004)); ring('gilt', [(E5 + .020, .088), (E5 + .0208, .104), (E5 + .0232, .111), (E5 + .0256, .104), (E5 + .0264, .088)]); ring('stucco', [(E5 + .0260, .076), (E5 + .030, .108), (E5 + .037, .114), (E5 + .044, .100), (E5 + .049, .066), (E5 + .052, .030), (E5 + .058, .026), (E5 + .060, .0)]); W0, W1 = E5 + .060, 1.338
NW = 9; gw = HB / NW; T_ = np.sort(np.r_[[-HB + 2 * gw * k + d * gw for k in range(NW + 1) for d in (-.45, -.125, 0, .125, .45) if -1e-9 <= 2 * gw * k + d * gw <= 2 * HB + 1e-9]]); E_ = np.linspace(W0, W1, 13); B_, A_ = np.meshgrid(E_, T_, indexing='ij'); add('stucco', on_dome(A_.ravel(), B_.ravel(), 0), gridf(13, len(T_)), np.c_[(A_ * RO_ * math.cos((W0 + W1) / 2)).ravel(), (B_ * 7).ravel()] + uvr(), 'in', ref)      # every gap between two tongues has vertices of its own to hold its light
for i in range(NW): tongue('stucco', on_dome, ((i + .5) / NW * 2 - 1) * HB, HB / NW * .86, W0 + .012, W1 - .008, .060, ref, 11, 4, .16, .12, 3, 7)
ring('stucco', rnd([(W1, 0), (W1 + .004, .045), (W1 + .012, .060), (W1 + .022, .045), (W1 + .024, .020), (e1 - .018, .020)], .003)); ring('gilt', [(e1 - .018, .018), (e1 - .016, .042), (e1 - .010, .055), (e1 - .004, .042), (e1 - .002, .010)])
ring('stucco', [(e, -.36) for e in np.linspace(-.05, e1, 10)] + [(e1, .0)], n=12); zo = ZD + HD * math.sin(e1); rev('stucco', rnd([(1.63, zo), (1.58, zo - .015), (1.52, zo + .01), (1.50, zo + .06), (1.46, zo + .08), (1.46, zo + .30), (1.44, zo + .32), (1.44, zo + .37), (1.46, zo + .39), (1.46, zo + 1.02), (1.43, zo + 1.04), (1.40, zo + 1.10), (1.40, zo + 1.46)], .008), 24, (0, 0, 0), -HB, HB, 'in', (0, 0, zo + .3), ru=1.45)
zl = zo + 1.16; [box('bronze', (r, 0, zl), (.33, .030, .055), 0, (2, 0, 0), .006) for r in (.27, .59, .91, 1.23)]                                    # the light over the oculus: eight bars and two hoops carry the chandelier
for r in (.74, 1.36): rev('bronze', [(r - .018, zl - .03), (r + .018, zl - .03), (r + .018, zl + .03), (r - .018, zl + .03), (r - .018, zl - .03)], 14, (0, 0, 0), -HB, HB, 'out', (r * .98, 0, zl), ru=r)
OBJ = 'ring'; rev('bronze', [(0, zl - .16), (.03, zl - .155), (.05, zl - .13), (.035, zl - .10), (.06, zl - .08), (.12, zl - .05), (.13, zl), (.12, zl + .05), (0, zl + .06)], 24, orient='out', ref=(0, 0, zl))
zc, lk, wl_, wr_ = 10.03, .200, .100, .0135; nl = int((zl - .17 - zc) / (lk - 3.2 * wr_)); pit = (zl - .17 - zc) / nl
for i in range(nl):                                                                                # and the chain it hangs on
    q = np.linspace(0, 2 * PI, 16, endpoint=False); st = (lk - wl_) / 2; C = np.c_[(wl_ / 2 - wr_) * np.cos(q), np.zeros(16), (wl_ / 2 - wr_) * np.sin(q) + np.where(np.sin(q) > 1e-6, st, np.where(np.sin(q) < -1e-6, -st, 0))]; N_ = np.c_[np.cos(q), np.zeros(16), np.sin(q)]; w = np.linspace(0, 2 * PI, 6, endpoint=False); V = (C[:, None] + wr_ * (np.cos(w)[None, :, None] * N_[:, None] + np.sin(w)[None, :, None] * np.array([0, 1, 0]))).reshape(-1, 3)
    add('gilt', rotz(V, (i % 2) * PI / 2 + .12 * math.sin(i * 1.7)) + [0, 0, zc + (i + .5) * pit], np.array([(a * 6 + b, a * 6 + (b + 1) % 6, ((a + 1) % 16) * 6 + (b + 1) % 6, ((a + 1) % 16) * 6 + b) for a in range(16) for b in range(6)]), np.c_[np.repeat(q * .05, 6), np.tile(w * wr_, 16)], 'out')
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
def seams(me, uv, vi):
    """a moulding that closes on itself would run its whole texture backwards through the last segment: carry on past the end instead"""
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    for p in me.polygons:
        i = np.arange(p.loop_start, p.loop_start + p.loop_total); u = uv[i, 0]; q = co[vi[i]]; lo = u < (u.min() + u.max()) / 2
        if np.ptp(u) > .05 and np.ptp(u) > 6 * np.linalg.norm(np.ptp(q, axis=0)): uv[i[lo], 0] = u[~lo].mean() + np.linalg.norm(q[lo].mean(0) - q[~lo].mean(0))
    return uv
SMOOTH = 36; sc = bpy.context.scene; tot = 0; stat = {}
for (ob, mat), (Vs, Us, Fs, _) in acc.items():
    V, U, F = np.vstack(Vs), np.vstack(Us), np.vstack(Fs); tri = F[:, 2] == F[:, 3]; me = bpy.data.meshes.new(f'{ob}.{mat}'); me.from_pydata(V.tolist(), [], [tuple(f[:3]) if t else tuple(f) for f, t in zip(F.tolist(), tri)]); l = me.uv_layers.new(name='UVMap'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', seams(me, U[vi], vi).ravel().astype(np.float32))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(f'{ob}.{mat}', me); sc.collection.objects.link(o); me.shade_smooth()
    m = o.modifiers.new('es', 'EDGE_SPLIT'); m.use_edge_angle = True; m.split_angle = math.radians(SMOOTH); w = o.modifiers.new('wn', 'WEIGHTED_NORMAL') if mat == 'stucco' else None; dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me2; me2.name = f'{ob}.{mat}'; n = len(me2.vertices); t = sum(len(p.vertices) - 2 for p in me2.polygons); s = stat.setdefault(ob, [0, 0]); s[0] += n; s[1] += t
for k, (n, t) in stat.items(): c = 1 if k == 'ring' else NB; tot += t * c; print(f'HALL {k:8} {n:7} verts {t:7} tris  x{c}')
print('HALL total tris', tot); bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/.cache/geo/hall.blend', compress=False)
