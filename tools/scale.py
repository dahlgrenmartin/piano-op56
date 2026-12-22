"""
OPUS 56 - scale design.

Single source of truth for the instrument's geometry. Pure numpy, no bpy, so it is shared by the
plate SDF solver, the Blender part builder, and (through JSON) the runtime.

Units: millimetres.  x: bass(-) -> treble(+).  y: 0 at the front edge of the white keys, + towards the tail.
z: 0 at the floor.
"""
import numpy as np, json, math

KB = 671.0                    # key-bed top (z)
KEY_TOP = KB + 64.0
STR_H = 197.0                 # string plane above the key-bed at the strike line
ZS = KB + STR_H               # 868
STRIKE = 510.0                # y of the hammer strike line
RIM_BOT, RIM_TOP = 622.0, 986.0
SB_TOP = 834.0                # soundboard upper face at the edge
WEB_TOP = 859.0               # plate web upper face
N = 88
HALF_W = 785.0
FRONT_Y = -66.0
SECTIONS = [(1, 20), (21, 37), (38, 53), (54, 70), (71, 88)]
WP = 23.5                     # white key pitch
OCT = 164.5
LAST_DAMPER = 69

NAMES = ['A', 'A#', 'B', 'C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#']
def name(n): i = (n - 1) % 12; return NAMES[i] + str((n + 8) // 12)
def is_black(n): return '#' in NAMES[(n - 1) % 12]

def smooth(a, b, t):
    t = np.clip((t - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- action x positions
_S, _G = 13.2, 14.9
def action_x(n):
    s = next(i for i, (a, b) in enumerate(SECTIONS) if a <= n <= b)
    return -604.0 + (n - 1) * _S + s * _G

def break_x(i):  # centre of gap after section i
    return 0.5 * (action_x(SECTIONS[i][1]) + action_x(SECTIONS[i][1] + 1))

# ---------------------------------------------------------------- string scale
def speaking(n):
    if n <= 20: return 2012 - (n - 1) * 27.5
    return 50.0 * 1.885 ** ((88 - n) / 12.0) * (1 - 0.045 * smooth(30, 21, n))
def strike_ratio(n):
    return float(np.interp(n, [1, 20, 40, 60, 75, 88], [1/8.4, 1/8.4, 1/9.2, 1/10.5, 1/12.5, 1/16]))
def angle(n):
    if n <= 20: return math.radians(12.4 + (n - 1) / 19 * 2.0)
    return math.radians(float(np.interp(n, [21, 38, 54, 71, 88], [-9.4, -6.2, -3.0, -0.6, 0.8])))
def unison(n): return 1 if n <= 8 else 2 if n <= 13 else 3
def wound(n): return n <= 20
def wire_r(n):
    """(outer radius, core radius) in mm"""
    if n <= 20:
        return (float(np.interp(n, [1, 8, 9, 13, 14, 20], [3.05, 2.35, 1.95, 1.6, 1.45, 1.05])),
                float(np.interp(n, [1, 20], [0.80, 0.52])))
    d = float(np.interp(n, [21, 40, 60, 88], [1.225, 1.05, 0.95, 0.80])) / 2
    return d, d

def strings():
    out = []
    for n in range(1, N + 1):
        L, a = speaking(n), angle(n); k = strike_ratio(n)
        xh = action_x(n); d = np.array([math.sin(a), math.cos(a)]); nrm = np.array([d[1], -d[0]])
        bass = n <= 20
        zf = ZS + (8 if bass else 0); zb = ZS + (38 if bass else 5)
        u = unison(n); sp = {1: 0, 2: 7.2, 3: 4.4 if not bass else 5.2}[u]
        for j in range(u):
            off = (j - (u - 1) / 2) * sp
            h = np.array([xh, STRIKE]) + nrm * off
            f = h - d * L * k                                    # front termination (agraffe / capo)
            nf = min(max(n + (j - (u - 1) / 2) / u, 1), 20) if bass else min(max(n + (j - (u - 1) / 2) / u, 21), 88)
            b1 = h + d * speaking(nf) * (1 - k)                  # speaking bridge pin: unisons follow the bridge curve
            bw = 30 if bass else float(np.interp(n, [21, 88], [30, 20]))
            side = 3.2 if n > 60 else 4.2
            b2 = b1 + d * bw + nrm * side                         # rear bridge pin (string is side-drafted)
            # rear duplex + hitch
            tail = float(np.interp(n, [1, 20, 21, 40, 60, 88], [120, 105, 130, 95, 70, 46])) + (j % 2) * 11
            hp = b2 + d * tail
            # tuning pin: rows of unison, staggered
            yf = f[1]
            base = yf - 46 - (yf - 274) * 0.2
            row = [0, 1, 2][j] if u > 1 else 0
            tp = np.array([xh + (j - (u - 1) / 2) * 5.2 * (1.0 if u > 1 else 0) - math.sin(a) * 60 + ((n % 2) - .5) * 1.0,
                           base - row * 21.5 - (n % 2) * 9.5])
            ro, rc = wire_r(n)
            out.append(dict(n=n, j=j, wound=wound(n), r=ro, rc=rc,
                            pin=[*tp, WEB_TOP + 17.0], f=[*f, zf], h=[*h, zf + (zb - zf) * k],
                            b1=[*b1, zb], b2=[*b2, zb - .6], hitch=[*hp, WEB_TOP + (7 if not bass else 9)], L=L, k=k))
    return out

# ---------------------------------------------------------------- outline
RIM_PTS = np.array([(785, -66), (785, 120), (785, 330), (784, 480), (778, 590), (752, 710), (694, 830), (606, 945), (512, 1062),
    (428, 1195), (358, 1350), (302, 1530), (258, 1725), (222, 1930), (186, 2130), (138, 2315), (62, 2475), (-52, 2596), (-200, 2659),
    (-370, 2675), (-540, 2672), (-664, 2640), (-746, 2566), (-781, 2460), (-785, 2330), (-785, 2100), (-785, 1500), (-785, 700), (-785, -66)], float)

def outline(offset=0.0, step=6.0):
    """Smooth rim centre outline (open at the front), offset inward by `offset`. Returns (m,2)."""
    from scipy.interpolate import splprep, splev
    p = RIM_PTS
    # chord-length cubic spline, straight front portions kept by dense points
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T) ** 0.75)]
    tck, _ = splprep(p.T, u=d / d[-1], s=60, k=3)
    u = np.linspace(0, 1, 4000); x, y = splev(u, tck); q = np.c_[x, y]
    q[:, 0] = np.clip(q[:, 0], -785, 785)
    # smooth curvature
    from scipy.ndimage import gaussian_filter1d
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    m = int(s[-1] / step) + 1; si = np.linspace(0, s[-1], m)
    q = np.c_[np.interp(si, s, q[:, 0]), np.interp(si, s, q[:, 1])]
    qs = gaussian_filter1d(q, 70 / step, axis=0, mode='nearest')
    q = qs
    side = np.sign(q[:, 0]) * 785.0; w = smooth(430, 760, q[:, 1]); w[q[:, 0] < 0] = smooth(1500, 2100, q[q[:, 0] < 0][:, 1])
    q[:, 0] = side * (1 - w) + q[:, 0] * w
    q[0] = (785, FRONT_Y); q[-1] = (-785, FRONT_Y)
    if offset:
        t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
        q = q + np.c_[-t[:, 1], t[:, 0]] * offset     # path runs treble-front -> tail -> bass-front: left normal points inward
    return q

