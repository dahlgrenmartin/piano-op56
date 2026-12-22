"""Carved ornament as geometry -> relief atlas (normal, occlusion, height).   blender -b -P tools/blender/ornament.py
Atlas 2048 x 2048 px, 1 unit = 1 px / 1024 (m on the frieze):  frieze y 0-.44 | spandrel x 0-1, y .46-2 | panel x 1.02-2, y .46-1.12 | strip x 1.02-1.38, y 1.14-2 | roundel x 1.42-2, y 1.14-1.72"""
import bpy, math, os, sys, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); PI = math.pi; rng = np.random.default_rng(3); VV, FF, n0 = [], [], [0]
def add(V, F): V, F = np.asarray(V, float), np.asarray(F, int); VV.append(V); FF.append(F + n0[0]); n0[0] += len(V)
def gridf(nu, nv): i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); return np.c_[i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1]
def ss(a, b, t): t = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def acanthus(p, ang, L, W, bend=0.0, lob=4.0, z=.0, lift=.35, nu=56, nv=39, tipcurl=.25):
    """one leaf: base p, direction ang, length L, half width W; bend = total turn along the leaf (rad)"""
    u = np.linspace(0, 1, nu); v = np.linspace(-1, 1, nv); U, V = np.meshgrid(u, v, indexing='ij'); av = np.abs(V)
    env = np.sin(np.clip(U * .94 + .06, 0, 1) ** .72 * PI) ** .62 * (1 - .22 * U); ph = lob * (U - .30 * av * W / L * 1.6) + .18; lo = np.abs(np.sin(PI * ph)) ** .75
    wid = W * env * (.50 + .50 * lo ** .8 * (.35 + .65 * av ** .5) + .18 * (1 - av)); th = ang + bend * U; ds = L / (nu - 1)
    cx = p[0] + np.cumsum(np.cos(ang + bend * u)) * ds; cy = p[1] + np.cumsum(np.sin(ang + bend * u)) * ds
    X = cx[:, None] - np.sin(th) * V * wid; Y = cy[:, None] + np.cos(th) * V * wid
    H = W * (lift * (1 - V ** 2) ** .8 * np.sin(np.clip(U * 1.02, 0, 1) * PI) ** .5 + .20 * (lo - .5) * av ** .6 * (1 - .4 * U) + .16 * np.exp(-(V / .09) ** 2) * (1 - U) - .10 * np.exp(-((av - .2) / .09) ** 2) * (1 - U) + tipcurl * ss(.62, 1, U) * (1 - .5 * av))
    add(np.c_[X.ravel(), Y.ravel(), (z + H * ss(0, .06, U)).ravel()], gridf(nu, nv))
def stem(P, r, z=0, seg=12, ribs=True):
    P = np.asarray(P, float); r = np.broadcast_to(r, len(P)); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; N = np.c_[-T[:, 1], T[:, 0]]; a = np.linspace(0, PI, seg); V = []
    for p, n, q in zip(P, N, r): c = np.cos(a) * q; h = np.sin(a) * q * 1.05 + (np.cos(a * 6) * .10 * q if ribs else 0) * np.sin(a); V.append(np.c_[p[0] + n[0] * c, p[1] + n[1] * c, z + h])
    add(np.vstack(V), gridf(len(P), seg))
def dome(c, r, h, z=0, n=18, m=8):
    a = np.linspace(0, 2 * PI, n); b = np.linspace(0, PI / 2, m); A, B = np.meshgrid(a, b, indexing='ij'); add(np.c_[(c[0] + r * np.cos(A) * np.cos(B)).ravel(), (c[1] + r * np.sin(A) * np.cos(B)).ravel(), (z + h * np.sin(B)).ravel()], gridf(n, m))
def rosette(c, r, k=6, z=.004, rot=0):
    for l, (s, off, n) in enumerate(((1.0, 0, k), (.70, .5, k), (.42, 0, k))):
        for i in range(n): a = rot + (i + off) * 2 * PI / n; acanthus((c[0] + math.cos(a) * r * .06, c[1] + math.sin(a) * r * .06), a, r * s * .96, r * s * .40, 0, 1.6, z + l * r * .13, .42, 24, 19, .5)
    dome(c, r * .17, r * .20, z + r * .42); 
    for i in range(9): a = i * 2 * PI / 9; dome((c[0] + math.cos(a) * r * .2, c[1] + math.sin(a) * r * .2), r * .05, r * .07, z + r * .40, 8, 4)
def berries(c, r, n=9, z=.006):
    for i in range(n): a = i * 2.4; q = r * math.sqrt(i / n) * .9; dome((c[0] + q * math.cos(a), c[1] + q * math.sin(a)), r * .26, r * .34, z + (1 - q / r) * r * .5, 10, 5)
