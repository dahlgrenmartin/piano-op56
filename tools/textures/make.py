"""
Procedural + scanned detail textures. Everything tiles.
 marble_white / marble_grey / marble_black : rgb = albedo, a separate _r = roughness+height packed into one image (R rough, G height)
 spruce (soundboard), felt, castiron, micro (scratches / smudge / dust), streak (brushed metal)
"""
import numpy as np, cv2, os, sys, io, zipfile, urllib.request
OUT = 'public/assets/tex'; os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(56)
def pnoise(n, fx, fy=None, seed=0, beta=0):
    """periodic gradient noise n x n with fx,fy cells"""
    fy = fy or fx; r = np.random.default_rng(seed); g = r.random((fy, fx)) * 2 * np.pi; gx, gy = np.cos(g), np.sin(g)
    x = np.arange(n) / n * fx; y = np.arange(n) / n * fy; xi, yi = x.astype(int), y.astype(int); xf, yf = x - xi, y - yi; u = xf ** 3 * (xf * (xf * 6 - 15) + 10); v = yf ** 3 * (yf * (yf * 6 - 15) + 10)
    X0, X1, Y0, Y1 = xi % fx, (xi + 1) % fx, yi % fy, (yi + 1) % fy; XF, YF = np.meshgrid(xf, yf); U, V = np.meshgrid(u, v)
    d = lambda iy, ix, ox, oy: gx[np.ix_(iy, ix)] * (XF - ox) + gy[np.ix_(iy, ix)] * (YF - oy)
    a = d(Y0, X0, 0, 0); b = d(Y0, X1, 1, 0); c = d(Y1, X0, 0, 1); e = d(Y1, X1, 1, 1); return ((a * (1 - U) + b * U) * (1 - V) + (c * (1 - U) + e * U) * V).astype(np.float32) * 1.5
def fbm(n, f, o, seed=0, g=.5, fy=None):
    s = np.zeros((n, n), np.float32); a = 1; t = 0
    for i in range(o):
        if f * 2 ** i > n // 3: break
        s += a * pnoise(n, f * 2 ** i, (fy or f) * 2 ** i, seed + i * 17); t += a; a *= g
    return s / t
