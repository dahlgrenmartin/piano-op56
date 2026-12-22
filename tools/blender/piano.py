"""Builds every part of the OPUS 56 concert grand and writes piano.glb + piano.json."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(__file__)); ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
from lib import *
L = json.load(open(f'{ROOT}/.cache/geo/layout.json')); PJ = json.load(open(f'{ROOT}/.cache/geo/plate.json'))
KB, ZS, STRIKE, WEB = L['KB'], L['ZS'], L['STRIKE'], L['WEB_TOP']; AX, WX, BLK, ANG = L['ax'], L['wx'], L['black'], L['angle']
FONT = f'{ROOT}/tools/fonts/'
reset(); np.random.seed(56); R = np.random.rand
def ss(a, b, t): t = min(max((t - a) / (b - a), 0), 1); return t * t * (3 - 2 * t)

# ===================================================================================================== CASE
out = np.array(L['outline']['0'])
def rim():
    P = out; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; Nn = np.c_[-T[:, 1], T[:, 0]]; rings = []
    def top(y): return 986 - 178 * (1 - ss(92, 224, y))
    def bot(y): return 622 + 30 * (1 - ss(-60, 60, y))
    def nose(a): return 30 * (1 - math.cos(a)), 26 * (1 - math.cos(a))
    def ring(p, n, w, zt, zb, ins=0.0, r=4.0):
        q = []; o0, o1, a, b = ins, w - ins, zb + ins, zt - ins; r = max(r - ins, .4)
        for cx, cz, a0 in ((o0 + r, a + r, 180), (o1 - r, a + r, 270), (o1 - r, b - r, 0), (o0 + r, b - r, 90)):
            for t in (0, 22.5, 45, 67.5, 90): 
                an = math.radians(a0 + t); q.append((*(p + n * (cx + r * math.cos(an))), cz + r * math.sin(an)))
        return np.array(q)
    keep = [i for i in range(len(P)) if P[i][1] > -34]; P, T, Nn = P[keep], T[keep], Nn[keep]
    def noses(p0, t0, n0, rev):
        q = []
        for a in np.linspace(math.pi / 2, 0, 15):
            y = -34 - 34 * math.sin(a); dt, db = nose(a); p = np.array([p0[0], y]); e = max(0, (a - 1.25) / (math.pi / 2 - 1.25)); q.append(ring(p, n0, 84.0, top(y) - dt, bot(y) + db, 3.0 * (1 - math.sqrt(1 - e * e))))
        return q if not rev else q[::-1]
    rings += noses(P[0], T[0], Nn[0], False)
    for i in range(len(P)): y = P[i][1]; rings.append(ring(P[i], Nn[i], 84.0 if y < 196 else 24.0, top(y), bot(y)))
    rings += noses(P[-1], T[-1], Nn[-1], True)
    return loft('rim', rings)
o = rim(); me = o.data
# cylindrical uv along the rim so veneer / polish swirl follow the bend
part(o, 'rimOuter', 'lacquer', 'rim', 'Outer rim — 18 maple laminations, bent in one piece')
def sweep_plan(name, P, z0, z1, o0, o1, r=1.5):
    P = np.asarray(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]
    prof = rrect(o0, z0, o1, z1, r, 3); return loft(name, [np.array([(*(p + n * a), b) for a, b in prof]) for p, n in zip(P, N)])
sel = out[(out[:, 1] > 205)]
o = sweep_plan('ri', sel[::2], 628, 824.5, 24.4, 74); part(o, 'rimInner', 'maple', 'innerRim', 'Inner rim — hard rock maple')
# laminations read as fine lines on the inner rim's top: done in the shader (uv.y = depth)

# fronts stand on separate planes: keybed -40, key slip -48, key blocks -54
kb = box('kb', (1398.4, 600, 46), (0, 260, 648), 3); part(kb, 'keybed', 'lacquerSatin', 'keybed', 'Keybed — quarter-sawn spruce, five-ply', grain='x')
prof = [(-48, 641), (-48, 717), *arc(-37, 717, 11, 180, 90, 9)[1:], *arc(-9, 725, 3, 90, 0, 4), (-6, 672.2), (-39.6, 672.2), (-39.6, 641)]
part(extrude('ks', prof, 1232.6, 1.0, 3), 'keySlip', 'lacquer', 'keyslip', 'Key slip', grain='x')
prof = [(-54, 634), (-54, 726), *arc(-40, 726, 14, 180, 90, 9)[1:], (118, 740), (140, 748), (154, 762), (154, 672.2), (-41.5, 672.2), (-41.5, 634)]
part(extrude('kbk', prof, 82, 2.0, 4), 'keyBlock', 'lacquer', 'keyblock', 'Key block', grain='y', inst=[I((-658.6, 0, 0)), I((658.6, 0, 0))])
# fallboard, open: a swept S-profile
fb = np.vstack([bez((153, 741), (149.5, 762), (150, 792), (155, 824), 18), bez((155, 824), (160, 856), (165, 884), (170, 902), 14)[1:]])
bk = np.vstack([bez((186, 900), (182, 878), (178, 852), (173, 818), 10), bez((173, 818), (168, 790), (167, 764), (169, 741), 10)[1:]])
cap = arc(178, 902, 8, 175, 5, 9)
part(extrude('fb', [tuple(p) for p in np.vstack([fb, cap, bk])], 1398, 1.2, 2), 'fallboard', 'lacquer', 'fallboard', 'Fallboard', grain='x', sharp=30)
part(box('nf', (1226, 5, 5), (0, 150.5, 740.5), 1.2), 'nameboardFelt', 'feltRed', 'fallboard', 'Nameboard felt')
def on_fallboard(ob, zc, off=0.0):   # text built in xz, lay on the fallboard face at height zc
    a = fb; i = int(np.argmin(np.abs(a[:, 1] - zc))); t = a[min(i + 1, len(a) - 1)] - a[max(i - 1, 0)]; ang = math.degrees(math.atan2(t[0], t[1]))
    rot(ob, 90, 'X'); rot(ob, -ang, 'X'); return move(ob, (0, a[i][0] - off, zc))
o = on_fallboard(text('t', 'OPUS 56', FONT + 'Italiana-Regular.ttf', 52, .8, .12, spacing=1.18), 846); part(o, 'fallInlay', 'brass', 'fallboard', "Maker's inlay — solid brass", grain='x')
o = on_fallboard(text('t', 'CONCERT GRAND', FONT + 'Italiana-Regular.ttf', 11.5, .5, .06, spacing=1.7), 809); part(o, 'fallInlay2', 'brass', 'fallboard', '', grain='x')
h = join('fh', [lathe('b', rprof([(0, -690), (3.4, -690), (3.4, 690), (0, 690)], .5), 12, 'x', (0, 181, 912.0)), box('bb', (1380, 8, 1.4), (0, 187, 911.4), .3)])
part(lathe('fk', rprof([(0, 0), (4, 0), (4, 5), (8.5, 9), (9.5, 14), (6, 18), (0, 19)], 2.5, 5), 28), 'fallKnob', 'brass', 'fallboard', 'Fallboard knob', inst=[I((x, 151.5, 768), qx(90)) for x in (-560, 560)])
part(h, 'fallHinge', 'brass', 'fallboard', 'Continuous fallboard hinge', grain='x')
# stretcher behind the fallboard
part(box('st', (1398, 12, 122), (0, 195.5, 904), 2), 'stretcher', 'lacquer', 'fallboard', 'Stretcher', grain='x')

# music desk: a tray on two runners along the rim, the desk hinged to it, two legs that stand in a rack and fold into grooves in the desk's back
TT, LEAN = 947.0, 24.0; DK = (266.0, TT + 3.2)                   # top of the tray, lean of the desk in degrees, hinge pin of the desk (y, z)
md = crom([(-440, 0), (-441, 110), (-437, 178), (-418, 202), (-360, 212), (-180, 226), (0, 231), (180, 226), (360, 212), (418, 202), (437, 178), (441, 110), (440, 0)], 8)
def deskT(ob): rot(ob, 90, 'X'); rot(ob, -LEAN, 'X'); return move(ob, (0, *DK))      # from (along, up the desk, towards the player)
o = boolean(extrude('md', [tuple(p) for p in md], 14, 3.0, 4, 'xy', 7.0), [box('g', (9.4, 164, 16), (x, 74, 0)) for x in (-250, 250)]); part(deskT(o), 'musicDesk', 'lacquer', 'desk', 'Music desk', grain='x', sharp=30)
o = deskT(box('ml', (884, 12, 20), (0, 6, 23), 3)); part(o, 'deskLip', 'lacquer', 'desk', '', grain='x')
tray = rprof([(0, 225), (480, 225), (480, 290), (752, 290), (752, 350), (480, 350), (480, 435), (-480, 435), (-480, 350), (-752, 350), (-752, 290), (-480, 290), (-480, 225), (0, 225)], 14, 6)[:-1]
part(extrude('mt', tray, 14, 2.5, 3, 'xy', TT - 7), 'deskTray', 'lacquer', 'desk', 'Desk tray', grain='x', sharp=30)
RUN = [(sx * 752.3, 325, TT - 19.8) for sx in (-1, 1)]; part(box('mr', (18, 236, 12), (0, 0, 0), 1.6, 3), 'deskRail', 'brass', 'desk', 'Desk runner', inst=[I(p) for p in RUN])
knk = lambda r, a, b, ax='y', ch=.5: lathe('k', rprof([(0, a), (r, a), (r, b), (0, b)], ch), 28, ax)
part(move(join('dh', [knk(3, -30, -10.2, 'x'), knk(3, 10.2, 30, 'x'), knk(1.5, -30, 30, 'x', .3), box('l', (60, 17, 1.8), (0, 8.5, -2.6), .4)]), (0, *DK)), 'deskHinge', 'brass', 'desk', 'Desk hinge', inst=[I((x, 0, 0)) for x in (-330, 0, 330)])
part(deskT(join('dl', [knk(3, -9.8, 9.8, 'x'), box('l', (60, 17, 1.8), (0, 8.5, -.5), .4)])), 'deskHingeLeaf', 'brass', 'desk', '', inst=[I((x, 0, 0)) for x in (-330, 0, 330)])
LEG = 142.0; ln = math.radians(LEAN); LP = (DK[0] + 150 * math.sin(ln) - 4 * math.cos(ln), DK[1] + 150 * math.cos(ln) + 4 * math.sin(ln)); LZ = TT + 4.0; LY_ = LP[0] + math.sqrt(LEG ** 2 - (LP[1] - LZ) ** 2); LA = math.degrees(math.asin((LY_ - LP[0]) / LEG))
part(join('dp', [extrude('b', [*arc(0, 0, 2.8, 0, 180, 9), *arc(0, -LEG, 2.8, 180, 360, 9)], 7, .7, 2, 'yz'), knk(1.5, -5.2, 5.2, 'x', .3)]), 'deskProp', 'brass', 'desk', 'Desk leg', grain='z', inst=[I((x, *LP), qx(LA)) for x in (-250, 250)])
rk = [(LY_ + 23, TT - .4), (LY_ + 23, TT + 5.5), (LY_ + 15.4, TT + 5.5)]
for c in (12, 0, -12): rk += [(LY_ + c + 3.1, TT + 1.2), (LY_ + c - 3, TT + 1.2), (LY_ + c - 8.6, TT + 5.5)]
rk = rk + [(LY_ - 26, TT + 4.2), (LY_ - 28, TT - .4)]; part(extrude('rk', rk, 8.4, .35, 2, 'yz'), 'deskRack', 'brass', 'desk', 'Desk rack', inst=[I((x, 0, 0)) for x in (-250, 250)], sharp=32)

# lid, modelled shut. It is flush with the case along its hinges and stands 10 mm proud everywhere else. RIG holds the few numbers that the motion at run time shares with the model
HX, HZ, OPEN, LB = -785.9, 986.75, math.radians(38), 987.5       # hinge pin, opening angle, underside of the closed lid
p10, p24 = np.array(L['outline']['-10']), np.array(L['outline']['24']); p0 = p10 + (p24 - p10) * 10 / 34; k0 = next(i for i in range(len(p0) // 2, len(p0)) if p0[i][1] < 2280); al = np.r_[0, np.cumsum(np.hypot(*np.diff(p0, axis=0).T))]
lo = p0 + (p10 - p0) * np.array([ss(0, 440, al[k0] - a) for a in al])[:, None]; lm = lo[lo[:, 1] > 397.5]; lm = np.vstack([[lm[0][0], 397.5], lm[::2], [lm[-1][0], 397.5]])
part(extrude('lid', [tuple(p) for p in lm], 19, 4.0, 4, 'xy', LB + 9.5), 'lidMain', 'lacquer', 'lid', 'Main lid', sharp=30)
part(extrude('flap', rrect(-785, 168, 795, 396.5, 5), 19, 4.0, 4, 'xy', LB + 9.5), 'lidFlap', 'lacquer', 'lidFlap', 'Front lid', grain='x', sharp=30)
# hinges: one leaf let into the rim, one into the edge of the lid, five knuckles on one pin
HY, HL = [560, 1330, 2100], 38.0; leaf = lambda z0, z1: extrude('l', rrect(-HL, z0, HL, z1, 2.4), 2.9, .3, 2, 'yz', 1.95)
fin = [(1.9, 0), (1.9, 1.0), (3.0, 1.5), (3.0, 2.2), (2.1, 2.9), (2.9, 4.1), (3.35, 5.5), (2.9, 7.0), (1.7, 8.3), (0, 8.8)]
def finial(s): return move(rot(lathe('f', [(r, h) for r, h in fin], 24), -90 * s, 'X'), (0, s * (HL - .4), 0))
part(join('hin', [leaf(-36, -1.6), knk(4.2, -HL, -23.1), knk(4.2, -7.6, 7.6), knk(4.2, 23.1, HL), knk(2.0, -HL, HL, 'y', .3), finial(1), finial(-1)]), 'lidHinge', 'brass', 'hinge', 'Lid hinge — cast brass, loose pin', inst=[I((HX, y, HZ)) for y in HY], sharp=32)
part(join('hil', [leaf(1.6, 15.0), knk(4.2, -22.9, -7.8), knk(4.2, 7.8, 22.9)]), 'lidHingeLeaf', 'brass', 'lid', 'Lid hinge, upper leaf', inst=[I((HX, y, HZ)) for y in HY], sharp=32)
# the front lid folds over on a continuous hinge: knuckles in turn from either side, a leaf on both edges
FY, FZ, KN = 397.0, 1008.5, np.arange(-781, 780, 24.0); pin = lathe('p', rprof([(0, -780.6), (1.7, -780.6), (1.7, 786), (0, 786)], .3), 10, 'x')
fh = lambda k: [lathe('k', rprof([(0, a), (4.4, a), (4.4, a + 23.4), (0, a + 23.4)], .8), 14, 'x') for a in KN[k::2]]
part(join('ph', [*fh(0), pin, box('l', (1566, 1.4, 9.4), (2.5, .9, -7.3), .3)]), 'lidPianoHinge', 'brass', 'lid', 'Front-lid hinge', grain='x', inst=[I((0, FY, FZ))])
part(join('pf', [*fh(1), box('l', (1566, 1.4, 9.4), (2.5, -.9, -7.3), .3)]), 'lidFlapHinge', 'brass', 'lidFlap', '', grain='x', inst=[I((0, FY, FZ))])
# prop: pivots on a bracket inside the rim. Raised it meets the lid squarely in a cup; its pin is tilted so that it folds down along the bent side and lies level
q24 = [i for i in range(len(p24)) if p24[i][0] > 0]; kp = min(q24, key=lambda i: abs(p24[i][1] - 700)); tg = p24[kp + 1] - p24[kp - 1]; tg = Vector((*tg, 0)).normalized(); wn_ = Vector((-tg.y, tg.x, 0)); face = Vector((*p24[kp], 0))      # wall point, along the wall, away from the wall
PF = face + wn_ * 23 + Vector((0, 0, 945)); up_ = Vector((-math.sin(OPEN), 0, math.cos(OPEN))); st_ = Vector((-math.sin(math.radians(34)), math.cos(math.radians(34)), 0)); pa = up_.cross(st_).normalized(); swing = math.acos(up_.dot(st_))
rx, rz = PF.x - HX, PF.z - HZ; reach = (LB - HZ) + rx * math.sin(OPEN) - rz * math.cos(OPEN); CUPX = HX + rx * math.cos(OPEN) + rz * math.sin(OPEN); TIP = 8.5; ARM = reach - 2.6 - TIP       # pivot to lid, cup on the closed lid, radius of the ferrule's nose, pivot to its centre
def ring_(w, z): return np.array([(x, y, z) for x, y in rrect(-w, -8, w, 8, min(4, w * .9), 4)])
pr = loft('prop', [*[ring_(max(15 * math.cos(a), .8), -15 * math.sin(a)) for a in np.linspace(math.pi / 2, 0, 9)], *[ring_(w, z) for z, w in ((60, 14.2), (500, 11.5), (ARM - 30, 9.2), (ARM - 14, 8.6))]])
part(pr, 'lidProp', 'lacquer', 'prop', 'Lid prop', grain='z')
part(lathe('pt', [*rprof([(0, ARM - 34), (10.8, ARM - 34), (11.2, ARM - 31), (11.2, ARM - 14), (9.4, ARM - 11), (8.9, ARM - 2)], .8), *[(TIP * math.cos(a), ARM + TIP * math.sin(a)) for a in np.linspace(.12, math.pi / 2, 9)]], 32), 'lidPropTip', 'brass', 'prop', 'Prop ferrule', grain='z')
part(join('pc', [extrude('a', rrect(-27, -13, 27, 13, 12.9), 2.9, .5, 2, 'xy', -1.15), lathe('b', rprof([(9.8, -2.2), (13.4, -2.2), (13.4, -9.4), (12.2, -10.6), (10.9, -10.6), (9.8, -9.0), (9.8, -2.2)], .8), 32)]), 'lidPropCup', 'brass', 'lid', 'Prop cup', inst=[I((CUPX, PF.y, LB))], sharp=32)
def bracket_():
    u, v = tg, Vector((0, 0, 1)); s = 23 / -pa.dot(wn_) if pa.dot(wn_) < 0 else 23 / pa.dot(wn_); inn = pa if pa.dot(wn_) > 0 else -pa; root = PF - inn * s; end = PF - inn * 8.3; rings = []      # inn: the pin's axis, pointing into the case
    for t in np.linspace(0, 1, 12):
        c = root.lerp(end, t); m_ = (wn_ * (1 - t) + inn * t).normalized(); a = m_.cross(v).normalized(); b = a.cross(m_); r = 14.0 + 7 * (1 - t) ** 4; rings.append(np.array([tuple(c + (a * math.cos(q) + b * math.sin(q)) * r) for q in np.linspace(0, 2 * math.pi, 36, endpoint=False)]))
    Mp = Matrix((( *u, 0), (*v, 0), (*wn_, 0), (0, 0, 0, 1))).transposed(); Mp.translation = root + wn_ * 1.1; pl = xform(extrude('a', rrect(-27, -24, 27, 21, 5), 4.4, .8, 3, 'xy'), Mp)
    Mb = inn.to_track_quat('Z', 'Y').to_matrix().to_4x4(); Mb.translation = PF; bolt = boolean(lathe('b', [(0, -14), (4.6, -14), (4.6, 8.3), *rprof([(10.4, 8.3), (10.4, 10.2), (8.6, 13.0), (0, 13.6)], 1.6, 4)], 36), [box('c', (30, 2.0, 5), (0, 0, 14.0))])
    return join('pf', [loft('h', rings), pl, xform(bolt, Mb)]), Mp
o, PM = bracket_(); part(o, 'lidPropFoot', 'brass', 'propFoot', 'Prop bracket', sharp=34)
p12 = p10 + (p24 - p10) * 22 / 34; mid = lambda y, sd: min((p for p in p12 if p[0] * sd > 0), key=lambda p: abs(p[1] - y)); BUMP = [mid(y, 1) for y in (330, 540, 1048, 1920)] + [min(p12, key=lambda p: abs(p[0] + 300) + (p[1] < 2400) * 1e4)]
part(lathe('bump', rprof([(0, -1), (6.6, -1), (6.6, .7), (5.4, 1.46), (0, 1.46)], .35), 24), 'lidBumper', 'rubber', 'rim', 'Lid bumper', inst=[I((*p, 986)) for p in BUMP])
RIG = dict(hinge=[HX, HZ], open=38, under=LB - HZ, foot=list(PF), up=list(up_), stow=list(st_), arm=ARM, tip=TIP, flap=[FY, FZ], desk=dict(pin=list(DK), leg=list(LP), fold=LEAN + LA))

# legs ------------------------------------------------------------------------------------------------
def leg():
    def sect(w, fl):    # square section with 3 flutes a side
        m = 60; q = []
        for s in range(4):
            a = s * math.pi / 2; c, sn = math.cos(a), math.sin(a)
            for i in range(m):
                t = -1 + 2 * i / m; d = 0
                for f0 in (-.5, 0, .5):
                    e = (t - f0) / .17
                    if abs(e) < 1: d = max(d, math.sqrt(1 - e * e))
                cr = max(0, abs(t) - .9) / .1; d2 = (1 - math.sqrt(max(0, 1 - cr * cr))) * .1
                px, py = (1 - d * fl * .085 - d2) * w, t * w; q.append((px * c - py * sn, px * sn + py * c))
        return np.array(q)
    st = [(0, 74, 0), (3, 78, 0), (22, 78, 0), (26, 75, 0), (30, 66, 0), (40, 62, 0), (46, 62, 0), (50, 68, 0), (56, 70, 0), (62, 68, 0), (68, 60, 0), (84, 59, 0), (92, 59, .0), (100, 58.6, .7), (108, 58.2, 1), (240, 51.5, 1), (396, 43.8, 1), (404, 43.3, .7), (412, 43, 0), (424, 42.6, 0), (428, 46, 0), (434, 48.5, 0), (440, 46, 0), (444, 41, 0), (468, 39, 0), (472, 36, 0)]
    return loft('leg', [np.c_[sect(w, f), np.full(240, -z)] for z, w, f in st])
LEGS = [(-640, 128), (640, 128), (-352, 2330)]
part(leg(), 'leg', 'lacquer', 'leg', 'Leg — solid beech', grain='z', inst=[I((x, y, 621.5)) for x, y in LEGS], sharp=32)
part(extrude('lp', [rrect(-92, -92, 92, 92, 14)], 7, 1, 2, 'xy', 3.5), 'legPlate', 'iron', 'leg', 'Leg plate', inst=[I((x, y, 620)) for x, y in LEGS])
wh = lathe('w', rprof([(9, -8), (38, -8), (41, -10), (49, -9), (51, -5), (51, 5), (49, 9), (41, 10), (38, 8), (30, 5), (14, 5), (12, 9), (9, 9)], 1.4), 48, 'x')
def cas():
    fork = extrude('fk', [(-16, 0), (-20, 42), (-26, 58), (-22, 66), (22, 66), (26, 58), (20, 42), (16, 0), *arc(0, 0, 16, 0, -180, 12)[1:-1]], 13, 2.5, 3, 'yz')
    top = lathe('tp', rprof([(0, 60), (30, 60), (34, 64), (34, 72), (24, 78), (18, 84), (18, 99), (0, 99)], 2), 32)
    ax = lathe('ax', rprof([(0, -31), (6, -31), (8, -29), (8, 29), (6, 31), (0, 31)], 1), 20, 'x'); br = extrude('br', [(18, 8), (40, 20), (62, 26), (64, 32), (38, 30), (18, 24)], 9, 1.8, 2, 'yz')
    return join('cas', [fork, top, ax, br])
part(cas(), 'caster', 'brass', 'caster', 'Brass caster', inst=[I((x, y, 51), qz(a)) for (x, y), a in zip(LEGS, (25, -30, 160))], sharp=32)
part(wh, 'casterWheel', 'brass', 'caster', 'Double wheel', inst=[I(Vector((x, y, 51)) + qz(a) @ Vector((sx * 18, 0, 0)), qz(a)) for (x, y), a in zip(LEGS, (25, -30, 160)) for sx in (-1, 1)], sharp=32)

# lyre ------------------------------------------------------------------------------------------------
LY = 232
part(box('lt', (330, 128, 30.4), (0, LY, 610.2), 5, 3), 'lyreTop', 'lacquer', 'lyre', 'Lyre top block', grain='x')
def lyre_arm(sx):
    c = np.vstack([bez((62, 595), (70, 560), (150, 520), (150, 430), 40), bez((150, 430), (150, 330), (72, 300), (76, 214), 40)[1:]]); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]
    w = np.interp(np.linspace(0, 1, len(c)), [0, .15, .5, .85, 1], [21, 15, 21, 15, 24])[:, None]; a, b = c + N * w, c - N * w
    pts = [(sx * p[0], p[1]) for p in np.vstack([a, b[::-1]])]; return extrude('la', pts, 42, 10, 5, 'xz', -LY)
part(join('ly', [lyre_arm(1), lyre_arm(-1)]), 'lyreArms', 'lacquer', 'lyre', 'Lyre', grain='z', sharp=30)
part(join('lb', [box('a', (304, 116, 74), (0, LY, 176), 9, 4), box('b', (322, 128, 12), (0, LY, 219), 4, 3)]), 'lyreBox', 'lacquer', 'lyre', 'Pedal box', grain='x')
part(lathe('lr', rprof([(0, 218), (6.5, 218), (6.5, 226), (4, 230), (4, 584), (6.5, 588), (6.5, 598), (0, 598)], 1), 18), 'pedalRod', 'brass', 'lyre', 'Pedal rod', inst=[I((x, LY, 0)) for x in (-26, 0, 26)])
ped = [(0, 0), *[tuple(p) for p in bez((40, 1), (90, 0), (120, -20), (150, -22), 10)], (208, -21)]
def pedal():
    xs = np.linspace(0, 1, 40); rings = []
    for t in xs:
        y = 60 - 250 * t; z = 152 - 34 * ss(.25, .62, t) + 3 * math.sin(t * math.pi) - 4 * ss(.9, 1, t); w = 9 + 10 * ss(.35, .75, t); h = 5.5 - 1.5 * ss(.3, .7, t); k = math.sqrt(max(0, 1 - max(0, (t - .925) / .075) ** 2)); w = max(w * k, .6); h = max(h * (.35 + .65 * k), .6)
        rings.append(np.array([(a, y, z + b + 2.0 * (1 - (a / max(w, .1)) ** 2) * ss(.35, .75, t)) for a, b in [(w * math.copysign(abs(math.cos(u)) ** .6, math.cos(u)), h * math.copysign(abs(math.sin(u)) ** .6, math.sin(u))) for u in np.linspace(0, 2 * math.pi, 24, endpoint=False)]]))
    return loft('ped', rings)
part(pedal(), 'pedal', 'brass', 'pedal', 'Pedal — una corda · sostenuto · sustain', inst=[I((x, LY, 0), k=i) for i, x in enumerate((-72, 0, 72))], sharp=50)
part(extrude('pc', rrect(-21, 122, 21, 166, 7), 3, .8, 2, 'xz', -(LY - 59)), 'pedalCollar', 'brass', 'lyre', 'Pedal escutcheon', inst=[I((x, 0, 0)) for x in (-72, 0, 72)])
bA, bB = Vector((0, LY + 40, 196)), Vector((0, LY + 298, 626)); dv = bB - bA; bt = lambda x: bA + Vector((x, 0, 0)) + (dv + Vector((x * .5, 0, 0))).normalized() * dv.length
part(lathe('lbr', rprof([(0, 0), (9, 0), (9, 14), (6, 20), (6, dv.length - 20), (9, dv.length - 14), (9, dv.length), (0, dv.length)], 2), 18), 'lyreBrace', 'brass', 'lyre', 'Lyre brace', inst=[I(bA + Vector((x, 0, 0)), qdir(dv + Vector((x * .5, 0, 0)))) for x in (-105, 105)])
part(lathe('bs', rprof([(0, 1), (24, 1), (24, -2.4), (22, -4), (13.5, -5), (11.5, -13), (0, -13)], 1.6), 32), 'braceSocket', 'brass', 'lyre', 'Brace socket', inst=[I((bt(x).x, bt(x).y, 625)) for x in (-105, 105)])

# ===================================================================================================== BELLY
# soundboard with real crown, grid-cut so it can curve
sbp = np.array(L['outline']['26']); sbp = sbp[sbp[:, 1] > 625]; fl_ = [(sbp[0][0], 613), *[(x, 613) for x in np.linspace(sbp[0][0], 346, 24)[1:]], *[(x, y) for x, y in zip(np.linspace(346, 374, 6)[1:], np.linspace(613, 538, 6)[1:])], *[(x, 538) for x in np.linspace(374, sbp[-1][0], 10)[1:]]]; k_ = sbp[::2]
sbp = np.vstack([k_, fl_[::-1]]) if abs(k_[-1][0] - fl_[-1][0]) < abs(k_[0][0] - fl_[-1][0]) else np.vstack([k_, fl_])
o = extrude('sb', [tuple(p) for p in sbp], 8.6, .6, 1, 'xy', L['SB_TOP'] - 4.3); bm = bmesh.new(); bm.from_mesh(o.data)
for k in range(-760, 780, 70): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(k, 0, 0), plane_no=(1, 0, 0))
for k in range(440, 2680, 70): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, k, 0), plane_no=(0, 1, 0))
from mathutils.kdtree import KDTree
kd = KDTree(len(sbp)); [kd.insert((p[0], p[1], 0), i) for i, p in enumerate(sbp)]; kd.balance()
def crown(x, y): return 7.5 * ss(0, 420, kd.find((x, y, 0))[2])
for v in bm.verts: v.co.z += crown(v.co.x, v.co.y)
bm.to_mesh(o.data); bm.free()
part(o, 'soundboard', 'spruce', 'soundboard', 'Soundboard — Bavarian spruce, 8.6 mm', uvrot=math.radians(-52), sharp=50)
# ribs run across the grain
ga = math.radians(52); gd = np.array([math.cos(ga + math.pi / 2), math.sin(ga + math.pi / 2)]); perp = np.array([math.cos(ga), math.sin(ga)])
rb = []
from mathutils.geometry import intersect_line_line_2d
c0 = np.array([-150.0, 1500.0])
ring = [Vector(p) for p in np.array(L['outline']['74'])[::3] if p[1] > 762]; ring = ring + [Vector((ring[-1].x, 762)), Vector((ring[0].x, 762))]
for i, s in enumerate(np.linspace(-1010, 1010, 17)):
    a, b = c0 + gd * s - perp * 3000, c0 + gd * s + perp * 3000; hits = []
    for p, q in zip(ring, ring[1:] + ring[:1]):
        h = intersect_line_line_2d(Vector(a), Vector(b), p, q)
        if h: hits.append(np.dot(np.array(h) - c0, perp))
    if len(hits) < 2: continue
    t0, t1 = min(hits), max(hits); 
    if t1 - t0 < 120: continue
    P = [c0 + gd * s + perp * t for t in np.linspace(t0, t1, 24)]; rings = []
    for j, p in enumerate(P):
        e = min(j, 23 - j) / 23; h = 9 + 15 * ss(0, .16, e); zt = L['SB_TOP'] - 8.7 + crown(*p); q = [(-12, -h), (12, -h), (12.5, 0), (-12.5, 0)]
        rings.append(np.array([(*(p + gd * a_), zt + b_) for a_, b_ in q]))
    rb.append(loft(f'r{i}', rings))
part(join('ribs', rb), 'ribs', 'spruce', 'ribs', 'Ribs — sugar pine', uvrot=math.radians(38))
def bridge(nm, line, z0, z1, w, label):
    k = 3 if len(line) > 40 else 2; c = crom(line[::k] + ([] if (len(line) - 1) % k == 0 else [line[-1]]), 6); P = np.array(c); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]; m = len(P); s = np.linspace(0, 1, m)
    ends = np.array([ss(0, .035, min(t, 1 - t)) for t in s]); body, capl = [], []
    for p, n, e in zip(P, N, ends):
        zb = z0 + crown(*p); zt = zb + (z1 - 9 - zb) * (.35 + .65 * e); ww = w / 2
        body.append(np.array([(*(p + n * a), b) for a, b in ((-ww, zb), (ww, zb), (ww, zt), (-ww, zt))])); 
        r = 3.2; z2 = zt + 9; capl.append(np.array([(*(p + n * a), b) for a, b in ((-ww, zt), (ww, zt), (ww, z2 - r), (ww - r * .3, z2 - r * .3), (ww - r, z2), (-ww + r, z2), (-ww + r * .3, z2 - r * .3), (-ww, z2 - r))]))
    part(loft('b', body), nm, 'mapleLam', 'bridge', label); part(loft('c', capl), nm + 'Cap', 'mapleDark', 'bridge', '')
bridge('bridgeTreble', L['bridgeT'], L['SB_TOP'], ZS + 4.2, 34, 'Long bridge — vertically laminated maple')
bridge('bridgeBass', L['bridgeB'], L['SB_TOP'], ZS + 35.2, 34, 'Bass bridge')
# frame beams below
CX = np.array([-250.0, 1180.0]); bms = []
s0 = np.array([-120, 500.0])
for tgt, w in (((-770, 1500), 78), ((-560, 2600), 82), ((-60, 2500), 82), ((250, 1620), 82), ((560, 1000), 82)):
    d = np.array(tgt) - s0; d /= np.linalg.norm(d); n = np.array([-d[1], d[0]]); ln = 1e9; u0 = (752 - s0[1]) / d[1]
    for off in (-w / 2, w / 2):
        a_ = s0 + n * off
        for p, q in zip(ring, ring[1:] + ring[:1]):
            h = intersect_line_line_2d(Vector(a_ + d * (u0 + 90)), Vector(a_ + d * 4000), p, q)
            if h: ln = min(ln, np.dot(np.array(h) - a_, d))
    bms.append(loft('bm', [np.array([(*(s0 + d * u + n * a), z) for a, z in rrect(-w / 2, 682, w / 2, 782, 9, 3)]) for u in (u0, ln + 6)]))
bms.append(box('tb', (300, 250, 62), (-352, 2330, 653), 8))
part(join('beams', bms), 'beams', 'spruce', 'beams', 'Frame beams — radial spruce', grain='y')
BR = [(-703, 612), (346, 612), (374, 537), (703, 537)]                 # front edge of the soundboard: clear of the dampers, and of the hammers in the top treble
part(join('cb', [box('a', (1406, 56, 146), (0, 732, 749), 5, 3), extrude('b', [*BR, (703, 712), (-703, 712)], 26, 3, 2, 'xy', 808)]), 'crossBlock', 'mapleLam', 'beams', 'Belly rail', grain='x')
part(box('pb', (1498, 238, 26), (0, 325, 834), 2), 'pinblock', 'mapleLam', 'pinblock', 'Pin-block — 23 cross-laminated maple plies', grain='x')

# plate ------------------------------------------------------------------------------------------------
z = np.load(f'{ROOT}/.cache/geo/plate.npz'); me = bpy.data.meshes.new('pl'); V, T3 = z['v'].astype(np.float32), z['t'].astype(np.int32)
me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(T3.size); me.loops.foreach_set('vertex_index', T3.ravel()); me.polygons.add(len(T3)); me.polygons.foreach_set('loop_start', np.arange(0, T3.size, 3, dtype=np.int32)); me.update(calc_edges=True); me.validate()
o = bpy.data.objects.new('pl', me); bpy.context.scene.collection.objects.link(o)
m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 5; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = .34; m.use_collapse_triangulate = True; o = apply_mods(o); print('plate tris', len(o.data.polygons))
# flip if marching cubes orientation is inward
bm = bmesh.new(); bm.from_mesh(o.data); vol = bm.calc_volume(signed=True)
if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(o.data)
bm.free()
part(o, 'plate', 'gold', 'plate', 'Cast-iron plate — 20 tonnes of string tension', sharp=180, wn=False)
def cast(tx, size, pos, ang=0, font='Cinzel.ttf', sp=1.1, ex=3.0): t = text('t', tx, FONT + font, size, ex, .7, spacing=sp); rot(t, ang, 'Z'); return move(t, (*pos, WEB + ex * .3))
letters = [cast('OPUS 56', 92, (26, 1292), 75.6, sp=1.08), cast('No. 560 056', 19, (560, 250), 0, 'BodoniModa.ttf'), cast('CONCERT GRAND', 17, (-520, 2330 + 130), 0, 'BodoniModa.ttf', 1.3, 2.2)]
part(join('lt', letters), 'plateLetters', 'gold', 'plate', '', sharp=35)
ag = join('ag', [lathe('a', rprof([(0, -6), (4.2, -6), (4.2, 0), (5.2, 0), (5.2, 3.4), (3.6, 4.6), (3.6, 6)], .5), 14), extrude('b', [(-5, 5), (-5.4, 9), (-4.6, 15.5), (-2.6, 17.6), (2.6, 17.6), (4.6, 15.5), (5.4, 9), (5, 5)], 6.4, 1.2, 2, 'xz')])
S_ = L['strings']; byn = {n: [s for s in S_ if s['n'] == n] for n in range(1, 89)}; mean = lambda n, k: np.mean([s[k] for s in byn[n]], 0)
ia = []
for n in range(1, 54): p = mean(n, 'f'); sc = [1.0, .82, 1.0][len(byn[n]) - 1]; ia.append(I((p[0], p[1], p[2] - 9.4), qz(-math.degrees(ANG[n - 1])), (1.02 if len(byn[n]) < 3 else 1.22, 1, 1), n))
part(ag, 'agraffe', 'brass', 'agraffe', 'Agraffe', inst=ia, sharp=32)

# pins -------------------------------------------------------------------------------------------------
def tpin():
    def sq(w, c, z):    # rounded square: c = 1 circle ... 0.2 crisp corners
        q = []
        for i in range(28):
            a = 2 * math.pi * i / 28; n = 2 + (1 - c) * 9; k = (abs(math.cos(a)) ** n + abs(math.sin(a)) ** n) ** (-1 / n); q.append((w * k * math.cos(a), w * k * math.sin(a), z))
        return np.array(q)
    b = lathe('b', [(0, -34), (2.7, -33.6), (3.3, -32.2), (3.5, -30.5), (3.5, 4.2), (3.38, 4.7), (3.38, 14.6), (3.5, 15.0), (3.5, 16.6)], 28)
    h = loft('s', [sq(3.5, 1, 16.6), sq(3.42, .9, 17.2), sq(3.02, .5, 18.6), sq(2.78, .34, 20.4), sq(2.52, .3, 29.6), sq(2.44, .32, 30.4), sq(2.24, .42, 31.0), sq(1.9, .6, 31.3), sq(1.1, .9, 31.42), sq(.05, 1, 31.45)]); return join('tp', [b, h])
part(weld(tpin(), 2e-3), 'tuningPin', 'steelBlue', 'tuningPin', 'Tuning pin — blued, cut thread, 7.0 mm', grain='z', inst=[I((s['pin'][0], s['pin'][1], WEB), qx(-4) @ qz(R() * 360), n=s['n'], j=s['j']) for s in S_], sharp=30)
part(lathe('bu', rprof([(3.5, -4), (6.2, -4), (6.2, 1.2), (5.4, 1.9), (3.6, 1.9)], .5), 28), 'pinBushing', 'maple', 'tuningPin', 'Pin bushing', inst=[I((s['pin'][0], s['pin'][1], WEB), n=s['n']) for s in S_])
part(lathe('hp', rprof([(0, -16), (2.2, -16), (2.2, 10.5), (1.6, 11.6), (0, 11.8)], .4), 12), 'hitchPin', 'steel', 'hitchPin', 'Hitch pin', grain='z', inst=[I((*s['hitch'][:2], WEB), Quaternion((Vector((s['hitch'][1] - s['b2'][1], -(s['hitch'][0] - s['b2'][0]), 0))).normalized(), math.radians(-14)), n=s['n'], j=s['j']) for s in S_])
part(lathe('bp', rprof([(0, -14), (.95, -14), (.95, 5.2), (0, 5.8)], .3), 8), 'bridgePin', 'copperDark', 'bridgePin', 'Bridge pin', grain='z', inst=[I((s[k][0] + sd * (s['r'] + .75), s[k][1], s[k][2] - s['r'] - 1.0), Quaternion((0, 1, 0), math.radians(-sd * 16)), n=s['n']) for s in S_ for k, sd in (('b1', 1), ('b2', -1))])
pb = screw('pb', 13, 7.5, 4.6, 46, 'cheese', 2.2); part(pb, 'plateBolt', 'steel', 'plateBolt', 'Plate bolt', grain='z', inst=[I((x, y, z - .4 if k != 'perimeter' else WEB + 5.6), qz(R() * 180)) for x, y, z, k in PJ['bolts']], sharp=32)
part(lathe('rs', rprof([(4.8, 0), (15.6, 0), (15.6, 1.1), (14.6, 1.7), (4.8, 1.7)], .4), 28), 'boltWasher', 'brass', 'plateBolt', 'Washer', inst=[I((x, y, (z if k != 'perimeter' else WEB + 6) - 1.75)) for x, y, z, k in PJ['bolts']])
def strip(P, w, h, z): 
    P = np.array(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]; return loft('st', [np.array([(*(p + n * a), z + b) for a, b in rrect(-w / 2, 0, w / 2, h, min(h * .45, 1.6), 3)]) for p, n in zip(P, N)])
fl = []
for lo_, hi_ in L['SECTIONS']:
    F = np.array([mean(n, 'f')[:2] for n in range(lo_, hi_ + 1)]); D = np.array([[math.sin(ANG[n - 1]), math.cos(ANG[n - 1])] for n in range(lo_, hi_ + 1)]); fl.append(strip(F - D * 24, 22, 6.0 if lo_ > 1 else 12.5, WEB - .3))
part(join('uf', fl), 'understringFelt', 'feltRed', 'felt', 'Understring felt', grain='x')
hf = [strip(np.array([mean(n, 'b2')[:2] * .42 + mean(n, 'hitch')[:2] * .58 for n in range(a, b + 1)]), 15, zf, WEB - .3) for a, b, zf in ((1, 20, 20), (21, 37, 7.8), (38, 53, 7.8), (54, 70, 7.6), (71, 88, 7.4))]
part(join('hf', hf), 'hitchFelt', 'feltRed', 'felt', 'Backscale felt', grain='x')

# ===================================================================================================== KEYS  (pivot = balance pin)
PK = np.array([0, 280.0, KB + 42]); H = lambda h: KB + h
def kx(n, y): return WX[n - 1] + (AX[n - 1] - WX[n - 1]) * ss(150, 340, y)
def pocket(n):
    c = WX[n - 1]; l, r = c - 11.3, c + 11.3
    if n > 1 and BLK[n - 2]: l = WX[n - 2] + 5.6 + 1.35
    if n < 88 and BLK[n]: r = WX[n] - 5.6 - 1.35
    return l, r
types, tinst = {}, {}
for n in range(1, 89):
    if BLK[n - 1]: continue
    l, r = pocket(n); k = (round(l - WX[n - 1], 1), round(r - WX[n - 1], 1)); types.setdefault(k, []).append(n)
for i, (k, ns) in enumerate(types.items()):
    l, r = k; pts = arc(-11.3 + 1.6, 1.6, 1.6, 180, 270, 4) + arc(11.3 - 1.6, 1.6, 1.6, 270, 360, 4)
    if r < 11: pts += [(11.3, 49.2), (r, 49.2 + .8)] 
    pts += [(r, 151.0), (l, 151.0)]
    if l > -11: pts += [(l, 50.0), (-11.3, 49.2)]
    a = extrude('wt', pts, 2.5, .7, 3, 'xy', 1.25); b = box('wf', (22.4, 1.7, 19.5), (0, 2.5, -9.6), .5)
    o = join('wk', [a, b]); move(o, (0, -PK[1], H(61.7) - PK[2])); part(o, f'whiteTop{i}', 'ivory', 'keys', 'Natural key — mineral ivory', sharp=30, inst=[I((WX[n - 1], PK[1], PK[2]), n=n) for n in ns])
def blackkey():
    V = [(-5.6, 49.5, 61.4), (5.6, 49.5, 61.4), (5.6, 149, 61.4), (-5.6, 149, 61.4), (-4.55, 54.6, 76.2), (4.55, 54.6, 76.2), (4.7, 149, 75.6), (-4.7, 149, 75.6)]
    o = new_mesh('bk', V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); o = bevel(o, 1.35, 4, 30); return move(o, (0, -PK[1], KB - PK[2]))
part(blackkey(), 'blackTop', 'ebony', 'keys', 'Sharp — African blackwood', sharp=45, inst=[I((WX[n - 1], PK[1], PK[2]), n=n) for n in range(1, 89) if BLK[n - 1]])
KW = {}
for n in range(1, 89):
    if BLK[n - 1]: l0, r0, y0 = WX[n - 1] - 5.3, WX[n - 1] + 5.3, 50.5; L_, R_ = [(l0, y0), (l0, 160)], [(r0, y0), (r0, 160)]
    else:
        l0, r0 = pocket(n); w = WX[n - 1]; L_ = [(w - 11.0, 4), (w - 11.0, 48.6), (l0 + .2, 50.4), (l0 + .2, 160)]; R_ = [(w + 11.0, 4), (w + 11.0, 48.6), (r0 - .2, 50.4), (r0 - .2, 160)]
    wl, wr = L_[-1][0] - kx(n, 160), R_[-1][0] - kx(n, 160); KW[n] = (wl, wr)
    for y in (200, 240, 280, 320, 350, 555):
        t = ss(160, 340, y); L_.append((kx(n, y) + wl * (1 - t) - 6.1 * t, y)); R_.append((kx(n, y) + wr * (1 - t) + 6.1 * t, y))
    o = extrude('ks', R_ + L_[::-1], 22, .5, 1, 'xy', H(50.6)); move(o, (0, -PK[1], -PK[2])); part(o, f'keyStick{n:02d}', 'spruceKey', 'keys', 'Key stick — Bavarian spruce' if n == 1 else '', inst=[I(PK, n=n)], sharp=40)
keyI = lambda f=None: [I((AX[n - 1], PK[1], PK[2]), n=n) for n in range(1, 89) if (f is None or f(n))]
rel = lambda o: move(o, (0, -PK[1], KB - PK[2]))
part(rel(box('btn', (11, 44, 5), (0, 280, 64), .7)), 'keyButton', 'maple', 'keys', 'Key button', inst=[I((kx(n, 280), PK[1], PK[2]), n=n) for n in range(1, 89)])
part(rel(lathe('cap', rprof([(1.9, 54), (1.9, 66), (4.8, 66), (5, 67), (5, 78.6), (4.4, 80.6), (2.4, 81.6), (0, 81.9)], .5), 20, center=(0, 412, 0))), 'capstan', 'brass', 'capstan', 'Capstan screw', inst=keyI())
bc = lambda o: rel(rot(o, -11, 'X', (0, 513, 88)))
part(bc(box('bcw', (10.4, 7, 24), (0, 517.4, 89), 1.4, 3)), 'backcheckWood', 'maple', 'backcheck', 'Backcheck', inst=keyI(), grain='x')
part(bc(extrude('bcf', [(510.4, 78), (510.0, 96), (511.4, 101.6), (515, 103.4), (521.6, 102.6), (521.8, 101.2), (515.4, 101.2), (513.9, 99), (513.9, 78)], 9.8, .5, 2, 'yz')), 'backcheckLeather', 'leather', 'backcheck', 'Backcheck leather', inst=keyI())
part(rel(tube('bcw', [(0, 528, 50), (0, 526.6, 62), (0, 520.5, 71), (0, 515.6, 77), (0, 516.6, 88)], 1.1, 8)), 'backcheckWire', 'steel', 'backcheck', 'Backcheck wire', inst=keyI())
part(rel(box('kef', (12, 22, 3), (0, 543, 63), .9)), 'keyEndFelt', 'feltGreen', 'keys', 'Key-end felt', inst=keyI())
ld = []     # leads fill their hole: centred in the stick at that point and 0.4 mm proud of both cheeks
for n in range(1, 89):
    c = 4 if n < 22 else 3 if n < 46 else 2 if n < 68 else 1
    for i in range(c): y = 214 - i * 19; t = ss(160, 340, y); a, b = KW[n]; ld.append(I((kx(n, y) + (a + b) / 2 * (1 - t), PK[1], PK[2]), None, (((b - a) * (1 - t) + 12.2 * t + .9) / 14.1, 1, 1), n, l=[0, (y - 280) * MM, (H(50.6) - PK[2]) * MM]))
part(lathe('lead', rprof([(0, -7.05), (6.2, -7.05), (6.2, 7.05), (0, 7.05)], .3), 20, 'x'), 'keyLead', 'lead', 'keys', 'Key lead', inst=ld)

# key frame
def rail(nm, prof, mat, grp, label, w=1290, b=1.0, x=0): part(extrude(nm, prof, w, b, 2, 'yz', x), nm, mat, grp, label, grain='x')
rail('kfFront', rrect(6, KB + .3, 92, H(17), 2), 'maple', 'keyframe', 'Key frame')
rail('kfBalance', [(250, KB + .3), (312, KB + .3), (312, H(24)), *arc(281, H(24), 14, 0, 180, 9)[0:], (250, H(24))], 'maple', 'keyframe', 'Balance rail')
rail('kfBack', rrect(468, KB + .3, 552, H(30), 2), 'maple', 'keyframe', 'Back rail')
part(box('kfs', (44, 545, 13), (0, 278, KB + 7), 1.5), 'kfStretcher', 'maple', 'keyframe', 'Key-frame stretcher', inst=[I((x, 0, 0)) for x in (-600, -330, -96, 128, 360, 600)])
part(box('brf', (1286, 62, 8), (0, 510, H(34)), 2.4, 3), 'backRailFelt', 'feltGreen', 'keyframe', 'Back-rail cloth', grain='x')
part(lathe('bpn', rprof([(0, 20), (1.95, 20), (1.95, 74), (1.4, 77), (0, 77.6)], .5), 12, center=(0, 0, KB)), 'balancePin', 'steel', 'keyPins', 'Balance pin', inst=[I((kx(n, 280), 280, 0), n=n) for n in range(1, 89)])
part(lathe('fpn', rprof([(0, 10), (2.1, 10), (2.1, 47), (1.5, 50), (0, 50.6)], .5), 12, center=(0, 0, KB)), 'frontPin', 'steel', 'keyPins', 'Front-rail pin', inst=[I((WX[n - 1], 76 if BLK[n - 1] else 27, 0), None, (1.25, .8, 1), n) for n in range(1, 89)])
part(lathe('pun', rprof([(2.6, 17.5), (11, 17.5), (11, 22.6), (2.6, 22.6)], .9), 22, center=(0, 0, KB)), 'punchingFront', 'feltGreen', 'keyPins', 'Front punching', inst=[I((WX[n - 1], 76 if BLK[n - 1] else 27, 0), n=n) for n in range(1, 89)])
part(lathe('pup', rprof([(2.3, 17.05), (11.4, 17.05), (11.4, 17.5), (2.3, 17.5)], .1), 20, center=(0, 0, KB)), 'punchingPaper', 'paper', 'keyPins', 'Paper washer', inst=[I((WX[n - 1], 76 if BLK[n - 1] else 27, 0), n=n) for n in range(1, 89)])
part(lathe('pub', rprof([(2.2, 38), (6.3, 38), (6.3, 39.4), (2.2, 39.4)], .4), 22, center=(0, 0, KB)), 'punchingBalance', 'feltRed', 'keyPins', 'Balance punching', inst=[I((kx(n, 280), 280, 0), n=n) for n in range(1, 89)])

# ===================================================================================================== ACTION
W, J, C, RP = (472, 98), (388, 96), (380, 147), (430, 115.5)
def at(piv, o): return move(o, (0, -piv[0], -piv[1]))
wI = lambda piv, **k: [I((AX[n - 1], piv[0], H(piv[1])), n=n, **k) for n in range(1, 89)]
wp = [(480, 92.5), *arc(474.5, 98, 7.2, -48, 90, 6), (440, 104.5), (436, 107), (434.8, 114), *arc(430, 115.5, 5, 0, 180, 7), (425.2, 114), (424, 107), (420, 104.2), (396, 103), *arc(388, 96, 6.3, 78, 262, 8), (400, 90.6), (403, 88), (404, 85), (421, 85), (423, 88), (427, 91)]
part(at(W, extrude('wb', wp, 9.2, .7, 2)), 'wippen', 'maple', 'wippen', 'Wippen — hornbeam', inst=wI(W), sharp=32)
part(at(W, extrude('wh', [(404.2, 85.2), (404.4, 82.6), (406, 81.8), (419, 81.8), (420.6, 82.6), (420.8, 85.2)], 8.6, .5, 2)), 'wippenHeel', 'feltRed', 'wippen', 'Wippen heel cloth', inst=wI(W))
part(at(W, extrude('wf', [(462, 88.2), (484, 88.2), (484, 92), (478.5, 99), *arc(472, 98.6, 6, 10, 170, 6), (465, 94)], 4.4, .4, 1)), 'wippenFlange', 'maple', 'rails', 'Wippen flange', inst=wI(W))
jk = [(383.4, 93), *arc(388, 96, 5.6, 215, 330, 6), (393.6, 102), (396.6, 124), (396.0, 127.6), (391.4, 128), (390.2, 125), (387.4, 108), (383, 104.8), (360, 107.2), (354.6, 106), (354, 102.4), (357, 100.8), (376, 98.6)]
part(at(J, extrude('jk', jk, 6.0, .5, 2)), 'jack', 'maple', 'jack', 'Jack', inst=wI(J), sharp=32)
part(at(J, lathe('jb', rprof([(0, -3.2), (3.4, -3.2), (3.4, 4.6), (0, 4.6)], .5), 14, 'y', (0, 384, 0))), 'jackButton', 'feltRed', 'jack', '', inst=[dict(d, l=[0, 0, .0175 + .096]) for d in wI(J)]) 
rl = extrude('rl', [rrect(-46, -5.1, 40, 5.1, 2.4, 4), rrect(-38, -3.4, -29, 3.4, .8, 2)[::-1], rrect(-7, -2.4, 7, 2.4, .8, 2)[::-1]], 6.4, .6, 2, 'xy'); rl = xform(rl, Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))); weld(rl); rot(rl, -12.0, 'X')
part(rl, 'repLever', 'maple', 'repLever', 'Repetition lever', inst=wI(RP), sharp=32)
part(move(rot(box('rlb', (9.0, 17, 1.3), (0, -36, 3.7), .5), -12, 'X'), (0, 0, 0)), 'repLeather', 'leather', 'repLever', 'Lever leather', inst=wI(RP))
sp = [(1.4, 430 - 3, 113)]; sp += [(1.6 + .5 * t / 6, 430 + 3.4 * math.cos(t), 108.5 + 3.4 * math.sin(t)) for t in np.linspace(math.pi * .9, math.pi * 5.1, 30)]; sp += [tuple(p) for p in bez((2.1, 427, 107.5), (2, 416, 106.4), (1.4, 406, 108), (.8, 396, 118.5), 10)]
part(at(RP, tube('sp', sp, .42, 6)), 'repSpring', 'bronze', 'wippen', 'Repetition spring — phosphor bronze', inst=wI(RP))
scr = screw('sc', 3.6, 2.4, 1.6, 13, 'cheese', .8)
part(scr, 'regScrew', 'steel', 'screws', 'Regulating screw', grain='z', sharp=32, inst=[I((AX[n - 1], 350, H(152.4)), qz(R() * 180), n=n) for n in range(1, 89)] + [I((AX[n - 1], 463.4, H(89.5)), qz(R() * 180) if 0 else qz(R() * 180), (.8,) * 3, n) for n in range(1, 89)])
part(at(RP, lathe('rb', rprof([(0, 100.4), (2.9, 100.4), (2.9, 105.35), (.95, 105.35), (.95, 113.5), (1.7, 113.5), (1.7, 115.5), (0, 115.5)], .3), 12, center=(0, 464.5, 0))), 'repButton', 'maple', 'repLever', 'Lever regulating button', inst=wI(RP))
# hammer: one pivot, five materials
at_c = lambda o: o
sh = tube('sh', [(0, y, 0) for y in (20, 30, 60, 100, 126)], [3.5, 3.05, 3, 2.95, 2.9], 14)
bt = extrude('bt', [*arc(0, 0, 5.2, 60, 300, 9), (10, -4.6), (14, -6.8), (21, -6.8), (26, -4.2), (36, -3.0), (36, 3.0), (24, 3.9), (12, 4.6)], 10.2, .6, 2)
bt = boolean(bt, [box('c', (4.7, 22, 20), (0, -3, 0))]); part(join('shk', [sh, bt]), 'hammerShank', 'maple', 'hammer', 'Hammer shank — hornbeam', inst=wI(C), sharp=32)
part(lathe('kn', rprof([(0, -4.9), (4.9, -4.9), (4.9, 4.9), (0, 4.9)], .9), 24, 'x', (0, 17.5, -9.4)), 'knuckle', 'leather', 'hammer', 'Knuckle — buckskin', inst=wI(C))
fsc = lambda n: 1.12 - .44 * ((n - 1) / 87) ** .9
def hamL(n): s = fsc(n); bore = 50 + (8 if n <= 20 else 0); return s, bore
half = [(0, 0), (2.6, -.5), (5.6, -2.2), (8.7, -5.2), (11.3, -9.4), (12.9, -14.4), (13.3, -19.4), (12.6, -25), (10.6, -31), (7.8, -37), (5.6, -41.2)]
hp_ = crom([(x, y) for x, y in half], 5); fo = [(x, y) for x, y in hp_] + [(-x, y) for x, y in hp_[::-1][:-1]]
inner = [(x * .52, -13.4 + (y + 0) * .67) for x, y in hp_]; inn = inner + [(-x, y) for x, y in inner[::-1][:-1]]
hi = lambda extra=0: [I((AX[n - 1], C[0], H(C[1])), n=n, l=[0, .130, hamL(n)[1] * MM], ls=[round(float(1.0 - .13 * (n / 88) + extra), 4), round(hamL(n)[0], 4), round(hamL(n)[0], 4)]) for n in range(1, 89)]
part(extrude('hf', fo, 11.1, 1.3, 4), 'hammerFelt', 'felt', 'hammer', 'Hammer felt — merino wool, 9.1 kg/m', inst=hi(), sharp=50)
part(extrude('hu', inn, 10.75, .5, 2), 'hammerUnderfelt', 'feltBlue', 'hammer', 'Underfelt', inst=hi(), sharp=50)
wS = [I((AX[n - 1], C[0], H(C[1])), None, (1.0 - .13 * (n / 88), 1, 1), n) for n in range(1, 89)]      # mouldings narrow towards the treble with their felts
def mould(b): return extrude('hm', [tuple(p) for p in crom([(130, b - 20), (133.6, b - 32), (135.0, 9), (136.2, 0), (136.0, -10), (134.2, -20), (130.8, -29), (128, -31), (125.4, -28), (124.2, -14), (123.8, 0), (124.8, 9), (126.4, b - 32)], 5, True)], 10.4, .5, 2)
part(mould(50), 'hammerWood', 'walnut', 'hammer', 'Hammer moulding — walnut', grain='z', inst=[d for d in wS if d['n'] > 20], sharp=40); part(mould(58), 'hammerWoodB', 'walnut', 'hammer', '', grain='z', inst=[d for d in wS if d['n'] <= 20], sharp=40)
part(lathe('stp', rprof([(0, -6.4), (.8, -6.4), (.8, 6.4), (0, 6.4)], .3), 8, 'x', (0, 130, 14)), 'hammerStaple', 'steel', 'hammer', 'Felt staple', inst=wI(C))
part(at(C, extrude('hf', [(341.4, 144.0), (370, 144.0), (375, 142.4), *arc(380, 147, 4.9, -100, 100, 8), (371, 151.6), (342, 152.0), (341.4, 151.2)], 4.5, .4, 2)), 'hammerFlangeTongue', 'maple', 'rails', '', inst=wI(C), sharp=32)
part(at(C, extrude('hf', [(340.6, 143.5), (369, 143.5), (369, 152.0), (341.6, 152.5), (340.6, 151.5)], 11.0, .6, 2)), 'hammerFlange', 'maple', 'rails', 'Hammer flange', inst=wI(C), sharp=32)
part(lathe('cp', rprof([(0, -5.3), (.66, -5.3), (.66, 5.3), (0, 5.3)], .15), 8, 'x'), 'centerPin', 'steelBright', 'screws', 'Centre pin — 1.3 mm nickel silver', inst=wI(C) + wI(W) + wI(J) + wI(RP))
part(lathe('cb', rprof([(.7, -5.35), (1.9, -5.35), (1.9, 5.35), (.7, 5.35)], .1), 12, 'x'), 'centerBushing', 'feltRed', 'screws', 'Bushing cloth', inst=wI(C) + wI(W) + wI(J) + wI(RP))
part(lathe('lob', rprof([(0, 113.6), (5.2, 113.6), (5.4, 115), (5.4, 121.4), (3.2, 123.2), (0, 123.2)], .8), 18), 'letOffButton', 'maple', 'rails', 'Let-off button', inst=[I((AX[n - 1], 357.5, KB), n=n) for n in range(1, 89)])
part(lathe('lof', rprof([(0, 112.4), (4.9, 112.4), (4.9, 113.8), (0, 113.8)], .3), 18), 'letOffFelt', 'feltGreen', 'rails', '', inst=[I((AX[n - 1], 357.5, KB), n=n) for n in range(1, 89)])
rail('hammerRail', [(338, H(131)), (373, H(131)), (373, H(140)), (369, H(143.4)), (338, H(143.4))], 'walnutLam', 'rails', 'Hammer rail', 1262)
rail('letOffRail', rrect(350, H(123.4), 366, H(130.6), 1.2, 2), 'walnutLam', 'rails', 'Let-off rail', 1262, .6)
rail('wippenRail', rrect(457, H(70), 487, H(88), 2, 3), 'walnutLam', 'rails', 'Wippen rail', 1262)
part(at(W, box('hc', (8.6, 11, 4), (0, 446, 105.2), 1.4, 3)), 'wippenCushion', 'feltGreen', 'wippen', 'Rest cushion', inst=wI(W))
brk = crom([(296, 14.6), (524, 14.6), (527, 18), (523, 22), (500, 24), (492, 34), (489, 56), (488.4, 69.6)], 5).tolist() + [(455.6, 69.6)] + crom([(454, 62), (447, 53), (434, 50), (418, 53), (404, 64), (393, 86), (384, 112), (378, 126), (374.4, 130.2)], 5).tolist() + [(337, 130.2)] + crom([(335.4, 122), (341, 102), (349, 74), (349, 46), (340, 29), (318, 22.6), (297, 21.4), (293.5, 18)], 5).tolist()
hl = crom([(367, 26), (420, 25.5), (464, 27), (474, 38), (472, 52), (463, 52), (450, 41), (430, 37), (408, 42), (392, 58), (380, 84), (370, 104), (362, 108), (358, 98), (364, 74), (366, 48)], 5, True)
part(extrude('brk', [[(p[0], p[1] + KB) for p in brk], [(p[0], p[1] + KB) for p in hl[::-1]]], 6.4, 1.5, 3), 'bracket', 'castAlu', 'rails', 'Action bracket — cast alloy', inst=[I((x, 0, 0)) for x in (-621, *L['breaks'], 621)], sharp=32)
bs = screw('bs', 6.6, 3.6, 2.7, 26, 'oval', 1.5)
part(bs, 'bracketScrew', 'steelBright', 'screws', 'Bracket screw', grain='z', sharp=32, inst=[I((x, y, H(z)), qz(R() * 180)) for x in (-621, *L['breaks'], 621) for y, z in ((305, 21.8), (514, 22.4))] + [I((x, y, H(z)), qz(R() * 180)) for x in (*L['breaks'],) for y, z in ((355.5, 143.6), (472, 88.2))])

# ===================================================================================================== DAMPERS
DN = range(1, L['LAST_DAMPER'] + 1); D0 = 590.0
dpos, didx = {}, []
for n in DN:
    g = byn[n]; t = [(np.array(s['h']) + (np.array(s['b1']) - np.array(s['h'])) * ((D0 - s['h'][1]) / (s['b1'][1] - s['h'][1]))) for s in g]; c = np.mean(t, 0); u = len(g); off = {1: 6.4, 2: 0, 3: 2.2}[u]; dpos[n] = (c, off)
dl = lambda n: float(np.interp(n, [1, 20, 21, 40, 60, 69], [104, 92, 88, 72, 58, 50]))
part(extrude('dh', [(-50, 0), (50, 0), (50, 7), (47, 12.4), (40, 14), (-40, 14), (-47, 12.4), (-50, 7)], 9.6, 1.0, 3), 'damperHead', 'lacquerSatin', 'damper', 'Damper head', inst=[I((dpos[n][0][0], D0, dpos[n][0][2] + byn[n][0]['r'] + 9), qz(-math.degrees(ANG[n - 1])), (1, dl(n) / 100, 1), n) for n in DN], sharp=32)
part(join('df', [extrude('d', [(a, 0.2), (b, .2), (b, -5.4), (b - 3, -9.6), (a + 3, -9.6), (a, -5.4)], 9.2, 1.0, 3) for a, b in ((-48, -4), (4, 48))]), 'damperFelt', 'felt', 'damper', 'Damper felt', inst=[I((dpos[n][0][0], D0, dpos[n][0][2] + byn[n][0]['r'] + 9), qz(-math.degrees(ANG[n - 1])), (1, dl(n) / 100, 1), n) for n in DN], sharp=50)
part(join('dfr', [extrude('d', [(a, 1.4), (b, 1.4), (b, -.6), (a, -.6)], 10.0, .3, 1) for a, b in ((-48.4, -3.6), (3.6, 48.4))]), 'damperBacking', 'feltRed', 'damper', '', inst=[I((dpos[n][0][0], D0, dpos[n][0][2] + byn[n][0]['r'] + 9), qz(-math.degrees(ANG[n - 1])), (1, dl(n) / 100, 1), n) for n in DN])
part(lathe('dw', rprof([(0, 0), (1.05, 0), (1.05, 1), (0, 1)], .001), 8), 'damperWire', 'steelBright', 'damper', 'Damper wire', inst=[I((dpos[n][0][0] + dpos[n][1] * (1 if n > 0 else 1), D0, H(66)), None, (1, 1, dpos[n][0][2] + 12 - H(66)), n) for n in DN])
part(extrude('dv', [(546, 63.4), (550, 62.8), (600, 60.5), (652, 54), *arc(660, 57, 6, -110, 100, 8), (640, 66), (606, 72), (604, 78), (592, 79), (584, 78), (582, 71), (552, 69.4), (546, 68)], 6.6, .6, 2), 'damperLever', 'maple', 'damperAction', 'Damper under-lever', inst=[I((dpos[n][0][0] + dpos[n][1], 0, KB), n=n) for n in DN], sharp=32)
part(extrude('dvf', [(656, 38), (672, 38), (672, 58), (668, 62), *arc(660, 57, 5, 60, 190, 6)], 7.0, .5, 2), 'damperFlange', 'maple', 'damperAction', '', inst=[I((dpos[n][0][0] + dpos[n][1], 0, KB), n=n) for n in DN], sharp=32)
rail('damperRail', rrect(652, H(12), 690, H(38), 2, 3), 'walnutLam', 'damperAction', 'Damper tray', 1250, 1, 0)
gr = extrude('gr', [rrect(-630, 580, 330, 600, 2, 3), *[circ(dpos[n][0][0] + dpos[n][1], D0, 2.2, 10)[::-1] for n in DN if dpos[n][0][0] < 320]], 13, .5, 1, 'xy', H(168) - 3)
part(gr, 'damperGuide', 'walnutLam', 'damperAction', 'Damper guide rail', grain='x')
part(lathe('db', rprof([(1.1, -2), (2.15, -2), (2.15, 8), (1.1, 8)], .2), 10), 'damperBushing', 'feltRed', 'damperAction', '', inst=[I((dpos[n][0][0] + dpos[n][1], D0, H(168))) for n in DN if dpos[n][0][0] < 320])

# loose screws of the case ------------------------------------------------------------------------------
cs = screw('cs', 5.2, 3.0, 2.2, 24, 'csk', 1.4); sI, lI, fI = [], [], []; west = Quaternion((0, 1, 0), math.radians(-90)); k3 = lambda s: (s, s, s)
for y in HY:
    for dy in (-27, 0, 27): sI.append(I((HX + .48, y + dy, 967), west, k3(.72))); lI.append(I((HX + .48, y + dy, HZ + 9.4), west, k3(.56)))
for dx in (-20, 20): lI.append(I((CUPX + dx, PF.y, LB - 2.62), qx(180), k3(.56)))
for x in np.linspace(-764, 774, 17): lI.append(I((x, FY + .18, FZ - 8.0), qx(90), k3(.36))); fI.append(I((x, FY - .18, FZ - 8.0), qx(-90), k3(.36)))
for a, b in ((-20.5, -17.5), (20.5, -17.5), (-20.5, 14.5), (20.5, 14.5)): sI.append(I(PM @ Vector((a, b, 2.22)), PM.to_quaternion(), k3(.62)))
for (x, y, z_), sx in zip(RUN, (-1, 1)):
    for dy in (-98, 0, 98): sI.append(I((x - sx * 9.02, y + dy, z_), Quaternion((0, 1, 0), math.radians(-90 * sx)), k3(.72)))
for sx in (-1, 1):
    for x, y in ((sx * 640 - 76, 60), (sx * 640 + 76, 60), (sx * 640 - 76, 196), (sx * 640 + 76, 196)): sI.append(I((x, y, 619.6), qx(180)))
for x, y in ((-428, 2262), (-276, 2262), (-428, 2398), (-276, 2398)): sI.append(I((x, y, 619.6), qx(180)))
for x in np.linspace(-672, 672, 24): sI.append(I((x, 188.0, 912.3), None, (.42,) * 3))
for x in (-72, 0, 72):
    for dx, dz in ((-16, 127), (16, 127), (-16, 161), (16, 161)): sI.append(I((x + dx, LY - 60.4, dz), qx(90), (.45,) * 3))
part(cs, 'caseScrew', 'brass', 'caseScrew', 'Countersunk screw — slotted brass', grain='z', inst=sI, sharp=32)
part(screw('ls', 5.2, 3.0, 2.2, 24, 'csk', 1.4), 'lidScrew', 'brass', 'lid', 'Countersunk screw — slotted brass', grain='z', inst=lI, sharp=32); part(screw('fs', 5.2, 3.0, 2.2, 24, 'csk', 1.4), 'flapScrew', 'brass', 'lidFlap', 'Countersunk screw — slotted brass', grain='z', inst=fI, sharp=32)

# ===================================================================================================== BENCH
import bench; bench.build()

# ===================================================================================================== EXPORT
os.makedirs(f'{ROOT}/.cache/geo', exist_ok=True); tot = 0; tri = 0
for nme in list(PARTS):
    o = bpy.data.objects[nme]; o.data.calc_loop_triangles(); t = len(o.data.loop_triangles); tri += t; tot += t * len(INST[nme]); PARTS[nme]['headTris'] = sum(1 for lt in o.data.loop_triangles if lt.polygon_index < PARTS[nme]['headFaces']) if PARTS[nme]['headFaces'] else 0; PARTS[nme]['tris'] = t; PARTS[nme]['n'] = len(INST[nme])
print('UNIQUE TRIS', tri, 'INSTANCED', tot, 'PARTS', len(PARTS), 'INSTANCES', sum(map(len, INST.values())))
for k, v in sorted(PARTS.items(), key=lambda kv: -kv[1]['tris'] * kv[1]['n'])[:22]: print(f"{k:22s} {v['tris']:7d} x {v['n']:4d} = {v['tris'] * v['n']}")
json.dump(dict(parts=PARTS, inst=INST, rig=RIG), open(f'{ROOT}/.cache/geo/piano.json', 'w'), separators=(',', ':'))
bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/.cache/geo/piano.blend', compress=False)
for o in bpy.data.objects: o.select_set(o.name in PARTS)
bpy.ops.export_scene.gltf(filepath=f'{ROOT}/.cache/geo/piano_raw.glb', export_format='GLB', use_selection=True, export_yup=False, export_apply=False, export_materials='NONE', export_animations=False, export_texcoords=True, export_normals=True, export_tangents=False)