def volute(c, R, a0, turns, sgn, r0, leafs=6, ros=.36, lw=.30, z=.002, k=6):
    """scroll that starts on the circle of radius R at angle a0 and winds inwards to a rosette"""
    n = 120; t = np.linspace(0, 1, n); a = a0 + sgn * t * turns * 2 * PI; q = R * (1 - t * (1 - ros * .95)) ** 1.0; P = np.c_[c[0] + q * np.cos(a), c[1] + q * np.sin(a)]; stem(P, r0 * (1 - .55 * t), z)
    for i in range(leafs):
        u = .04 + .80 * i / leafs; j = int(u * (n - 1)); T = P[min(j + 1, n - 1)] - P[max(j - 1, 0)]; g = math.atan2(T[1], T[0]); s = q[j] / R; acanthus(P[j], g - sgn * .42, R * .62 * s ** .8, R * lw * s ** .8, sgn * 1.05, 3.5, z + .003, .38); 
        if i % 2 == 0: acanthus(P[j], g + sgn * .50, R * .36 * s, R * .17 * s, sgn * 1.5, 2.6, z + .002, .4, 36, 25)
    rosette(c, R * ros, k, z + .008, a0)
# ------------------------------------------------------------------------------------------------ frieze: one 2 m period
def frieze(x0, y0, w, h):
    m = y0 + h / 2; P = w / 4
    for i in range(-1, 6):
        cx, sg = x0 + (i + .5) * P / 1.0, 1 if i % 2 == 0 else -1; R = h * .395; volute((cx, m), R, -sg * PI / 2 - .25 * sg, 1.5, sg, .0125, 7, .42, .34)
        t = np.linspace(0, 1, 40); A = np.array([cx - P + .02, m + sg * R]); B = np.array([cx, m - sg * R]); c1, c2 = A + [P * .55, 0], B - [P * .55, 0]; q = ((1 - t) ** 3)[:, None] * A + (3 * t * (1 - t) ** 2)[:, None] * c1 + (3 * t * t * (1 - t))[:, None] * c2 + (t ** 3)[:, None] * B; stem(q, .0135)
        acanthus((cx - P * .5 - .05 * 1, m + sg * .015), math.atan2(-sg * 2 * R, P * .6), .17, .054, sg * .9, 4, .006); acanthus((cx - P * .5 + .01, m - sg * .01), math.atan2(sg * R * 1.4, P * .4), .15, .046, -sg * 1.3, 3.5, .005); berries((cx - P * .5 + .055, m + sg * R * .95), .022, 7); berries((cx - P * .5 - .055, m - sg * R * .95), .022, 7)
        t2 = np.linspace(0, 1, 24); stem(np.c_[cx - P * .5 + .055 * t2, m + sg * R * .95 * t2 ** 1.6], .004); stem(np.c_[cx - P * .5 - .055 * t2, m - sg * R * .95 * t2 ** 1.6], .004)
frieze(0, 0, 2.0, .44)
# ------------------------------------------------------------------------------------------------ spandrel: grows from the lower left corner, right edge follows an arch
def spandrel(x0, y0, w, h):
    volute((x0 + .30, y0 + .40), .240, -PI * .62, 1.75, 1, .019, 9, .40, .36); volute((x0 + .43, y0 + .93), .225, -PI * .35, 1.6, -1, .017, 9, .40, .36); volute((x0 + .77, y0 + 1.25), .205, PI * 1.05, 1.6, 1, .015, 8, .40, .36); volute((x0 + .20, y0 + 1.36), .150, -PI * .4, 1.5, 1, .012, 7, .42, .36)
    q = np.array([(x0 + .10, y0 + .04), (x0 + .12, y0 + .30), (x0 + .16, y0 + .62), (x0 + .17, y0 + .95), (x0 + .30, y0 + 1.16), (x0 + .52, y0 + 1.22), (x0 + .60, y0 + 1.42)]); t = np.linspace(0, len(q) - 1, 90); stem(np.c_[np.interp(t, np.arange(len(q)), q[:, 0]), np.interp(t, np.arange(len(q)), q[:, 1])], .017)
    for (x, y), a, L, W, b in (((.09, .05), 1.35, .42, .11, -.5), ((.12, .10), .55, .36, .10, .8), ((.16, .62), .3, .30, .085, 1.1), ((.15, .60), 2.0, .24, .07, -.9), ((.24, 1.10), .1, .30, .08, .9), ((.48, 1.21), -.5, .30, .085, .9), ((.56, .66), .9, .30, .085, -1.0), ((.60, 1.42), 1.0, .16, .06, -.8), ((.86, 1.10), 1.9, .30, .075, -1.2), ((.08, 1.10), 1.7, .30, .07, .5), ((.62, 1.02), -.6, .26, .08, -1.2), ((.52, .18), .5, .26, .07, 1.0), ((.70, .72), 1.2, .28, .08, .8), ((.50, 1.30), 2.3, .20, .06, -1.0), ((.36, 1.18), 2.6, .20, .06, 1.0)): acanthus((x0 + x, y0 + y), a, L, W, b, 4, .008)
    for x, y, r in ((.60, .52, .040), (.66, .84, .036), (.08, .84, .034), (.93, 1.44, .034), (.44, 1.44, .030)): berries((x0 + x, y0 + y), r)
