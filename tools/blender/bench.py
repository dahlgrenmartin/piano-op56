"""The concert bench: deep-buttoned leather on a lacquered frame, fluted legs in brass shoes, raised by arms on a threaded spindle.
Called by piano.py, same units and axes (mm, x along the keyboard, y towards the tail, z up). It stands where a pianist would have left it."""
from lib import *
CX, CY = 0.0, -450.0; AT = Vector((CX, CY, 0)); LX, LY = 250.0, 137.0             # centre of the bench, centres of its legs
RING, BOARD, TOP = 412.5, 418.0, 483.0                                            # top of the frame, underside of the seat board, top of the padding before it is buttoned
rng = np.random.default_rng(56); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

# ---------------------------------------------------------------------------------------------------- leather
# The hide is laid out flat (u, v): the top, and beyond it the shoulder and the side, unrolled. Pleats are the lines of a graph between the buttons, and each field
# between them is meshed on its own, so that every crease runs along edges of the mesh.
A0, B0, RS, DROP = 254.0, 140.0, 24.0, 24.0; SMAX = RS * math.pi / 2 + DROP       # flat of the top (half), radius of the shoulder, straight side below it
PU, PV = 108.0, 50.0; BTN = [(PU * (i - (n - 1) / 2), PV * j) for j, n in ((-2, 5), (-1, 4), (0, 5), (1, 4), (2, 5)) for i in range(n)]; DEEP, MID = 23.0, 13.0
def crown(u, v): return 5.5 * np.clip(1 - (u / (A0 + RS)) ** 2, 0, 1) * np.clip(1 - (v / (B0 + RS)) ** 2, 0, 1)
def body(u, v):
    """the padding: a rounded block. Position and normal of every point of the hide"""
    cu, cv = np.clip(u, -A0, A0), np.clip(v, -B0, B0); du, dv = u - cu, v - cv; s = np.hypot(du, dv); k = np.maximum(s, 1e-9); du, dv = du / k, dv / k; a = np.minimum(s / RS, math.pi / 2); below = np.maximum(s - RS * math.pi / 2, 0)
    return np.stack([cu + du * RS * np.sin(a), cv + dv * RS * np.sin(a), TOP - RS * (1 - np.cos(a)) - below + crown(u, v)], -1), np.stack([du * np.sin(a), dv * np.sin(a), np.cos(a)], -1)
class Pleat:
    def __init__(s, p, q, edge=False): s.p, s.q, s.edge = np.array(p, float), np.array(q, float), edge; d = s.q - s.p; s.L = np.hypot(*d); s.d = d / s.L; n = np.array([-s.d[1], s.d[0]]); s.n = n if (n[0] * -np.sign(s.p[0] + s.q[0] + .1) if edge and abs(n[0]) > .5 else -n[1] * (np.sign(s.p[1] + s.q[1] + .1) if edge else 1)) > 0 else -n      # n points into the side that lies on top
    def local(s, P): w = P - s.p; t = np.clip(w @ s.d, 0, s.L); r = w - t[..., None] * s.d; return t, np.hypot(r[..., 0], r[..., 1]), r @ s.n
    def depth(s, t):
        if s.edge: return MID * .80 * (1 - sm(0, 86, t)) + 1.3 + (DEEP - MID * .80 - 1.3) * np.exp(-(t / 17) ** 1.4)
        x = np.abs(2 * t / s.L - 1); return MID + (DEEP - MID) * x ** 2.6
PL = []; key = lambda p, q: tuple(sorted((tuple(np.round(p, 3)), tuple(np.round(q, 3)))))
def pleat(p, q, edge=False):
    k = key(p, q); f = next((x for x in PL if key(x.p, x.q) == k), None)
    if f is None: PL.append(Pleat(p, q, edge))