# ---------------------------------------------------------------- bridges
def bridge_line(lo, hi, ext=None):
    ext = ext or ((26, 26) if lo > 20 else (26, 50)); ss = [s for s in strings() if lo <= s['n'] <= hi]        # the bass bridge runs on until its last pins stand on the full height
    P = []
    for n in range(lo, hi + 1):
        g = [s for s in ss if s['n'] == n]
        P.append(np.mean([(np.array(s['b1'][:2]) + np.array(s['b2'][:2])) / 2 for s in g], axis=0))
    P = np.array(P)
    from scipy.ndimage import gaussian_filter1d
    P = gaussian_filter1d(P, 1.2, axis=0, mode='nearest') * .5 + P * .5
    a = P[0] - (P[3] - P[0]) / np.linalg.norm(P[3] - P[0]) * ext[0]; b = P[-1] + (P[-1] - P[-4]) / np.linalg.norm(P[-1] - P[-4]) * ext[1]
    return np.vstack([a, P, b])

def white_x(n):
    """centre x of white key n (or the black key centre)."""
    w = sum(1 for k in range(1, n) if not is_black(k))
    if not is_black(n): return -611.0 + WP * (w + .5)
    off = {'A#': 2.1, 'C#': -2.3, 'D#': 2.3, 'F#': -3.2, 'G#': 0.0}[NAMES[(n - 1) % 12]]
    return -611.0 + WP * w + off

if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    S = strings(); print(len(S), 'strings', sum(s['wound'] for s in S), 'wound')
    fig, ax = plt.subplots(figsize=(11, 18)); o = outline(); ax.plot(*o.T, 'k', lw=2); ax.plot(*outline(70).T, 'k', lw=1)
    for s in S:
        p = np.array([s['pin'], s['f'], s['b1'], s['b2'], s['hitch']]); ax.plot(p[:, 0], p[:, 1], c='tab:orange' if s['wound'] else '.4', lw=.6)
        ax.plot(*s['pin'][:2], 'b.', ms=3); ax.plot(*s['hitch'][:2], 'r.', ms=3)
    ax.plot(*bridge_line(21, 88).T, 'g', lw=4, alpha=.4); ax.plot(*bridge_line(1, 20).T, 'g', lw=4, alpha=.4)
    ax.axhline(STRIKE, c='c'); ax.axhline(150, c='m'); ax.set_aspect('equal'); fig.tight_layout(); fig.savefig('.cache/scale.png', dpi=60)
