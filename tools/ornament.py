"""Carves the stucco: every ornament of the hall as one height field -> relief atlas (normal, occlusion, height).      python tools/ornament.py [preview.jpg]
Atlas 2048 x 2048 px, 1 unit = 1 px / 1024:  frieze y 0-.44 | spandrel x 0-1, y .46-2 | panel x 1.02-2, y .46-1.12 | strip x 1.02-1.38, y 1.14-2 | roundel x 1.42-2, y 1.14-1.72
A leaf is what a plasterer models: a bent rib, lobes to either side of it, every lobe a fan of hollowed leaflets with raised rims, the tip rolled over towards the room.
"""
import numpy as np, math, os, sys
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates
PI = math.pi; N = 2048; PX = 1 / 1024; rng = np.random.default_rng(5); H = np.zeros((N, N), np.float32); CLIP = [0, 2, 0, 2]
def ss(a, b, t): t = np.clip((t - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def window(x0, x1, y0, y1):
    x0, x1, y0, y1 = max(x0, CLIP[0]), min(x1, CLIP[1]), max(y0, CLIP[2]), min(y1, CLIP[3]); i0, i1, j0, j1 = int(max(0, x0 / PX)), int(min(N, x1 / PX + 1)), int(max(0, y0 / PX)), int(min(N, y1 / PX + 1))
    if i1 - i0 < 2 or j1 - j0 < 2: return None
    X, Y = np.meshgrid((np.arange(i0, i1) + .5) * PX, (np.arange(j0, j1) + .5) * PX); return (slice(j0, j1), slice(i0, i1)), X, Y
def lay(s, h, z=0.):
    """what is carved over what: the higher surface wins, with a soft crease of a millimetre"""
    a, b = H[s], np.where(h > 0, h + z, 0); k = .0012; H[s] = np.maximum(a, b) + np.where((a > 0) & (b > 0), k * np.exp(-np.abs(a - b) / k) * .35, 0)
def fan(X, Y, l, psi, m, notch):
    """a palm of m spooned fingers about the x axis: (inside, 0 at the root - 1 at the rim, 0 in the middle of a finger - 1 between two, -1 .. 1 across the palm)"""
    r = np.hypot(X, Y); ph = np.arctan2(Y, X); g = (ph + psi) / (2 * psi / m); u = np.where(np.abs(ph) > psi, 1, 2 * np.abs(g - np.floor(g) - .5)); q = r / np.maximum(l * (1 - .28 * np.abs(ph / psi) ** 2.2) * (1 - notch * (1 - np.sqrt(np.clip(1 - u ** 2.3, 0, 1)))), 1e-6); return (q < 1) & (np.abs(ph) <= psi), q, u, ph / psi
def edge(q, w): k = np.clip((1 - q) / w, 0, 1); return np.sqrt(k * (2 - k))
def acanthus(S, T, L, W, lobes=4, fingers=5, wl=1., wr=1., notch=.36, curl=.55):
    """height, in units of W, of a leaf whose rib runs along S from 0 to L. wl, wr < 1 turn one half away from the eye. Veins leave along the rib and then fan out; pipes run down from the gaps between the lobes"""
    fu = np.clip(S / L, 0, 1); T = np.where(T > 0, T / max(wl, .02), T / max(wr, .02)); v = np.abs(T) / W; web = .17 * (1 - .62 * fu); h = np.where((v < web) & (S > 0) & (S < L * .84), .34, 0.); Sw = S + .34 * W * np.exp(-np.abs(T) / (.24 * W)); pipes = []
    for i in range(lobes):                                                                         # every pair of lobes lies over the pair below
        f = i / max(1, lobes - 1); s0 = L * (.10 + .56 * f ** 1.05); l = W * (1.16 + .16 * math.sin(PI * min(1, .2 + f * .8)) - .44 * f ** 1.5); a = math.radians(58 - 24 * f); c, s = math.cos(a), math.sin(a); X = (Sw - s0) * c + np.abs(T) * s; Y = -(Sw - s0) * s + np.abs(T) * c
        ins, q, u, p = fan(X, Y, l, math.radians(54 - 10 * f), fingers, notch * (1 - .15 * f)); z = (.25 + .30 * np.sin(np.clip(q * .82 + .12, 0, 1) * PI) + (.17 * u ** 2.2 - .05) * ss(.12, .55, q) * (1 - .45 * ss(.75, 1, q)) - .10 * p + .06 * f) * (.52 + .48 * edge(q, .13)); h = np.where(ins & (S > -.3 * W), np.where(v < web, np.maximum(h, z), z), h)
        if i: pipes.append((s0 + .10 * L, W * (.52 - .16 * f)))
    s0 = L * .70; ins, q, u, p = fan(S - s0, T * .92, L - s0, math.radians(66), fingers, notch * .8); h = np.where(ins, (.36 + curl * ss(0, .72, q) * (1 - .55 * ss(.82, 1, q)) + (.15 * u ** 2.2 - .05) * ss(.1, .5, q)) * (.42 + .58 * edge(q, .18)), h); on = h > 0
    for se, te in pipes: k = np.clip(S / se, 0, 1); d = (np.abs(T) - (W * .13 + (te - W * .13) * k ** 2.4)) / (W * .050); h = np.where(on & (S < se), h + (.10 * np.exp(-d * d) - .05 * np.exp(-((np.abs(d) - 1.9) / .8) ** 2)) * ss(1, .70, k) * ss(-.02, .10, S / L), h)
    rb = .080 * (1 - .62 * fu); h = np.where(on, h + (.24 * (1 - .45 * fu) * np.exp(-(v / rb) ** 2) - .10 * (1 - .8 * fu) * np.exp(-((v - rb * 2.1) / (rb * .8)) ** 2)) * ss(1.0, .80, S / L), h); return np.where(on, h + .16 * (1 - np.clip(v, 0, 1) ** 2), 0)
def leaf(p, a, L, W, bend=0., z=0., tip=0., lobes=4, fingers=5, **kw):
    """base p, heading a, length L, half width W, bend = turn along the leaf, tip = extra turn in the last third"""
    n = 120; u = np.linspace(0, 1, n); th = a + bend * u + tip * ss(.55, 1, u); sp = np.c_[p[0] + np.r_[0, np.cumsum(np.cos(th))[:-1]] * L / (n - 1), p[1] + np.r_[0, np.cumsum(np.sin(th))[:-1]] * L / (n - 1)]; m = W * 1.4
    w = window(sp[:, 0].min() - m, sp[:, 0].max() + m, sp[:, 1].min() - m, sp[:, 1].max() + m)
    if w is None: return
    sl, X, Y = w; d, i = cKDTree(sp).query(np.c_[X.ravel(), Y.ravel()]); i = i.reshape(X.shape); d = d.reshape(X.shape); dx, dy = X - sp[i, 0], Y - sp[i, 1]; al = dx * np.cos(th[i]) + dy * np.sin(th[i]); T = -dx * np.sin(th[i]) + dy * np.cos(th[i]); S = u[i] * L + al; T = np.where(d > m, 9, T); h = acanthus(S, T, L, W, lobes, fingers, **kw) * W; lay(sl, h * ss(-.10, .10, S / L), z)
def stem(P, r, z=0., twist=9., bead=False):
    """a reeded stalk along a path"""
    P = np.asarray(P, float); q = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(8, int(q[-1] / .0012)); t = np.linspace(0, q[-1], n); C = np.c_[np.interp(t, q, P[:, 0]), np.interp(t, q, P[:, 1])]; R = np.interp(t, q, np.broadcast_to(r, len(P))); m = R.max() * 1.1
    w = window(C[:, 0].min() - m, C[:, 0].max() + m, C[:, 1].min() - m, C[:, 1].max() + m)
    if w is None: return
    s, X, Y = w; d, i = cKDTree(C).query(np.c_[X.ravel(), Y.ravel()], distance_upper_bound=m); i = np.minimum(i, n - 1); d, i = d.reshape(X.shape), i.reshape(X.shape); rr = R[i]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; sd = (X - C[i, 0]) * -T[i, 1] + (Y - C[i, 1]) * T[i, 0]; a = np.clip(d / rr, 0, 1)
    if bead: k = np.abs(((t[i] / (2.15 * rr)) % 1) - .5) * 2; h = np.sqrt(np.clip(1 - a ** 2 - (k * 1.05) ** 2, 0, 1)) * rr * 1.1 + .25 * rr * (a < .75)
    else: h = np.sqrt(1 - a ** 2) * rr * (1.05 + (.13 * np.cos(np.arcsin(np.clip(sd / rr, -1, 1)) * 7 + t[i] / rr / twist) if twist else 0))
    lay(s, np.where(d < rr, h, 0), z)
def ball(c, r, z=0., f=1.):
    w = window(c[0] - r, c[0] + r, c[1] - r, c[1] + r)
    if w: s, X, Y = w; d = np.hypot(X - c[0], Y - c[1]) / r; lay(s, np.where(d < 1, np.sqrt(np.clip(1 - d * d, 0, 1)) * r * f, 0), z)
def petal(c, a, R, wd, z, h, cup=.6):
    w = window(c[0] - R, c[0] + R, c[1] - R, c[1] + R)
    if w is None: return
    s, X, Y = w; S = (X - c[0]) * math.cos(a) + (Y - c[1]) * math.sin(a); T = -(X - c[0]) * math.sin(a) + (Y - c[1]) * math.cos(a); p = S / R; b = wd * R * np.sqrt(np.clip(np.sin(np.clip(p, 0, 1) ** .72 * PI), 0, 1)) * (1 - .10 * np.exp(-((p - .97) / .05) ** 2)); q = np.abs(T) / np.maximum(b, 1e-6); e = np.where((p > 0) & (p < 1) & (q < 1), 1, 0)
    lay(s, e * R * h * (.45 + .55 * ss(.15, .85, p) - cup * .45 * np.exp(-(q / .55) ** 2) * ss(.1, .5, p) + .10 * np.exp(-(q / .10) ** 2)) * np.sqrt(np.clip(1 - q ** 6, 0, 1)) * (1 - .5 * ss(.9, 1, p)), z)
def rosette(c, R, k=6, z=.0, rot=0.):
    for i in range(k): petal(c, rot + (i + .5) * 2 * PI / k, R, .40, z, .20)
    for i in range(k): petal(c, rot + i * 2 * PI / k, R * .86, .42, z + R * .07, .24)
    for i in range(k): petal(c, rot + (i + .5) * 2 * PI / k, R * .52, .42, z + R * .20, .34)
    ball(c, R * .17, z + R * .30); [ball((c[0] + math.cos(i * 2 * PI / 9) * R * .19, c[1] + math.sin(i * 2 * PI / 9) * R * .19), R * .052, z + R * .34) for i in range(9)]
def husk(p, a, L, z=.004):
    """bellflower: three petals and a pip, for drops and garlands"""
    for o, l, w in ((.42, .86, .30), (-.42, .86, .30), (0, 1., .34)): petal(p, a + o, L * l, w, z + (.10 * L if o == 0 else 0), .30, .7)
    ball((p[0] + math.cos(a) * L * 1.06, p[1] + math.sin(a) * L * 1.06), L * .085, z)
def bez(a, b, c, d, n=60): t = np.linspace(0, 1, n)[:, None]; a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d)); return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d
def scroll(c, R, a0, turns, sg, r0, ros=.42, outer=5, inner=4, z=.0, k=6, W=.40, L=1.10, first=.02):
    """a spiral that winds into a flower, sg = 1 anticlockwise. Leaves lie along the flow, their full side outwards, and curl away from it at the tip"""
    n = 260; t = np.linspace(0, 1, n); a = a0 + sg * t * turns * 2 * PI; q = R * (1 - (1 - ros * .95) * t ** .9); P = np.c_[c[0] + q * np.cos(a), c[1] + q * np.sin(a)]; stem(P, r0 * (1 - .45 * t), z + .002); tw = lambda full: dict(wl=.42, wr=full) if sg > 0 else dict(wl=full, wr=.42); hd = lambda j: math.atan2(*(P[min(j + 2, n - 1)] - P[max(j - 2, 0)])[::-1])
    for i in range(inner): j = int((.10 + .72 * i / max(1, inner - 1)) * (n - 1)); f = q[j] / R; leaf(P[j], hd(j) + sg * .30, R * .62 * f, R * .20 * f, sg * 1.5, z + .001, sg * .9, 3, 3, **(dict(wl=1., wr=.5) if sg > 0 else dict(wl=.5, wr=1.)))
    for i in reversed(range(outer)): e = i / max(1, outer - 1); j = int((first + .66 * e) * (n - 1)); f = q[j] / R * (1 - .16 * e); leaf(P[j], hd(j) - sg * .34, R * L * f, R * W * f, sg * .85, z + .004 + .003 * (outer - i), -sg * 1.5, 4, 5 if R * f > .1 else 3, **tw(1.))
    rosette(c, R * ros, k, z + .004, a0); return P