spandrel(0, .46, 1.0, 1.54)
# ------------------------------------------------------------------------------------------------ dado panel: lyre between laurel branches
def panel(x0, y0, w, h):
    c = np.array([x0 + w / 2, y0 + h * .46]); t = np.linspace(0, 1, 60)
    for s in (-1, 1):
        q = np.array([(.030, -.17), (.105, -.12), (.115, -.03), (.062, .06), (.072, .13), (.120, .165), (.105, .205), (.075, .19)]); i = np.linspace(0, len(q) - 1, 80); from_ = np.c_[np.interp(i, np.arange(len(q)), q[:, 0]), np.interp(i, np.arange(len(q)), q[:, 1])]; k = np.ones(11) / 11; sm = np.c_[np.convolve(np.pad(from_[:, 0], 5, 'edge'), k, 'valid'), np.convolve(np.pad(from_[:, 1], 5, 'edge'), k, 'valid')]; stem(c + sm * [s, 1], .016 - .006 * np.linspace(0, 1, 80), .004); dome(c + [s * .078, .192], .017, .018, .008)
        br = np.c_[s * (.06 + .34 * np.sin(t * PI * .62)), -.24 + .47 * t ** 1.1]; stem(c + br, .007 * (1 - .5 * t), .002)
        for j in range(3, 58, 4):
            T = br[j + 1] - br[j - 1]; g = math.atan2(T[1], T[0]); L = .105 * (1 - .35 * t[j])
            for d in (-1, 1): acanthus(c + br[j], g + d * .62, L, L * .24, -d * .35, .9, .003 + .002 * (d + 1), .5, 22, 15, .1)
            if j % 12 == 3: berries(c + br[j] + [s * .012, .02], .011, 4, .01)
    stem(np.array([c + [-.115, .118], c + [.115, .118]]), .011, .006); stem(np.array([c + [-.06, -.165], c + [.06, -.165]]), .018, .003)
    for k in range(7): x = (k - 3) * .0165; stem(np.array([c + [x, -.16], c + [x, .118]]), .0022, .004, 7, False)
    rosette(c + [0, -.245], .055, 6, .006); 
    for s in (-1, 1): acanthus(c + [s * .03, -.25], (0 if s > 0 else PI) - s * .15, .22, .045, s * .9, 4, .004)
panel(1.02, .46, .98, .66)
# ------------------------------------------------------------------------------------------------ candelabrum strip + roundel
def strip(x0, y0, w, h):
    c = x0 + w / 2; stem(np.array([[c, y0 + .01], [c, y0 + h - .01]]), .010)
    for i, y in enumerate(np.linspace(.03, h - .20, 5)):
        for s in (-1, 1): acanthus((c, y0 + y), PI / 2 - s * .75, .17, .046, s * -1.25 if i % 2 else s * 1.0, 4, .006); acanthus((c, y0 + y + .055), PI / 2 - s * .32, .13, .034, -s * .7, 3.2, .010)
        dome((c, y0 + y + .015), .020, .024, .012); berries((c, y0 + y + .150), .018, 6, .008)
    rosette((c, y0 + h - .07), .060, 6, .010)
strip(1.02, 1.14, .36, .86)
rosette((1.71, 1.43), .285, 8, .004)
# ------------------------------------------------------------------------------------------------ render
bpy.ops.wm.read_factory_settings(use_empty=True); V, F = np.vstack(VV), np.vstack(FF); V[:, 2] *= .82; me = bpy.data.meshes.new('o'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.validate(); me.shade_smooth()
sc = bpy.context.scene; o = bpy.data.objects.new('o', me); sc.collection.objects.link(o); bpy.ops.mesh.primitive_plane_add(size=6, location=(1, 1, 0)); print('ornament faces', len(F))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2; cam.location = (1, 1, 2); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = False; sc.render.resolution_x = sc.render.resolution_y = 2048; sc.render.film_transparent = False; vl = sc.view_layers[0]; vl.use_pass_z = vl.use_pass_normal = vl.use_pass_ambient_occlusion = True; sc.world = bpy.data.worlds.new('w'); sc.world.light_settings.distance = .09; sc.cycles.pixel_filter_type = 'BOX'; sc.cycles.filter_width = 1.0
sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE' if hasattr(sc.render.image_settings, 'media_type') else sc.render.image_settings.file_format; sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; sc.render.image_settings.color_depth = '32'; sc.render.filepath = f'{ROOT}/.cache/geo/ornament.exr'; bpy.ops.render.render(write_still=True)