def grade(n, w=.5): i = np.arange(n + 1) / n; return (1 - w) * i + w * .5 * (1 - np.cos(math.pi * i))
N1, N2, N3 = 40, 54, 36; gA, gF = grade(N1), grade(N3); gR = (lambda x: .72 * x ** 1.45 + .28 * (1 - (1 - x) ** 1.8))(np.arange(N2 + 1) / N2)
def patches():
    out = []; B = set(BTN); eu, ev = A0 + SMAX, B0 + SMAX
    for cx, cy in [(PU * (i - (n - 1) / 2), PV * j) for j, n in ((-1, 3), (0, 4), (1, 3)) for i in range(n)]:                                        # diamonds
        l, b, r, t = (np.array(p) for p in ((cx - PU / 2, cy), (cx, cy - PV), (cx + PU / 2, cy), (cx, cy + PV))); [pleat(*e) for e in ((l, b), (b, r), (r, t), (t, l))]
        S, T = np.meshgrid(gA, gA, indexing='ij'); out.append((l + S[..., None] * (b - l) + T[..., None] * (t - l), np.pad(np.zeros((N1 - 1, N1 - 1), bool), 1, constant_values=True)))
    def house(b1, m, b2, e1, e2):
        b1, m, b2, e1, e2 = map(np.array, (b1, m, b2, e1, e2)); pleat(b1, e1, True); pleat(b2, e2, True); pleat(b1, m); pleat(m, b2); top = np.vstack([b1 + gA[:, None] * (m - b1), (m + gA[:, None] * (b2 - m))[1:]]); bot = np.vstack([e1 + gA[:, None] * (e2 - e1) / 2, (e1 + (.5 + gA[:, None] / 2) * (e2 - e1))[1:]])
        out.append((top[:, None] + gR[None, :, None] * (bot - top)[:, None], np.pad(np.zeros((2 * N1 - 1, N2 - 1), bool), 1, constant_values=True)))
    for sg in (-1, 1):
        for i in range(4): x = PU * (i - 2); house((x, sg * 2 * PV), (x + PU / 2, sg * PV), (x + PU, sg * 2 * PV), (x, sg * ev), (x + PU, sg * ev))
        for j in (-2, 0): house((sg * 2 * PU, j * PV), (sg * 1.5 * PU, (j + 1) * PV), (sg * 2 * PU, (j + 2) * PV), (sg * eu, j * PV), (sg * eu, (j + 2) * PV))
        for sv in (-1, 1):                                                                         # corners: one full field that wraps round
            c = np.array([sg * 2 * PU, sv * 2 * PV]); h, w = B0 - 2 * PV, A0 - 2 * PU; q = SMAX * math.pi / 2; x = np.r_[gF * (h + q / 2), (h + q / 2) + (1 - gF[::-1][1:]) * (w + q / 2)]; a = np.clip((x - h) / SMAX, 0, math.pi / 2)
            R = np.c_[np.where(x > h + q, eu - SMAX - (x - h - q), A0 + SMAX * np.cos(a)), np.where(x < h, 2 * PV + x, B0 + SMAX * np.sin(a))] * [sg, sv]; pleat(c, (sg * eu, sv * 2 * PV), True); pleat(c, (sg * 2 * PU, sv * ev), True)
            out.append((c + gR[None, :, None] * (R - c)[:, None], np.pad(np.zeros((2 * N3 - 1, N2 - 1), bool), 1, constant_values=True)))
    return out
def split(X, q):
    """quads to triangles, across the diagonal that leaves the better shaped pair"""
    an = lambda a, b, c: (lambda u, v: np.arctan2(np.linalg.norm(np.cross(u, v), axis=1) if X.shape[1] == 3 else np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]), (u * v).sum(1)))(X[a] - X[b], X[c] - X[b]); a, b, c, d = q.T; m = an(a, b, c) + an(c, d, a) <= math.pi + 1e-6
    return np.vstack([q[m][:, [0, 1, 2]], q[m][:, [0, 2, 3]], q[~m][:, [0, 1, 3]], q[~m][:, [1, 2, 3]]])