# ------------------------------------------------------------------------------------------------ frieze: one 2 m period of a running scroll
def frieze(h=.44):
    CLIP[:] = [0, 2, .012, h - .012]; m = h / 2; P = .5; R = h * .315
    for o in (-2, 0, 2):
        for i in range(-1, 5): sg = 1 if i % 2 == 0 else -1; cx = o + (i + .5) * P; stem(bez((cx, m - sg * R), (cx + P * .42, m - sg * R * 1.12), (cx + P * .58, m + sg * R * 1.12), (cx + P, m + sg * R)), .0125, .002)
        for i in range(-1, 5):
            sg = 1 if i % 2 == 0 else -1; cx = o + (i + .5) * P; scroll((cx, m), R, -sg * PI / 2, 1.22, sg, .0115, .48, 4, 3, .002, 6, .40, 1.0, .10)
            leaf((cx + P * .30, m - sg * R * .86), sg * .30, .195, .058, sg * .75, .008, -sg * 1.5, 4, 5, **(dict(wl=.5) if sg > 0 else dict(wr=.5))); leaf((cx + P * .47, m - sg * R * .10), sg * 1.05, .175, .056, -sg * .6, .010, sg * 1.5, 4, 5, **(dict(wr=.5) if sg > 0 else dict(wl=.5))); leaf((cx - P * .06, m - sg * R), -sg * .05, .165, .052, -sg * .2, .012, -sg * .9, 4, 5)