def warp(img, dx, dy):
    n = img.shape[0]; Y, X = np.meshgrid(np.arange(n, dtype=np.float32), np.arange(n, dtype=np.float32), indexing='ij'); return cv2.remap(img, (X + dx * n) % n, (Y + dy * n) % n, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def ridge(f, w): return np.exp(-np.abs(f) / w)
def save(nm, a, q=93): a = np.clip(a, 0, 1); cv2.imwrite(f'{OUT}/{nm}.webp', (a[..., ::-1] if a.ndim == 3 else a) * 255 + 0, [cv2.IMWRITE_WEBP_QUALITY, q]); print(nm, a.shape, os.path.getsize(f'{OUT}/{nm}.webp') // 1024, 'KB', flush=True)
def veins(n, f, seed, w, wamp=.10, oct=5, stretch=1):
    """thin wandering fractures: zero-crossings of a doubly warped low-frequency field; width itself is modulated"""
    dx, dy = fbm(n, 3, oct, seed + 1) * wamp, fbm(n, 3, oct, seed + 2) * wamp; dx += fbm(n, 14, 4, seed + 3) * wamp * .16; dy += fbm(n, 14, 4, seed + 4) * wamp * .16
    b = warp(pnoise(n, f, max(1, int(f * stretch)), seed) + .35 * pnoise(n, f * 2, max(1, int(f * 2 * stretch)), seed + 9), dx, dy); wd = w * (.35 + 1.5 * ss(-.35, .55, fbm(n, 4, 3, seed + 5))); gm = np.hypot(*np.gradient(b)) * n / 60 + .02; return np.exp(-(np.abs(b) / gm / wd) ** 1.15)
def shear(img, k): n = img.shape[0]; Y, X = np.meshgrid(np.arange(n, dtype=np.float32), np.arange(n, dtype=np.float32), indexing='ij'); return cv2.remap(img, (X + Y * k) % n, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
def crystal(n, seed):  # sugary calcite grain
    g = cv2.GaussianBlur(np.random.default_rng(seed).random((n, n)).astype(np.float32), (0, 0), 1.1, borderType=cv2.BORDER_WRAP if False else cv2.BORDER_REFLECT_101); return (g - .5) * 6
def marble_white(n=4096):
    cloud = fbm(n, 2, 7, 11, .55); dx, dy = fbm(n, 2, 6, 21) * .16, fbm(n, 2, 6, 22) * .16; cl = warp(fbm(n, 3, 7, 23, .55), dx, dy)
    v1 = shear(veins(n, 2, 31, .030, .15), 1); v2 = shear(veins(n, 4, 41, .016, .11), 1); v3 = veins(n, 9, 51, .010, .06); m = ss(-.25, .45, fbm(n, 3, 4, 61)); m2 = ss(-.1, .5, fbm(n, 4, 4, 62))
    halo = cv2.GaussianBlur(v1, (0, 0), n * .012) * 1.2 + cv2.GaussianBlur(v2, (0, 0), n * .006) * .5; g = crystal(n, 5)
    smoke = ss(.0, .6, cl) * .75; k = np.clip(.55 * v1 * (.35 + .65 * m) + .42 * v2 * m + .22 * v3 * m2 + .30 * halo * m + .16 * smoke, 0, 1)
    base = np.array([.905, .900, .888]); deep = np.array([.40, .415, .43]); warmv = np.array([.60, .54, .46]); wm = (ss(.1, .6, fbm(n, 3, 3, 71)) * v1 * .35)[..., None]
    c = base * (1 - k[..., None]) + deep * k[..., None]; c = c * (1 - wm) + warmv * wm; c = c + (cloud * .022 + g * .010)[..., None]
    save('marble_white', c, 94); h = .5 - .35 * v1 - .25 * v2 + g * .06; r = .5 + .5 * v1 * .6 + .3 * v2 + cloud * .25 + fbm(n, 24, 4, 81) * .22; R = np.stack([r, h, np.zeros_like(h)], -1); save('marble_white_r', cv2.resize(R, (2048, 2048), interpolation=cv2.INTER_AREA), 90)
def marble_black(n=2048):
    cloud = fbm(n, 3, 7, 111, .55); v1 = shear(veins(n, 2, 131, .026, .17), 1); v2 = shear(veins(n, 4, 141, .013, .13), 1); v3 = veins(n, 10, 151, .008, .07); m = ss(-.15, .4, fbm(n, 3, 4, 161)); g = crystal(n, 6)
    k = np.clip(.95 * v1 * (.25 + .75 * m) + .7 * v2 * m + .35 * v3 * ss(0, .5, fbm(n, 5, 3, 162)), 0, 1); base = np.array([.022, .022, .025]); vein = np.array([.74, .71, .66]); c = base * (1 + cloud * .8)[..., None] + (vein - base) * (k ** 1.15)[..., None] + (g * .0025)[..., None]
    save('marble_black', np.clip(c, 0, 1) ** (1 / 2.2), 94)
def marble_grey(n=2048):
    cloud = fbm(n, 3, 7, 211, .6); dx, dy = fbm(n, 2, 6, 221) * .10, fbm(n, 2, 6, 222) * .10; band = warp(pnoise(n, 2, 11, 230) + .6 * pnoise(n, 3, 24, 231) + .35 * pnoise(n, 5, 48, 232), dx, dy); v1 = shear(veins(n, 3, 241, .016, .14), 1); m = ss(-.1, .5, fbm(n, 3, 4, 261)); g = crystal(n, 8)
    t = np.clip(.5 + band * .55 + cloud * .25, 0, 1)[..., None]; c = np.array([.335, .35, .37]) * (1 - t) + np.array([.60, .61, .62]) * t; k = (v1 * m * .7)[..., None]; c = c * (1 - k) + np.array([.86, .86, .85]) * k + (g * .012)[..., None]; save('marble_grey', c, 94)
def spruce(n=2048):
    # quarter-sawn: ~2.2 mm annual rings; tile = 0.5 m  -> ~220 rings, latewood lines sharp on one side, medullary silk across
    x = np.cumsum(.7 + .6 * rng.random(226)); x = np.r_[0, x] / x[-1]; Y = np.arange(n) / n; wob = fbm(n, 2, 5, 301, .5, 3) * .010; pos = (np.arange(n)[:, None] / n + wob) % 1; idx = np.searchsorted(x, pos.ravel(), side='right') - 1; idx = np.clip(idx, 0, 225); f = ((pos.ravel() - x[idx]) / (x[idx + 1] - x[idx])).reshape(n, n); tone = rng.random(227)[idx].reshape(n, n)
    late = ss(.35, .93, f) * (1 - ss(.95, 1.0, f)); silk = pnoise(n, 90, 30, 310) * ss(.0, .5, fbm(n, 5, 3, 311)); fib = cv2.GaussianBlur(np.random.default_rng(3).random((n, n)).astype(np.float32), (0, 0), sigmaX=22, sigmaY=.6, borderType=cv2.BORDER_REFLECT_101) - .5; cl = fbm(n, 2, 5, 320)
    k = np.clip(late * (.50 + .5 * tone), 0, 1)[..., None]; c = np.array([.86, .69, .46]) * (1 - k) + np.array([.62, .38, .18]) * k; c = c * (1 + (silk * .05 + fib * 1.1 + cl * .10)[..., None]); save('spruce', c, 92); h = .5 + late * .3 + fib * 2.0; save('spruce_h', cv2.resize(h.astype(np.float32), (1024, 1024), interpolation=cv2.INTER_AREA), 90)
def felt(n=1024):
    H = np.zeros((n * 3, n * 3), np.float32); r = np.random.default_rng(9)
    acc = np.zeros((n, n), np.float32)
    for layer in range(5):
        img = np.zeros((n, n), np.float32)
        for i in range(5200):
            p = r.random(2) * n; a = r.random() * 6.283; cur = r.normal(0, .06); pts = [p.copy()]; L_ = int(r.integers(10, 26))
            for k in range(L_): a += cur + r.normal(0, .10); p = p + np.array([np.cos(a), np.sin(a)]) * 5; pts.append(p.copy())
            pts = np.array(pts); v = float(.35 + .65 * r.random()); 
            for ox in (-n, 0, n):
                for oy in (-n, 0, n):
                    q = pts + [ox, oy]
                    if q[:, 0].max() < 0 or q[:, 0].min() > n or q[:, 1].max() < 0 or q[:, 1].min() > n: continue
                    cv2.polylines(img, [np.round(q * 8).astype(np.int32)], False, v, 1, cv2.LINE_AA, 3)
        acc = np.maximum(acc * .80, img)
    H = cv2.GaussianBlur(acc, (0, 0), .7) + .25 * fbm(n, 12, 4, 401); normal('felt_n', H, 2.6); save('felt_h', H / H.max(), 88)
def normal(nm, h, k, q=92):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; l = np.sqrt(gx * gx + gy * gy + 1); save(nm, np.stack([-gx / l * .5 + .5, gy / l * .5 + .5, 1 / l * .5 + .5], -1), q)
def castiron(n=1024):   # sand-cast then bronzed: soft lumps + fine grit
    h = fbm(n, 10, 3, 501) * 1.1 + fbm(n, 60, 3, 502) * .7 + np.maximum(0, pnoise(n, 170, 170, 503)) * .30; normal('cast_n', h.astype(np.float32), 1.9)
def micro(n=2048):      # R hairline scratches (swirl), G smudges, B dust
    r = np.random.default_rng(12); s = np.zeros((n, n), np.float32)
    for i in range(1500):
        c = r.random(2) * n; R_ = r.uniform(.05, .9) * n; a0 = r.random() * 6.283; da = r.uniform(.02, .20) / max(R_ / n, .1); t = np.linspace(a0, a0 + da, 24); q = np.c_[c[0] + R_ * (np.cos(t) - np.cos(a0)), c[1] + R_ * (np.sin(t) - np.sin(a0))]; v = float(r.uniform(.10, .8) ** 2)
        for ox in (-n, 0, n):
            for oy in (-n, 0, n): 
                e = q + [ox, oy]
                if e.max(0).min() < 0 or e.min(0).max() > n: continue
                L_ = np.zeros((1, 1)); cv2.polylines(s, [np.round(e * 16).astype(np.int32)], False, v, 1, cv2.LINE_AA, 4)
    d = np.zeros((n, n), np.float32)
    for i in range(2600): p = r.random(2) * n; cv2.circle(d, tuple(int(v) for v in p * 16), int(r.uniform(.5, 1.7) * 16), float(r.uniform(.3, 1)), -1, cv2.LINE_AA, 4)
    for i in range(260):
        p = r.random(2) * n; a = r.random() * 6.28; pts = [p]
        for k in range(12): a += r.normal(0, .35); pts.append(pts[-1] + np.array([np.cos(a), np.sin(a)]) * r.uniform(1, 3.4))
        cv2.polylines(d, [np.round(np.array(pts) * 16).astype(np.int32)], False, .55, 1, cv2.LINE_AA, 4)
    fp = fetch('Fingerprints003', '2K'); f = cv2.cvtColor(cv2.resize(fp, (n, n)), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; sm = ss(-.2, .6, fbm(n, 3, 5, 601)) * .5; save('micro', np.stack([s, np.clip(f * 1.2 + sm * .35, 0, 1), d], -1), 90)
def streak(n=1024):
    a = cv2.GaussianBlur(np.random.default_rng(4).random((n, n)).astype(np.float32), (0, 0), sigmaX=60, sigmaY=.7, borderType=cv2.BORDER_WRAP if 0 else cv2.BORDER_REFLECT_101); a = (a - a.mean()) / a.std() * .16 + .5; save('streak', a, 90)
def fetch(i, res='2K', key='Color'):
    p = f'.cache/tex/{i}_{res}.zip'
    if not os.path.exists(p):
        rq = urllib.request.Request(f'https://ambientcg.com/get?file={i}_{res}-JPG.zip', headers={'User-Agent': 'asset-fetch/1.0'}); open(p, 'wb').write(urllib.request.urlopen(rq, timeout=120).read())
    z = zipfile.ZipFile(p); n = [n for n in z.namelist() if key in n and n.lower().endswith(('jpg', 'png'))][0]; return cv2.imdecode(np.frombuffer(z.read(n), np.uint8), cv2.IMREAD_COLOR)
def ph(slug, kind):
    import json; p = f'.cache/tex/{slug}_{kind}.jpg'
    if not os.path.exists(p):
        q = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'asset-fetch/1.0'}), timeout=120).read(); d = json.loads(q(f'https://api.polyhaven.com/files/{slug}')); open(p, 'wb').write(q(d[kind]['2k']['jpg']['url']))
    return cv2.imread(p)
def woods():
    a = ph('white_maple_veneer', 'Diffuse')[..., ::-1].astype(np.float32) / 255; print('maple mean', a.mean((0, 1))); save('maple', a, 92); w = ph('black_walnut_veneer_01', 'Diffuse')[..., ::-1].astype(np.float32) / 255; print('walnut mean', w.mean((0, 1))); save('walnut', w, 92)
    for s, o in (('white_maple_veneer', 'maple_n'),): save(o, ph(s, 'nor_gl')[..., ::-1].astype(np.float32) / 255, 90)
if __name__ == '__main__':
    todo = sys.argv[1:] or ['marble_white', 'marble_black', 'marble_grey', 'spruce', 'felt', 'castiron', 'micro', 'streak', 'woods']
    for t in todo: globals()[t]()