def away(P, fix):
    """smooth distance to the border of a field: Poisson's equation on its mesh, turned back into a length"""
    a, b, _ = P.shape; X = P.reshape(-1, 2); I_ = np.arange(a * b).reshape(a, b); q = np.stack([I_[:-1, :-1], I_[1:, :-1], I_[1:, 1:], I_[:-1, 1:]], -1).reshape(-1, 4); T = split(X, q); e = [X[T[:, (k + 2) % 3]] - X[T[:, (k + 1) % 3]] for k in range(3)]; ar = (e[2][:, 0] * -e[1][:, 1] + e[2][:, 1] * e[1][:, 0]) / 2; ok = np.abs(ar) > 1e-7; T, ar, e = T[ok], ar[ok], [x[ok] for x in e]; n = a * b; K = np.zeros((n, n)); F = np.zeros(n)
    for i in range(3):
        np.add.at(F, T[:, i], np.abs(ar) / 3)
        for j in range(3): np.add.at(K, (T[:, i], T[:, j]), (e[i] * e[j]).sum(1) / (4 * np.abs(ar)))
    fr = np.flatnonzero(~fix.ravel()); phi = np.zeros(n); phi[fr] = np.linalg.solve(K[np.ix_(fr, fr)], F[fr]); G = np.zeros((n, 2)); W = np.zeros(n)
    g = sum(phi[T[:, i]][:, None] * np.c_[-e[i][:, 1], e[i][:, 0]] for i in range(3)) / (2 * ar[:, None])
    for i in range(3): np.add.at(G, T[:, i], g * np.abs(ar)[:, None]); np.add.at(W, T[:, i], np.abs(ar))
    g = np.hypot(*(G / np.maximum(W, 1e-9)[:, None]).T); return (np.sqrt(g * g + 2 * phi) - g).reshape(a, b), (K, fr)
def strokes():
    """short creases: puckers round every button, tucks along every pleat. Start, direction, length, half width, depth, bend"""
    S = []; ang = lambda v: math.atan2(v[1], v[0])
    for b in BTN:
        out = [ang((x.d if np.allclose(x.p, b) else -x.d)) for x in PL if np.allclose(x.p, b) or np.allclose(x.q, b)]
        for a in np.arange(0, 2 * math.pi, 2 * math.pi / 13) + rng.uniform(0, .5):
            a += rng.normal(0, .07)
            if min(abs(math.remainder(a - o, 2 * math.pi)) for o in out) > .20: S.append((b[0] + 6.0 * math.cos(a), b[1] + 6.0 * math.sin(a), math.cos(a), math.sin(a), rng.uniform(16, 38), rng.uniform(1.9, 2.8), rng.uniform(.9, 2.1), rng.normal(0, 2.6)))
    for x in PL:
        for sd in (-1, 1):
            for t in np.arange(12, x.L - (6 if x.edge else 12), 9.5):
                if rng.random() < .30: continue
                t += rng.normal(0, 2.4); a = ang(x.n * sd) + rng.normal(0, .30); p = x.p + x.d * t; S.append((*p, math.cos(a), math.sin(a), rng.uniform(10, 26), rng.uniform(2.0, 3.2), rng.uniform(.3, 1.0) * (.6 if x.edge else 1), rng.normal(0, 1.8)))
    for _ in range(170):
        u, v = rng.uniform(-1, 1) * (A0 + 34), rng.uniform(-1, 1) * (B0 + 34); b = min(BTN, key=lambda q: math.hypot(q[0] - u, q[1] - v)); a = math.atan2(v - b[1], u - b[0]) + rng.normal(0, .35); S.append((u, v, math.cos(a), math.sin(a), rng.uniform(22, 60), rng.uniform(3.2, 6.0), rng.uniform(.18, .55), rng.normal(0, 5)))
    return np.array(S)
