"""
Packs every surface of the film into AVIF layers for WebGL2 texture arrays.     python tools/textures/pack.py [g] [s] [w] [h] [m] [r] [e]
  g  grunge   2048²  g0 R hand prints   G scratches        B dust          (Substance Painter grunge maps, rendered to tiles)
                     g1 R patina clouds G pitted mottling  B polishing swirls
                     g2 R brushed grain G chips and spots  B wiped smears
  s  surfaces 1024²  RG tangent normal, B height: felt suede cast linen leather plaster carpet leaf brushed fibre
  w  woods    2048²  w* albedo, v* normal + roughness: spruce, maple, walnut
  h  hall     1024²  c* albedo, d* normal + roughness: the scanned stones, plaster, gold, pile and cloth
  m  masks           mask 4096² (R convex edges, G occlusion), plate 3072x4096 (R polished edges, G occlusion, B grime)
  p  props    1024²  p* normal + cavity of the scanned furniture: chandelier, chair, console, candelabrum, vase
  o  contact shadow of the piano on the floor (from tools/blender/occlusion.py)
  r  relief   2048²  carved ornament: RG normal, B height, plus occlusion
  e  light           equirectangular HDRIs, encoded (x / M) ^ (1 / 2.6)
"""
import numpy as np, cv2, os, sys, glob
from PIL import Image
K, A, OUT = '.cache/foundry', '.cache/dl/acg', 'public/assets/tex'; os.makedirs(OUT, exist_ok=True); WANT = sys.argv[1:] or list('gswhmrepo'); rng = np.random.default_rng(56)
def rd(p, size=None, gray=False):
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED); assert a is not None, p; a = a.astype(np.float32) / (65535 if a.dtype == np.uint16 else 255)
    if a.ndim == 3: a = a[..., 2::-1] if not gray else a[..., :3].mean(2)
    elif not gray: a = np.repeat(a[..., None], 3, 2)
    return cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA) if size and a.shape[0] != size else a