# ------------------------------------------------------------------------------------------------ spandrel: half of it, mirrored about its left edge. x 1 unit = 2.12 m on the wall
RO_, XU_, ZS_ = 2.99 / 2.12, 3.829 / 2.12, .05 / 2.12                                             # the great arch: radius, distance of its axis, height of its spring
def spandrel(x0=0., y0=.46):
    CLIP[:] = [0, 1.0, .46, 1.995]; o = lambda x, y: (x0 + x, y0 + y); up = PI / 2
    s, X, Y = window(0, 1.01, .46, 2); X, Y = X - x0, Y - y0 - ZS_; e = np.minimum(np.hypot(X - XU_, Y) - RO_, 3.16 / 2.12 - Y); fr = lambda c, w: np.clip(1 - ((e - c) / w) ** 2, 0, 1) ** .5; lay(s, np.maximum(fr(.044, .0105) * .016, np.maximum(fr(.0665, .004) * .007, fr(.0225, .004) * .007)))      # moulded frame along the arch and the cornice
    # one stem from the calyx at the foot through three scrolls, turning the other way each time, into a tail along the cornice. Two tendrils fill the corners it leaves
    stem(bez(o(.015, .16), o(.05, .30), o(.070, .42), o(.076, .575)), np.linspace(.017, .012, 60), .003); stem(bez(o(.196, .695), o(.28, .70), o(.28, .820), o(.395, .826)), np.linspace(.013, .015, 60), .003); stem(bez(o(.600, 1.030), o(.605, 1.12), o(.622, 1.15), o(.628, 1.245)), .011, .003); stem(bez(o(.740, 1.362), o(.82, 1.372), o(.88, 1.350), o(.955, 1.352)), np.linspace(.009, .004, 60), .002)
    stem(bez(o(.25, .715), o(.20, .72), o(.115, .74), o(.105, .835)), np.linspace(.010, .008, 60), .002); stem(bez(o(.05, 1.17), o(.12, 1.18), o(.125, 1.25), o(.135, 1.310)), np.linspace(.010, .008, 60), .002)
    leaf(o(.86, 1.352), -.02, .130, .036, .1, .004, 0, 3, 5); leaf(o(.765, 1.358), -.16, .175, .056, .2, .007, .5, 4, 5)
    scroll(o(.168, .842), .060, PI, 1.10, -1, .0075, .52, 4, 2, .002, 5, .44, 1.05); scroll(o(.202, 1.312), .064, PI, 1.10, -1, .0075, .52, 4, 2, .002, 5, .44, 1.05)
    scroll(o(.740, 1.245), .114, PI, 1.25, -1, .0100, .46, 5, 3, .002, 6, .42, 1.08); scroll(o(.395, 1.030), .204, -up, 1.30, 1, .0150, .42, 7, 5, .003, 6, .39, 1.0); scroll(o(.194, .575), .118, PI, 1.25, -1, .0105, .46, 5, 3, .002, 6, .44, 1.08)
    for p, a, L, W, bd, tp, kw in (((.300, .750), .80, .240, .076, -.55, 1.5, dict(wr=.6)), ((.262, .705), .05, .180, .056, -.6, -.8, {}), ((.605, 1.08), 1.30, .170, .056, -.70, 1.6, dict(wr=.6)), ((.590, .985), .85, .165, .052, -.7, -.9, {}), ((.052, .36), 1.35, .160, .050, -.75, -.9, dict(wl=.6)), ((.050, .32), .85, .180, .056, -.9, -.8, {}), ((.44, 1.235), .35, .165, .052, -.55, -.7, {}), ((.150, .430), -.15, .135, .040, -.5, .8, {}), ((.50, .860), .10, .150, .048, .7, -1.3, {}), ((.085, 1.200), 1.25, .130, .042, .5, -1.3, {}), ((.545, 1.215), 1.15, .140, .046, -.75, .9, {})): leaf(o(*p), a, L, W, bd, .008, tp, 4, 5, **kw)
    # the drop on the axis, and the calyx it all grows from
    for i, (y, L) in enumerate(((.885, .092), (.800, .084), (.723, .076), (.653, .069), (.590, .062), (.533, .055), (.483, .048))): husk(o(0, y), -up, L, .008)
    leaf(o(.004, .145), up - .42, .235, .070, -.55, .010, -1.4, 4, 5, wl=.6); leaf(o(0, .125), up, .215, .066, 0, .022, 0, 4, 5, curl=.8); leaf(o(.006, .160), up - 1.05, .165, .048, -.2, .006, 1.4, 4, 5)
    # the boss: a rosette in a beaded ring, leaves about it, a shell above
    for a in np.linspace(-up + .30, up - .30, 6): leaf(o(math.cos(a) * .100, 1.030 + math.sin(a) * .100), a, .092, .036, 0, .002, 0, 3, 3)
    t = np.linspace(-up, up, 90); s, X, Y = window(0, .13, y0 + .90, y0 + 1.16); d = np.hypot(X - x0, Y - y0 - 1.03); lay(s, np.where(d < .112, .018 + .008 * (d / .112) ** 2, 0)); stem(np.c_[x0 + .106 * np.cos(t), y0 + 1.03 + .106 * np.sin(t)], .0105, .022, 0, True); rosette(o(0, 1.03), .090, 8, .020)
    for i in range(5): a = up - i * .30; petal(o(0, 1.185), a, .170 * (1 - .05 * i), .17, .008 + .0015 * (5 - i), .17, .9)
    ball(o(0, 1.188), .024, .016); leaf(o(.016, 1.178), -.02, .165, .050, .75, .006, -1.5, 4, 5)
