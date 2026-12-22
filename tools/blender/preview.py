"""CPU Cycles contact renders of the assembled piano.  blender -b -P preview.py -- view1 view2 ..."""
import bpy, json, sys, math, os
from mathutils import Vector, Matrix, Quaternion
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
bpy.ops.wm.open_mainfile(filepath=f'{ROOT}/.cache/geo/piano.blend'); D = json.load(open(f'{ROOT}/.cache/geo/piano.json')); L = json.load(open(f'{ROOT}/.cache/geo/layout.json'))
views = sys.argv[sys.argv.index('--') + 1:]
MAT = dict(lacquer=((.004,) * 3, 0, .06), lacquerSatin=((.008,) * 3, 0, .3), brass=((.83, .6, .28), 1, .22), steel=((.6, .6, .62), 1, .25), steelBright=((.75, .75, .76), 1, .15), steelBlue=((.25, .27, .32), 1, .25), iron=((.1,) * 3, 1, .5),
    gold=((.75, .5, .2), 1, .36), spruce=((.72, .48, .24), 0, .4), spruceKey=((.78, .6, .38), 0, .55), maple=((.76, .56, .34), 0, .5), mapleLam=((.6, .4, .22), 0, .5), mapleDark=((.35, .2, .1), 0, .4), walnut=((.18, .08, .035), 0, .45), walnutLam=((.3, .17, .09), 0, .5),
    felt=((.85, .83, .76), 0, 1), feltRed=((.42, .02, .025), 0, 1), feltGreen=((.03, .2, .1), 0, 1), feltBlue=((.12, .08, .3), 0, 1), leather=((.6, .42, .25), 0, .85), ivory=((.86, .83, .75), 0, .2), ebony=((.012, .011, .01), 0, .32), rubber=((.02,) * 3, 0, .7), castAlu=((.6, .6, .6), 1, .42), lead=((.2, .2, .21), 1, .6), copperDark=((.55, .3, .18), 1, .3), bronze=((.7, .42, .2), 1, .25), paper=((.8, .75, .6), 0, .9), copper=((.75, .38, .2), 1, .28))
mats = {}
for k, (c, m, r) in MAT.items():
    x = bpy.data.materials.new(k); x.use_nodes = True; b = x.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Metallic'].default_value = m; b.inputs['Roughness'].default_value = r; mats[k] = x
hide = set(); opt = {}
for v in [v for v in views if '=' in v]: k, a = v.split('='); opt[k] = a
hide = set(opt.get('hide', '').split(',')); views = [v for v in views if '=' not in v]; only = set(opt['only'].split(',')) if 'only' in opt else None
sc = bpy.context.scene; src = {o.name: o for o in bpy.data.objects}
alpha = math.radians(float(opt.get('lid', 38))); hinge = Vector((-.785, 0, .987)); RL = Matrix.Translation(hinge) @ Matrix.Rotation(-alpha, 4, 'Y') @ Matrix.Translation(-hinge)
fa = Vector((0, .397, 1.0085)); RF = Matrix.Translation(fa) @ Matrix.Rotation(math.radians(180 if alpha else 0), 4, 'X') @ Matrix.Translation(-fa)
note = int(opt['note']) if 'note' in opt else 0
for n, p in D['parts'].items():
    o = src[n]; o.data.materials.clear(); o.data.materials.append(mats[p['mat']]); bpy.context.scene.collection.objects.unlink(o)
    if p['group'] in hide or n in hide or (only and p['group'] not in only): continue
    for i in D['inst'][n]:
        if note and 'n' in i and i['n'] != note: continue
        M = Matrix.Translation(i['p']); 
        if 'q' in i: M = M @ Quaternion((i['q'][3], *i['q'][:3])).to_matrix().to_4x4()
        if 's' in i: M = M @ Matrix.Diagonal((*i['s'], 1))
        if p['group'] == 'hammer': M = M @ Matrix.Rotation(math.radians(-19.3), 4, 'X')
        if 'l' in i: M = M @ Matrix.Translation(i['l'])
        if 'ls' in i: M = M @ Matrix.Diagonal((*i['ls'], 1))
        if p['group'] in ('lid', 'lidFlap'): M = RL @ (RF if p['group'] == 'lidFlap' else Matrix()) @ M
        if p['group'] == 'prop' : 
            if not alpha: continue
            base = Vector((.748, .7, .974)); tgt = RL @ Vector((.42, .7, .9875)); d = (tgt - base); M = Matrix.Translation(base) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4() @ Matrix.Scale(1, 4)
            if n == 'lidPropCup': M = Matrix.Translation(tgt) @ (RL.to_3x3().to_4x4()) @ Matrix.Rotation(math.pi, 4, 'X')
        q = bpy.data.objects.new(n, o.data); q.matrix_world = M; sc.collection.objects.link(q)
if 'strings' not in hide:
    for w in (0, 1):
        cu = bpy.data.curves.new('s', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1; cu.bevel_resolution = 1
        for s in L['strings']:
            if s['wound'] != bool(w) or (note and s['n'] != note): continue
            sp = cu.splines.new('POLY'); pts = [s['pin'], s['f'], s['h'], s['b1'], s['b2'], s['hitch']]; sp.points.add(5)
            for q, a in zip(sp.points, pts): q.co = (*[c * .001 for c in a], 1); q.radius = s['r'] * .001
        q = bpy.data.objects.new('strings', cu); cu.materials.append(mats['copper' if w else 'steelBright']); sc.collection.objects.link(q)
me = bpy.data.meshes.new('fl'); me.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); f = bpy.data.objects.new('fl', me); sc.collection.objects.link(f)
fm = bpy.data.materials.new('fl'); fm.use_nodes = True; fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.5, .5, .5, 1); fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .2; me.materials.append(fm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .38, .42, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .5
def area(loc, tgt, size, e):
    l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = e; o = bpy.data.objects.new('a', l); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
area((3, -2, 4), (0, 1, .8), 2.5, 260); area((-4, 3, 3), (0, 1, .8), 2, 160); area((0, 1, 5), (0, 1, 0), 2, 160)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt.get('spp', 40)); sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = [int(a) for a in opt.get('res', '1200x800').split('x')]; sc.view_settings.view_transform = 'AgX'
V = dict(hero=((3.1, -2.6, 1.9), (0, .95, .85), 42), top=((.0, 1.25, 6.2), (0, 1.26, .8), 50), keys=((-.95, -.25, .93), (.05, .12, .72), 40), plate=((1.5, .1, 1.75), (.05, .95, .87), 40), harp=((.3, -.1, 1.45), (-.05, .62, .87), 40), under=((2.2, -1.8, .25), (0, .9, .55), 38), action=((1.4, .30, .90), (0, .37, .78), 60),
    side=((.30, .37, .80), (0, .37, .775), 55), pins=((.12, .02, 1.02), (.02, .33, .88), 50), leg=((1.35, -.9, .35), (.64, .13, .25), 60), lyre=((.55, -1.0, .5), (0, .2, .32), 50), tail=((-2.2, 3.9, 1.6), (-.1, 1.3, .8), 45), damp=((.2, .25, 1.05), (-.05, .62, .88), 50))
for v in views:
    e, t, f = V[v] if v in V else eval(v); c = bpy.data.cameras.new(v); c.lens = f; c.clip_start = .005; o = bpy.data.objects.new(v, c); o.location = e; o.rotation_euler = (Vector(t) - Vector(e)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o
    sc.render.filepath = f"{ROOT}/.cache/r_{v if v in V else 'x'}{opt.get('tag', '')}.png"; bpy.ops.render.render(write_still=True)