WAVE = [(rng.uniform(0, 6.28), 2 * math.pi / rng.uniform(38, 95), rng.uniform(0, 6.28)) for _ in range(9)]
def relief(P, fix, ST):
    """height of the hide over the padding, and how far its folds push it sideways"""
    d, (K, fr) = away(P, fix); X = P.reshape(-1, 2); near = [x.local(X) for x in PL]; dist = np.stack([q[1] for q in near]); D = np.zeros(len(X)); bd = np.flatnonzero(fix.ravel()); j = dist[:, bd].argmin(0); D[bd] = [PL[m].depth(near[m][0][i]) * math.exp(-(near[m][1][i] / 6) ** 2) for m, i in zip(j, bd)]
    D[fr] = np.linalg.solve(K[np.ix_(fr, fr)], -K[np.ix_(fr, bd)] @ D[bd]); x = np.clip(d.ravel() / 31, 0, 1); r = np.min([np.hypot(X[:, 0] - u, X[:, 1] - v) for u, v in BTN], 0); q = (1 - (1 - x) ** 2.1) ** .60 * (1 - (1 - np.clip((r - 7.4) / 23, 0, 1)) ** 2.3)
    h = -D + (3.2 + rng.normal(0, .7) + sum(np.sin(X @ [math.cos(t) * f, math.sin(t) * f] + p) for t, f, p in WAVE) * .20 + D) * q
    for px, py, dx, dy, L, w, dp, bend in ST:
        t = ((X[:, 0] - px) * dx + (X[:, 1] - py) * dy) / L; m = np.flatnonzero((t > 0) & (t < 1)); tt = t[m]; e = ((X[m, 1] - py) * dx - (X[m, 0] - px) * dy - bend * tt * tt) / w; h[m] -= dp * (np.exp(-e * e) - .42 * np.exp(-(e / 2.3) ** 2)) * sm(0, .22, tt) * (1 - tt) ** 1.3
    S = np.zeros_like(X)                                                                           # one side of every pleat rolls over the other
    for x_, (t, e, sg) in zip(PL, near):
        f = np.sin(math.pi * np.clip(t / x_.L, 0, 1)) ** .7 * (1 - sm(9, 15, e)) * (1 - .55 * x_.edge) * np.where(x_.edge, 1 - sm(.55, 1, t / x_.L), 1); S += x_.n * (f * (1.3 * (1 - q) ** 3 - np.where(sg > 1e-6, 2.1 * (4 * q * (1 - q)) ** 1.5, 0)))[:, None]
    return h, S, q
def hide():
    V, UV, F, off = [], [], [], 0; todo = patches(); ST = strokes()
    for P, fix in todo:
        a, b, _ = P.shape; X = P.reshape(-1, 2); h, S, _ = relief(P, fix, ST); Q, n = body(*(X + S).T); p = Q + n * h[:, None]; u = X / 1000; i = np.arange(a * b).reshape(a, b); f = [np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)]
        if b == N2 + 1:                                                                            # below the welt the hide turns in under the seat
            e = i[:, -1]; o = p[e, :2] / np.maximum(np.abs(p[e, :1]) / 278, np.abs(p[e, 1:2]) / 164); g = np.arange(a) + a * b; p = np.vstack([p, np.c_[p[e, :2] - 12 * o / np.hypot(*o.T)[:, None], p[e, 2] - .6]]); u = np.vstack([u, u[e] * 1.02]); f.append(np.stack([e[:-1], e[1:], g[1:], g[:-1]], -1))
        f = split(p, np.vstack(f)); c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); f = f[np.linalg.norm(c, axis=1) > 1e-7]
        if c.sum(0) @ (p.mean(0) - [0, 0, TOP - 60]) < 0: f = f[:, ::-1]                             # a field is turned round as a whole: its flanks may well lean inwards
        V.append(p); UV.append(u); F.append(f + off); off += len(p)
    o = new_mesh('hide', np.vstack(V) + [CX, CY, 0], np.vstack(F), np.vstack(UV)); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-3); bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges); bm.to_mesh(o.data); bm.free(); return o