# ------------------------------------------------------------------------------------------------ dado panel: a lyre between branches of laurel
def panel(x0=1.02, y0=.46, w=.98, h=.66):
    CLIP[:] = [x0, x0 + w - .002, y0, y0 + h]; c = np.array([x0 + w / 2, y0 + h * .46]); t = np.linspace(0, 1, 60)
    for s in (-1, 1):
        br = np.c_[s * (.06 + .34 * np.sin(t * PI * .62)), -.24 + .47 * t ** 1.1]; stem(c + br, .007 * (1 - .5 * t), .002)
        for j in range(2, 59, 3):
            T = br[j + 1] - br[max(j - 1, 0)]; g = math.atan2(T[1], T[0]); L = .098 * (1 - .35 * t[j])
            for d in (-1, 1): petal(c + br[j], g + d * .55, L, .17, .003 + .002 * (d + 1), .11, .5)
            if j % 9 == 2: [ball(c + br[j] + [s * (.012 + .010 * e), .016 + .012 * (e % 2)], .0075, .008) for e in range(3)]
        q = np.array([(.030, -.17), (.105, -.12), (.115, -.03), (.062, .06), (.072, .13), (.120, .165), (.105, .205), (.075, .19)]); i = np.linspace(0, len(q) - 1, 80); f = np.c_[np.interp(i, np.arange(len(q)), q[:, 0]), np.interp(i, np.arange(len(q)), q[:, 1])]; k = np.ones(15) / 15; sm = np.c_[np.convolve(np.pad(f[:, 0], 7, 'edge'), k, 'valid'), np.convolve(np.pad(f[:, 1], 7, 'edge'), k, 'valid')]; stem(c + sm * [s, 1], np.linspace(.016, .010, 80), .004); rosette(c + [s * .078, .192], .021, 5, .008); leaf(c + [s * .046, -.170], PI / 2 - s * 1.05, .135, .032, s * 1.0, .012, -s * .9, 4, 3)
    stem(np.array([c + [-.115, .118], c + [.115, .118]]), .011, .008); stem(np.array([c + [-.06, -.165], c + [.06, -.165]]), .018, .005); [stem(np.array([c + [(k - 3) * .0165, -.16], c + [(k - 3) * .0165, .118]]), .0022, .004, 0) for k in range(7)]
    for s in (-1, 1): leaf(c + [s * .02, -.25], (0 if s > 0 else PI) - s * .15, .25, .054, s * .8, .003, -s * 1.3, 4, 5)
    rosette(c + [0, -.245], .052, 6, .010)