def lv(a, lo=1, hi=99, g=1.): p, q = np.percentile(a[::4, ::4], [lo, hi]); return np.clip((a - p) / max(q - p, 1e-6), 0, 1) ** g
def save(name, a, q=72):
    a = np.clip(a, 0, 1); a = a[..., None] if a.ndim == 2 else a; a = np.dstack([a, np.zeros_like(a[..., :1])]) if a.shape[2] == 2 else a; im = Image.fromarray((a.squeeze() * 255 + .5).astype(np.uint8)); f = f'{OUT}/{name}.avif'; im.save(f, quality=q, subsampling='4:4:4' if a.shape[2] == 3 else '4:0:0', speed=4); print(f'{name:12s} {im.size} {os.path.getsize(f) / 1024:7.0f} KB', flush=True)
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def wrapblur(a, s): p = int(s * 4) + 2; b = cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_WRAP); return cv2.GaussianBlur(b, (0, 0), s)[p:-p, p:-p]
def h2n(h, k): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k; n = np.dstack([-gx, -gy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True)
def flat(n):                                                                                         # remove slow drift so a tile never reads as a bent sheet
    n = n * 2 - 1; n = n / np.maximum(n[..., 2:], .2); xy = np.dstack([n[..., i] - wrapblur(n[..., i], 60) for i in (0, 1)]); m = np.dstack([xy, np.ones(xy.shape[:2], np.float32)]); return m / np.linalg.norm(m, axis=2, keepdims=True)
G = lambda n: rd(f'{K}/g2k/{n}.png', gray=True)
def island(part, size):                                                                              # the texels one part owns in the atlas
    import json, struct
    b = open('.cache/geo/piano_raw.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]; pr = J['meshes'][next(x['mesh'] for x in J['nodes'] if x['name'] == part)]['primitives'][0]
    def acc(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; c = {'SCALAR': 1, 'VEC2': 2}[a['type']]; return np.frombuffer(B, {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a['componentType']], a['count'] * c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c)
    m = np.zeros((size, size), np.uint8); cv2.fillPoly(m, list(np.round(acc(pr['attributes']['TEXCOORD_1'])[acc(pr['indices']).reshape(-1, 3)] * size).astype(np.int32)), 1); return cv2.dilate(m, np.ones((9, 9), np.uint8)) > 0
if 'g' in WANT:
    fine = np.abs(G('G1_U6') - .502) * 4.2; save('g0', np.dstack([np.maximum(lv(G('G1_U0'), 8, 99.4, .85), .75 * lv(G('G1_U2'), 12, 99.4, .9)), np.maximum(np.clip(fine, 0, 1) * .55, lv(G('G1_U7'), 60, 99.2)), np.maximum(.62 * lv(G('G3_U3'), 6, 99.5, 1.3), lv(G('G3_U0'), 45, 99.6))]), 66)
    save('g1', np.dstack([lv(G('G4_U7'), 1, 99.2), lv(G('G8_U4'), .5, 99.6), lv(G('G2_U3'), 20, 99.7)]), 66); save('g2', np.dstack([lv(G('G6_U1')) * .65 + lv(G('G6_U0')) * .35, np.maximum(lv(G('G5_U2'), 50, 99), .8 * lv(G('G4_U3'), 60, 99.3)), np.maximum(lv(G('G2_U1'), 3, 99.6), .55 * lv(G('G2_U7'), 40, 99.7))]), 66)
if 's' in WANT:
    def surf(i, normal, height=None, k=1., q=80, size=1024):
        n = flat(rd(normal)); n[..., :2] *= k; n /= np.linalg.norm(n, axis=2, keepdims=True); h = lv(rd(height, gray=True), .5, 99.5) if height else None
        if h is None or h.std() < .02: h = lv(n[..., 1] - wrapblur(n[..., 1], 6), 1, 99)
        n = cv2.resize(n, (size, size), interpolation=cv2.INTER_AREA); save(f's{i}', np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, cv2.resize(h.astype(np.float32), (size, size), interpolation=cv2.INTER_AREA)]), q); return n
    M, N = f'{K}/m2k/G', f'{K}/m2kb/G'; std = lambda n: float(n[..., :2].std())
    src = [('felt', M + '1_normal.png', M + '1_color.png'), ('suede', M + '2_normal.png', M + '2_color.png'), ('cast', M + '6_normal.png', None), ('linen', N + '1_normal.png', N + '1_color.png'), ('leather', f'{A}/Leather026/Leather026_2K-JPG_NormalGL.jpg', f'{A}/Leather026/Leather026_2K-JPG_Displacement.jpg'), ('plaster', f'{A}/Plaster006/Plaster006_2K-JPG_NormalGL.jpg', f'{A}/Plaster006/Plaster006_2K-JPG_Displacement.jpg'), ('carpet', f'{A}/Carpet013/Carpet013_2K-JPG_NormalGL.jpg', f'{A}/Carpet013/Carpet013_2K-JPG_Displacement.jpg'), ('leaf', f'{A}/Foil002/Foil002_2K-JPG_NormalGL.jpg', f'{A}/Foil002/Foil002_2K-JPG_Displacement.jpg'), ('brushed', N + '2_normal.png', None), ('fibre', M + '7_normal.png', M + '7_height.png')]
    for i, (nm, n, h) in enumerate(src):
        k = .13 / max(std(flat(rd(n))), 1e-3)                                                          # every layer is stored at the same strength, the shader sets the amount
        if nm == 'cast':                                                                              # sand-cast iron under bronze powder: grains, pits and a slow roll
            z = sum(wrapblur(rng.normal(0, 1, (2048, 2048)).astype(np.float32), s) * w for s, w in ((1.1, 1.0), (2.4, 2.6), (6, 5.), (22, 9.))); p = wrapblur((rng.random((2048, 2048)) > .9994).astype(np.float32), 2.6); z = z / z.std() - np.clip(p / p.max() * 3, 0, 1) * 3.2; h = lv(z, .3, 99.7).astype(np.float32); nn = h2n(h * 1., 3.2); nn = cv2.resize(nn, (1024, 1024), interpolation=cv2.INTER_AREA); nn[..., :2] *= .13 / nn[..., :2].std(); nn /= np.linalg.norm(nn, axis=2, keepdims=True); save(f's{i}', np.dstack([nn[..., 0] * .5 + .5, nn[..., 1] * .5 + .5, cv2.resize(h, (1024, 1024), interpolation=cv2.INTER_AREA)]), 80); continue
        surf(i, n, h, k)
if 'w' in WANT:
    def W(n, k): a = rd(f'{A}/{n}/{n}_2K-JPG_{k}.jpg', gray=k in ('Roughness', 'Displacement')); return a if a.shape[0] == a.shape[1] else np.concatenate([a] * (a.shape[1] // a.shape[0]), 0)      # some scans are 2:1
    def nr(name, n, r): save(name, np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, r]), 78)
    # quarter-sawn spruce: annual rings 1.1 to 2.6 mm apart (tile = 0.5 m), latewood ends abruptly, silk across the grain; fibre and colour drift come from a scan
    S = 2048; y = 0.; e = []; w0 = 6.6
    while y < S: w0 = np.clip(w0 + rng.normal(0, .5), 4.4, 10.5); e.append(y); y += w0
    e = np.array(e) * S / y; wd = np.diff(np.r_[e, S]); dk = rng.uniform(.55, 1, len(e)); x = np.arange(S); off = sum(np.sin(x / S * 2 * np.pi * f + rng.uniform(0, 6)) * a for f, a in ((1, 5.), (2, 3.), (3, 1.6), (7, .5))).astype(np.float32); prof = np.zeros(S, np.float32)
    i = np.searchsorted(e, np.arange(S), 'right') - 1; t = (np.arange(S) - e[i]) / wd[i]; prof = (np.clip((t - .38) / .55, 0, 1) ** 2.0 * np.clip((1 - t) / .10, 0, 1) * dk[i]).astype(np.float32); Y, X = np.meshgrid(np.arange(S, dtype=np.float32), np.arange(S), indexing='ij'); ring = cv2.remap(np.repeat(prof[:, None], S, 1), X.astype(np.float32), (Y + off[None] + wrapblur(rng.normal(0, 1, (S, S)).astype(np.float32), 26) * 34) % S, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); ring *= .72 + .5 * lv(cv2.blur(rng.random((S, S)).astype(np.float32), (301, 1)), 1, 99)
    c = lin(W('Wood095', 'Color')); L = c.mean(2); fib = L / wrapblur(L, 40); silk = lv(cv2.blur(rng.random((S, S)).astype(np.float32), (3, 25)), 88, 99.9) * (wrapblur(rng.random((S, S)).astype(np.float32), 60) > .5); dr = lv(wrapblur(rng.random((S, S)).astype(np.float32), 90)); base = np.array([.700, .505, .300]) * (1 + .10 * (dr[..., None] - .5)); late = np.array([.400, .205, .078]); a = base + (late - base) * (ring[..., None] * .62); a *= np.clip(fib, .8, 1.2)[..., None] ** .9; a += silk[..., None] * .035; save('w0', srgb(np.clip(a, 0, 1)), 74); h = -ring * .8 + fib * .5; n = h2n(h.astype(np.float32), .55); nr('v0', n, np.clip(.62 - ring * .16 + (fib - 1) * .5, 0, 1))
    c = lin(W('Wood094', 'Color')); L = c.mean(2, keepdims=True); c = np.array([.585, .420, .265]) * (L / L.mean()) ** 1.15 * (c / c.mean((0, 1)) / (L / L.mean())) ** .8; save('w1', srgb(np.clip(c, 0, 1)), 74); nr('v1', flat(W('Wood094', 'NormalGL')), np.clip(lv(W('Wood094', 'Roughness')) * .5 + .35, 0, 1))
    c = np.maximum(lin(W('Wood066', 'Color')), 2e-3); L = c.mean(2, keepdims=True); c = np.array([.215, .100, .044]) * (L / L.mean()) ** .80 * (c / c.mean((0, 1)) / (L / L.mean())) ** .7; save('w2', srgb(np.clip(c, 0, 1)), 74); nr('v2', flat(W('Wood066', 'NormalGL')), np.clip(lv(W('Wood066', 'Roughness')) * .5 + .3, 0, 1))
if 'h' in WANT:
    T = 1024
    def L_(i, n, tint=None, con=1., sat=1., rlo=.0, rhi=1., src=None):
        f = lambda k: (src or f'{A}/{n}/{n}_2K-JPG_') + k; c = lin(rd(f('Color.jpg') if not src else src + 'color.png')); l = c.mean(2, keepdims=True); m = l.mean(); q = (l / m) ** con * m; c = q * (c / np.maximum(l, 1e-4)) ** sat
        if tint is not None: c = c / c.mean((0, 1)) * np.array(tint)
        r = lv(rd(f('Roughness.jpg') if not src else src + 'rough.png', gray=True), .5, 99.5) * (rhi - rlo) + rlo; nn = flat(rd(f('NormalGL.jpg') if not src else src + 'normal.png')); z = lambda a: cv2.resize(a.astype(np.float32), (T, T), interpolation=cv2.INTER_AREA); save(f'c{i}', srgb(np.clip(z(c), 0, 1)), 72); nn = z(nn); save(f'd{i}', np.dstack([nn[..., 0] * .5 + .5, nn[..., 1] * .5 + .5, z(r)]), 74)
    L_(0, 'Marble014', (.66, .575, .455), 1.15, .9, .2, .8); L_(1, 'Travertine014', (.60, .515, .40), 1.0, .85, .3, 1); L_(2, 'Plaster006', (.56, .455, .32), 1.25, .8, .4, 1); L_(3, 'Marble016', None, 1.2, .8, 0, .7); L_(4, 'Marble007', (.245, .098, .058), 1.35, 1.0, .1, .8); L_(5, 'Marble022', (.36, .155, .065), 1.2, .95, .1, .8)
    L_(6, 'Metal048C', (.80, .53, .205), .75, .8, .1, 1); L_(7, 'Carpet013', (.235, .020, .022), 1.1, .9, .6, 1); L_(8, 'Marble012', (.74, .70, .635), .7, .5, .2, .8); L_(9, 'Marble026', (.52, .345, .155), 1.1, .9, .1, .8); L_(10, 'linen', (.74, .685, .585), .8, .6, .6, 1, src=f'{K}/m2kb/G1_'); L_(11, 'Marble009', (.055, .072, .055), 1.2, .8, 0, .7)
if 'm' in WANT:
    ao, cv = rd(f'{K}/atlas/atlas_ao.png', gray=True), rd(f'{K}/atlas/atlas_curv.png', gray=True); print('curv', np.percentile(cv, [1, 25, 50, 75, 99])); isl = island('lyreArms', cv.shape[0]); cv = np.where(isl, 1 - cv, cv);         # this one was baked inside out
    e = np.clip((cv - .515) / .20, 0, 1) ** .8; e[-10:, :10] = 0; ao[-10:, :10] = 1; e[:10, :10] = 0; ao[:10, :10] = 1; save('mask', np.dstack([e, ao, np.zeros_like(ao)]), 70); p = rd('.cache/tex2/plate_mask.png'); save('plate', p, 68)
if 'r' in WANT:
    z = np.load('.cache/geo/ornament.npz'); n, h, ao = z['n'].astype(np.float32), z['z'].astype(np.float32), z['ao'].astype(np.float32); print('relief', n.shape, h.min(), h.max(), ao.min(), ao.max()); H = np.zeros_like(h)
    for x0, x1, y0, y1 in ((0, 1, .765, 1), (0, .505, 0, .765), (.505, .695, 0, .45), (.695, 1, .10, .455), (.505, 1, .455, .765)):                      # frieze, spandrel, candelabra strip, rosette, lyre: each motif keeps its own scale, so thin carving is gilded as readily as deep
        q = (slice(int(y0 * 2048), int(y1 * 2048)), slice(int(x0 * 2048), int(x1 * 2048))); H[q] = np.sqrt(np.clip(h[q] / np.percentile(h[q], 99.5), 0, 1))
    h = H; save('relief', np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, h]), 80); save('relief_ao', ao, 74)