def cord(P, r, seg=14):
    """a welt: leather sewn round a cord, all the way round, with a texture that runs along it"""
    P = np.asarray(P, float); T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[T[:, 1], -T[:, 0], np.zeros(len(T))]; m = len(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))]; V, UV = [], []
    w = 1 + .022 * np.sin(s[:-1] * .61) * np.sin(s[:-1] * .083 + 1) + .018 * np.sin(s[:-1] * 1.13 + 2)
    for i in range(m + 1):
        for k in range(seg + 1): a = 2 * math.pi * k / seg; q = i % m; V.append(P[q] + (N[q] * math.cos(a) + np.array([0, 0, 1]) * math.sin(a)) * r * w[q]); UV.append((s[i] / 1000, a * r / 1000))
    i, k = np.meshgrid(np.arange(m), np.arange(seg), indexing='ij'); i, k = i.ravel(), k.ravel(); o = new_mesh('cord', V, np.stack([i * (seg + 1) + k, (i + 1) * (seg + 1) + k, (i + 1) * (seg + 1) + k + 1, i * (seg + 1) + k + 1], -1), UV); return weld(o, 1e-3)
def around(hx, hy, rc, z, step=4.0):
    P = np.array(rrect(-hx, -hy, hx, hy, rc, 24)); Q = np.vstack([P, P[:1]]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; t = np.linspace(0, s[-1], int(s[-1] / step), endpoint=False); return np.c_[np.interp(t, s, Q[:, 0]) + CX, np.interp(t, s, Q[:, 1]) + CY, np.full(len(t), z)]

# ---------------------------------------------------------------------------------------------------- joinery
def square(w, r, n=7): return np.array(rrect(-w, -w, w, w, min(r, w * .98), n))
def slab(name, hx, hy, rc, prof, n=8):
    """a board with a moulded edge. prof: (inset, height) from the underside to the top"""
    return loft(name, [np.c_[np.array(rrect(-hx + i, -hy + i, hx - i, hy - i, max(rc - i, .6), n)) + [CX, CY], np.full(4 * n, z)] for i, z in prof])
def fluted(w, fl, deep=.125, m=60):
    """square section, three flutes a side, soft corners"""
    q = []
    for s in range(4):
        c, sn = math.cos(s * math.pi / 2), math.sin(s * math.pi / 2)
        for i in range(m):
            t = -1 + 2 * i / m; d = max([math.sqrt(1 - e * e) for e in ((t - f) / .17 for f in (-.5, 0, .5)) if abs(e) < 1], default=0); cr = max(0, abs(t) - .9) / .1; px, py = (1 - d * fl * deep - (1 - math.sqrt(max(0, 1 - cr * cr))) * .1) * w, t * w; q.append((px * c - py * sn, px * sn + py * c))
    return np.array(q)
def rosette(seg=96):
    R = np.r_[np.linspace(0, 3.7, 8), np.linspace(4.0, 10.8, 13), np.linspace(11.1, 13.6, 9)]; V, F, n = [], [], len(R)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r in R:
            if r < 3.8: h = 1.0 + 2.1 * math.sqrt(max(0, 1 - (r / 3.75) ** 2))
            elif r < 11: x = (r - 3.9) / 7.0; h = .5 + 2.3 * math.sin(math.pi * min(max(x, 0), 1) ** .8) ** .7 * abs(math.cos(a * 6)) ** .55 - .25 * math.exp(-(math.sin(a * 6) / .12) ** 2) * (1 - abs(2 * x - 1))
            else: h = .2 + 1.5 * math.sqrt(max(0, 1 - ((r - 12.35) / 1.27) ** 2))
            V.append((r * math.cos(a), r * math.sin(a), h))
    for i in range(seg):
        for k in range(n - 1): j = (i + 1) % seg; F.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    o = weld(new_mesh('r', V, F), 1e-4); return join('r', [o, lathe('b', [(0, -.6), (13.6, -.6), (13.6, .25)], seg)])

def build():
    four = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]; g = 'bench'; at = lambda x, y, z=0: Vector((CX + x, CY + y, z))
    # legs, shoes
    st = [(9, 11.6, 0), (36.5, 12.2, 0), (40.5, 12.4, 0), (41.4, 13.9, 0), (43.2, 14.9, 0), (45, 14.9, 0), (46.8, 13.9, 0), (47.8, 12.9, 0), (55, 12.9, 0), (59, 13.0, 0), (62, 13.1, .55), (65, 13.2, .86), (69, 13.3, 1), (160, 15.9, 1), (262, 18.8, 1), (266, 18.9, .86), (269, 19.0, .55), (272, 19.1, 0), (280, 19.3, 0), (281, 20.4, 0), (283.4, 21.8, 0), (286, 22.3, 0), (288.6, 21.8, 0), (291, 20.4, 0), (292, 19.8, 0), (305, 20.6, 0), (306, 22.4, 0), (307.6, 23.4, 0), (309, 23.5, 0), (400.6, 23.5, 0), (402, 22.4, 0)]
    part(loft('leg', [np.c_[fluted(w, f), np.full(240, z)] for z, w, f in st]), 'benchLeg', 'lacquer', g, 'Bench leg — solid beech', grain='z', inst=[I(at(sx * LX, sy * LY)) for sx, sy in four], sharp=32)
    shoe = [(.9, 11.0), (1.0, 12.6), (1.9, 13.5), (3.6, 13.9), (17, 14.4), (30.6, 15.0), (31.4, 15.2), (32.0, 16.2), (33.2, 17.0), (35.0, 17.3), (36.8, 17.0), (38.0, 16.2), (38.6, 14.9), (38.7, 12.0)]
    part(loft('shoe', [np.c_[square(w, w * .30), np.full(28, z)] for z, w in shoe]), 'benchShoe', 'brass', g, 'Bench shoe — cast brass', grain='z', inst=[I(at(sx * LX, sy * LY)) for sx, sy in four], sharp=32)
    part(lathe('glide', rprof([(0, 0), (10.6, 0), (10.6, 1.4), (0, 1.4)], .3), 28), 'benchGlide', 'feltGreen', g, 'Glide — wool felt', inst=[I(at(sx * LX, sy * LY)) for sx, sy in four])
    # rails with a bead along the lower edge, and a brass line above it
    ins = 21.0; rail = [(-19, 337), (-4.2, 337), *[(-2.6 + 3.2 * math.cos(a), 340.2 + 3.2 * math.sin(a)) for a in np.linspace(-math.pi / 2, 1.05, 11)], (-1.5, 344.2), (0, 345.6), (0, 402.2), (-19, 402.2)]; fx, fy = LX - 23, LY - 23
    for nme, L, D in (('benchRail', fx, LY), ('benchRailSide', fy, LX)): part(extrude('a', [(-(D + ins + o), z) for o, z in rail], 2 * L + 1, .01, 1, 'yz'), nme, 'lacquer', g, 'Bench rail — solid beech', grain='x', sharp=32, inst=[I(AT, qz(a + (90 if L == fy else 0))) for a in (0, 180)])
    wire = lambda L: lathe('w', rprof([(0, -L), (1.3, -L), (1.3, L), (0, L)], .2), 14, 'x')
    part(join('line', [move(wire(fx), (CX, CY + s * (LY + ins - .35), 353)) for s in (-1, 1)] + [move(rot(wire(fy), 90, 'Z'), (CX + s * (LX + ins - .35), CY, 353)) for s in (-1, 1)]), 'benchInlay', 'brass', g, 'Stringing — drawn brass', grain='x')
    part(rosette(), 'benchRosette', 'brass', g, 'Rosette — cast brass', grain='x', inst=[I(at(sx * LX, sy * (LY + 23.5), 362), qx(90 if sy < 0 else -90)) for sx, sy in four] + [I(at(sx * (LX + 23.5), sy * LY, 362), Quaternion((0, 1, 0), math.radians(90 * sx))) for sx, sy in four], sharp=40)
    hole = [(CX + x, CY + y) for x, y in rrect(-222, -109, 222, 109, 5)][::-1]; ringed = lambda e, z0, z1, bv: extrude('r', [[(CX + x, CY + y) for x, y in rrect(-LX - 23.5 - e, -LY - 23.5 - e, LX + 23.5 + e, LY + 23.5 + e, 3 + e, 7)], hole], z1 - z0, bv, 5, 'xy', (z0 + z1) / 2)
    part(join('ring', [ringed(1.6, 401.8, 405.6, .8), ringed(5.4, 405.4, RING, 3.4)]), 'benchRing', 'lacquer', g, 'Frame moulding', grain='x', sharp=32)
    tri = [(0, 0), (-46, 0), (0, -46)]; part(extrude('blk', [(x, y) for x, y in tri], 56, 1.2, 2, 'xy', 0), 'benchBlock', 'maple', g, 'Corner block — beech', grain='x', inst=[I(at(sx * (LX + 1.6), sy * (LY + 1.6), 373), qz({(1, 1): 0, (-1, 1): 90, (-1, -1): 180, (1, -1): 270}[sx, sy])) for sx, sy in four])
    # the lift: knobs, spindle with a right-hand and a left-hand thread, two nuts, four arms under the seat board
    HZ_ = 372.0; ex = LX + ins; side = lambda s: qdir((s, 0, 0))
    part(lathe('pl', rprof([(7.4, 0), (22, 0), (22, 1.3), (20.4, 2.5), (11.5, 2.5), (10.4, 3.6), (7.4, 3.6)], .5), 64), 'benchPlate', 'brass', g, 'Escutcheon — spun brass', grain='x', inst=[I(at(s * (ex - .05), 0, HZ_), side(s)) for s in (-1, 1)], sharp=32)
    kp = [*rprof([(0, 0), (8.8, 0), (8.8, 4.0), (10.2, 6.0), (17.5, 7.4), (24.4, 9.6), (28.3, 14.0), (29.2, 18.6)], 2.4, 6), *rprof([(29.0, 21.0), (28.0, 21.6), (28.0, 22.6), (28.3, 23.2), (27.2, 25.0), (26.0, 25.7), (25.8, 26.7), (25.9, 27.4), (22.2, 30.0), (16.6, 31.4), (13.4, 31.4), (12.2, 30.0), (0, 30.0)], .9, 4)]
    part(lathe('knob', kp, 72), 'benchKnob', 'lacquer', g, 'Height knob — turned maple', grain='x', inst=[I(at(s * (ex + 3.9), 0, HZ_), side(s)) for s in (-1, 1)], sharp=34)
    part(lathe('cap', [*rprof([(0, 29.6), (11.7, 29.6), (12.0, 31.0), (10.8, 32.2), (9.8, 31.8)], .5), *[(9.2 * math.cos(a), 31.8 + 2.6 * math.sin(a)) for a in np.linspace(.05, math.pi / 2, 9)]], 64), 'benchKnobCap', 'brass', g, 'Knob cap — turned brass', grain='x', inst=[I(at(s * (ex + 3.9), 0, HZ_), side(s)) for s in (-1, 1)], sharp=34)
    th = thread('th', 6.0, 4.0, 30, 236, .22, 12, tip=False); sp = [th, xform(dup(th), Matrix.Scale(-1, 4, (0, 0, 1))), lathe('c', rprof([(0, -31), (7.2, -31), (7.2, 31), (0, 31)], .6), 24), *[lathe('e', [(0, s * 235), (6.9, s * 235), (6.9, s * (ex + 12)), (0, s * (ex + 12))][::s], 24) for s in (-1, 1)]]
    part(move(rot(join('sp', sp), 90, 'Y'), (CX, CY, HZ_)), 'benchSpindle', 'steel', g, 'Spindle — right- and left-hand thread', grain='x', sharp=32)
    NX, SX, SZ = 92.0, 204.0, 410.0; al = math.atan2(SZ - HZ_, SX - NX); ln = math.hypot(SZ - HZ_, SX - NX)
    part(join('nut', [box('n', (22, 26, 22), (0, 0, 0), 1.6, 3), lathe('t', rprof([(0, -19), (4.4, -19), (4.4, 19), (0, 19)], .5), 20, 'y')]), 'benchNut', 'brass', g, 'Spindle nut — brass', grain='x', inst=[I(at(s * NX, 0, HZ_)) for s in (-1, 1)])
    part(extrude('arm', [arc(0, 0, 8, 90, 270, 14) + arc(ln, 0, 8, -90, 90, 14)], 4, .6, 2, 'xz', 0), 'benchArm', 'iron', g, 'Lifting arm — steel', grain='x', inst=[I(at(s * NX, e * 16, HZ_), (Quaternion((0, 0, 1), 0 if s > 0 else math.pi)) @ Quaternion((0, 1, 0), -al)) for s in (-1, 1) for e in (-1, 1)])
    part(join('br', [box('p', (34, 58, 3), (0, 0, BOARD - 1.4 - SZ), .7), lathe('r', rprof([(0, -25), (4.4, -25), (4.4, 25), (0, 25)], .5), 20, 'y'), *[extrude('c', [(-13, BOARD - 1 - SZ), (-6, -5), (6, -5), (13, BOARD - 1 - SZ)], 4, .5, 2, 'xz', s * 22) for s in (-1, 1)]]), 'benchBracket', 'iron', g, 'Seat bracket — steel', grain='x', inst=[I(at(s * SX, 0, SZ)) for s in (-1, 1)])
    # seat
    sk = lambda a, b, r: [(CX + x, CY + y) for x, y in rrect(-a, -b, a, b, r)]; part(extrude('sk', [sk(220.4, 107.4, 4), sk(211, 98, 2)[::-1]], BOARD - 388.8, .8, 2, 'xy', (BOARD + 387.2) / 2), 'benchSkirt', 'lacquerSatin', g, 'Seat skirt', grain='x')
    edge = [(9, BOARD), (6.0, BOARD), (3.9, BOARD + .5), (2.2, BOARD + 1.9), (1.3, BOARD + 3.9), (1.1, BOARD + 5.2), (.4, BOARD + 5.7), (0, BOARD + 6.6), (0, BOARD + 11.4), (.35, BOARD + 13.0), (1.2, BOARD + 14.3), (2.6, BOARD + 15.0), (4.4, BOARD + 15.1), (12, BOARD + 15.1)]
    part(slab('board', 286.5, 172.5, 13, edge, 10), 'benchBoard', 'lacquer', g, 'Seat board', grain='x', sharp=30)
    seat = hide(); part(seat, 'benchSeat', 'hide', g, 'Tufted seat — aniline leather over horsehair', uv=False, wn=False, sharp=84)
    part(cord(around(279.4, 165.4, 25, BOARD + 15.1 + 3.1), 3.3), 'benchPiping', 'hide', g, 'Welt — leather round a cotton cord', uv=False, wn=False, sharp=60)
    dome = [(0, -2.5), (7.4, -2.5), (8.6, -.6), (8.9, .9), (8.6, 2.3), (7.8, 3.7), (6.5, 4.9), (4.8, 5.8), (2.5, 6.4), (0, 6.6)]
    part(lathe('btn', dome, 40), 'benchButton', 'hide', g, 'Button — leather over a brass shell', grain='x', wn=False, sharp=60, inst=[I(at(u, v, TOP + float(crown(u, v)) - DEEP + 2.6), Quaternion((math.cos(a), math.sin(a), 0), rng.normal(0, .06)) @ qz(rng.uniform(0, 360))) for (u, v), a in zip(BTN, rng.uniform(0, 6.28, len(BTN)))])
    s0 = screw('bs', 3.1, 1.7, 1.3, 9, 'oval', .9); part(s0, 'benchScrew', 'brass', g, 'Slotted screw — brass', grain='z', sharp=32, inst=[I(at(s * (ex + 2.4), 16.2 * math.cos(a), HZ_ + 16.2 * math.sin(a)), side(s) @ qz(rng.uniform(0, 180))) for s in (-1, 1) for a in (math.pi / 2, math.pi / 2 + 2.094, math.pi / 2 - 2.094)] + [I(at(sx * (LX - 14 + dx), sy * (LY - 14 + dy), 345.1), qx(180)) for sx, sy in four for dx, dy in ((7, -9), (-9, 7))])
def dup(o): q = bpy.data.objects.new(o.name, o.data.copy()); bpy.context.scene.collection.objects.link(q); return q