# ------------------------------------------------------------------------------------------------ candelabrum strip
def strip(x0=1.02, y0=1.14, w=.36, h=.86):
    CLIP[:] = [x0, x0 + w, y0 + .002, y0 + h - .002]; c = x0 + w / 2; stem(np.array([[c, y0 + .01], [c, y0 + h - .01]]), .010)
    for i, y in enumerate(np.linspace(.03, h - .20, 5)):
        for s in (-1, 1): leaf((c, y0 + y), PI / 2 - s * (1.15 if i % 2 else .55), .170, .052, s * (.95 if i % 2 else -.55), .004, -s * (1.5 if i % 2 else -1.6), 4, 5)
        leaf((c, y0 + y + .030), PI / 2, .120, .040, 0, .012, 0, 4, 3, curl=.8); ball((c, y0 + y + .012), .019, .014)
    rosette((c, y0 + h - .075), .062, 6, .012)
if __name__ == '__main__':
    frieze(); spandrel(); panel(); strip(); CLIP[:] = [1.40, 2, 1.13, 1.73]; [leaf((1.71 + math.cos(a) * .10, 1.43 + math.sin(a) * .10), a, .185, .064, 0, .004 if e % 2 else .010, 0, 4, 5) for e, a in enumerate(np.arange(8) * PI / 4)]; rosette((1.71, 1.43), .150, 8, .024, PI / 8); CLIP[:] = [0, 2, 0, 2]
    # hand work: nothing is quite even, edges are rubbed
    n1, n2 = (gaussian_filter(rng.standard_normal((N, N)), q, mode='wrap') for q in (9, 28)); m = ss(0, .004, H); H = H * (1 + .035 * n1 / n1.std() * m) + .0006 * n2 / n2.std() * m; h = np.maximum(gaussian_filter(H, .8), 0); h[H <= 0] *= .6
    gy, gx = np.gradient(gaussian_filter(h, .5) / PX); n = np.dstack([-gx, -gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    ao = np.zeros_like(h); D = 20; J, I = np.mgrid[0:N, 0:N].astype(np.float32)                    # horizon in twenty directions, seven steps each
    for k in range(D):
        a = (k + .5) / D * 2 * PI; hor = np.zeros_like(h)
        for r in (2, 4, 8, 14, 24, 40, 64): q = map_coordinates(h, [J + math.sin(a) * r, I + math.cos(a) * r], order=1, mode='nearest', prefilter=False) if r < 9 else np.roll(h, (-int(round(math.sin(a) * r)), -int(round(math.cos(a) * r))), (0, 1)); hor = np.maximum(hor, (q - h) / (r * PX) * (1 - r / 110))
        ao += 1 - hor / np.sqrt(1 + hor * hor)
    ao = np.clip(ao / D, 0, 1); os.makedirs('.cache/geo', exist_ok=True); np.savez('.cache/geo/ornament.npz', z=h[::-1].astype(np.float32), n=n[::-1].astype(np.float32), ao=ao[::-1].astype(np.float32)); print('ornament', h.max(), ao.min(), ao.mean())      # stored top row first, like every picture
    if len(sys.argv) > 1:
        from PIL import Image
        l = np.array([-.42, .50, .62]); l /= np.linalg.norm(l); q = np.clip((n * l).sum(2), 0, 1) * .75 * np.clip(ao * 1.1, 0, 1) + .34 * ao ** 1.5; Image.fromarray((np.clip(q * .92, 0, 1) ** .62 * np.array([1, .975, .93])[:, None, None] * 255).transpose(1, 2, 0)[::-1].astype(np.uint8)).save(sys.argv[1], quality=92)