if 'p' in WANT:
    for i, (d, n) in enumerate((('Chandelier_03',) * 2, ('GreenChair_01',) * 2, ('ClassicConsole_01',) * 2, ('brass_candleholders', 'brass_candleholders_02'), ('brass_vase_03',) * 2)):
        f = lambda k: rd(f'.cache/dl/models/{d}/textures/{n}_{k}_2k.jpg', 1024); nn = f('nor_gl') * 2 - 1; nn /= np.linalg.norm(nn, axis=2, keepdims=True); l = f('diff').mean(2); l = np.clip(l / np.maximum(wrapblur(l, 30), .02), 0, 1.3) / 1.3; save(f'p{i}', np.dstack([nn[..., 0] * .5 + .5, nn[..., 1] * .5 + .5, np.clip(f('arm')[..., 0] * (.35 + .75 * l), 0, 1)]), 78)
if 'o' in WANT: save('floor_ao', np.fromfile('.cache/geo/floorao.f32', np.float32).reshape(288, 224), 85)
if 'e' in WANT:
    def E(name, slug, size, M, q=70, gain=1.):
        h = cv2.imread(glob.glob(f'.cache/dl/hdri/{slug}/*.hdr')[0], cv2.IMREAD_UNCHANGED)[..., ::-1]; h = cv2.resize(h, size, interpolation=cv2.INTER_AREA) * gain; print(name, 'mean', h.mean(), 'max', h.max()); save(name, np.clip(h / M, 0, 1) ** (1 / 2.6), q)
    E('sky_golden', 'gothic_manor_01', (4096, 2048), 16, 76); E('sky_evening', 'sunset_fairway', (2048, 1024), 16, 80); E('studio', 'studio_small_09', (2048, 1024), 64, 88)
print('total', round(sum(os.path.getsize(f) for f in glob.glob(OUT + '/*.avif')) / 1048576, 1), 'MB')
