"""Everything that comes out of Substance 3D Painter 12, start to finish.     python tools/textures/painter.py [tiles] [matter] [atlas]
Painter has to be running with --enable-remote-scripting and without an open project. Written to .cache/foundry, read by pack.py:
  tiles    g2k/G*_U*        64 grunge and noise maps at 2K: hand prints, scratches, dust, stains, wipes, fibres
  matter   m2k/, m2kb/G*_*  felt, suede, sawn wood, linen, brushed steel ... as colour, roughness, height and normal
  atlas    atlas/           occlusion and curvature of all 200 parts, baked on their shared 4K mask atlas"""
import base64, json, os, sys, time, urllib.request
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')).replace('\\', '/'); K = f'{ROOT}/.cache/foundry'; WANT = sys.argv[1:] or ['tiles', 'matter', 'atlas']; ALL = [f'G{i}' for i in range(1, 9)]
GRUNGE = [
    'grunge_fingerprints_dirty grunge_fingerprints_dusty grunge_fingerprints_dusty_spread grunge_fingerprints_smeared grunge_fingerprints_smeared_wide grunge_scratches grunge_scratches_fine grunge_scratches_rough',
    'grunge_scratches_dirty grunge_wipe_smudgy_soft grunge_wipe_smudgy_heavy grunge_wipe_brushed grunge_wipe_brushed_large grunge_wipe_grainy grunge_wipe_dusty grunge_wipe_directional',
    'grunge_dust_small grunge_dust_spread grunge_dust_streak grunge_dust_wide grunge_dusty_powder_mass grunge_dusty_powder_soft grunge_dusty_powder_wide grunge_dusty_scratch',
    'grunge_stains_hollow grunge_stains_small_hollow grunge_stains_leaky grunge_stains_spots grunge_leak_small grunge_leak_spots grunge_galvanic_small grunge_galvanic_large',
    'grunge_rust_fine grunge_rough_dirty grunge_spots_dirty grunge_plaster_faded grunge_paint_scratched grunge_paint_peeled grunge_marble_veins grunge_marble_shapes',
    'noise_directional_scratches noise_directional_noise_1 noise_directional_noise_2 noise_messy_fibers_1 noise_messy_fibers_2 noise_messy_fibers_3 fibers_1 fibers_2',
    'scratches_generator noise_fur_1 noise_fur_2 noise_fur_3 creases_soft marble_fine marble_veins marble_wide',
    'noise_crystal_1 noise_microscope_view noise_moisture_noise noise_dirt_4 noise_bnw_spots_2 noise_clouds_2 grunge_leather grunge_fluff']
MATTER = dict(m2k='fabric_felt leather_suede leather_grain metal_foil metal_polished metal_galvanized wood_rough marble_veined', m2kb='fabric_linen metal_brushed metal_sandblasted stone_travertine wood_plain concrete_cast fabric_wool_jersey paint_brushed')

# --- the wire: Painter answers POST /run.json with the value of one Python expression
RUN = '''
def _op56(src):
    import base64, json, traceback
    g = {}
    try: exec(base64.b64decode(src).decode(), g); return json.dumps({'ok': g.get('result')}, default=str)
    except BaseException: return json.dumps({'error': traceback.format_exc()})
'''
def post(code, timeout):
    r = urllib.request.Request('http://localhost:60041/run.json', data=json.dumps({'python': base64.b64encode(code.encode()).decode()}).encode(), headers={'Content-Type': 'application/json'}); return json.loads(urllib.request.urlopen(r, timeout=timeout).read())
def run(src, timeout=600, **kw):
    """runs `src` inside Painter with the keyword arguments as globals and hands back whatever it leaves in `result`"""
    src = '\n'.join(f'{k} = {v!r}' for k, v in kw.items()) + '\n' + PRE + src; b = lambda s: base64.b64encode(s.encode()).decode(); B = "__import__('builtins').__dict__"
    r = post(f"(exec(__import__('base64').b64decode('{b(RUN)}').decode(), {B}) if '_op56' not in {B} else None) or _op56('{b(src)}')", timeout); r = json.loads(r) if isinstance(r, str) else r
    if 'error' in r: sys.exit(f"Painter: {r['error']}")
    return r['ok']
def settle(n, what):
    """meshes load and bakes run behind the answer: wait until `what` texture sets are there and Painter is idle"""
    for _ in range(300):
        time.sleep(2); s = run("result = [sp.project.is_open(), sp.project.is_open() and sp.project.is_busy(), len(ts.all_texture_sets()) if sp.project.is_open() else 0]")
        if s[0] and not s[1] and s[2] == n: return
    sys.exit(f'{what}: Painter never settled')
def library():
    """Painter answers long before it has indexed its own shelves"""
    for _ in range(150):
        if run("result = not any(s.is_crawling() for s in res.Shelves.all()) and len(res.search('grunge')) > 0"): return
        time.sleep(2)
    sys.exit('Painter never finished indexing its library')
PRE = '''
import substance_painter as sp
from substance_painter import layerstack as ls, textureset as ts, resource as res
from substance_painter.baking import BakingParameters
def index(words):                                   # name of every Substance generator Painter can find
    d = {}
    for w in words.split():
        for r in res.search(w):
            u = r.identifier().url()
            if 'SUBSTANCE' in str(r.type()): d.setdefault(u.split('/')[-2], u)
    return d
def P(bits, size): return {'fileFormat': 'png', 'bitDepth': bits, 'dithering': bits == '8', 'paddingAlgorithm': 'infinite', 'sizeLog2': size}
def rgb(n, t='documentMap'): return [{'destChannel': c, 'srcChannel': c, 'srcMapType': t, 'srcMapName': n} for c in 'RGB']
def grey(n, t='documentMap'): return [{'destChannel': 'L', 'srcChannel': 'L', 'srcMapType': t, 'srcMapName': n}]
def export(out, maps, sets, size, bits='8'):           # `bits` holds for the whole export: it overrules the depth of a single map
    maps = [{'fileName': '$textureSet_' + n, 'channels': c, 'parameters': P(bits, size)} for n, c in maps]
    r = sp.export.export_project_textures({'exportShaderParams': False, 'exportPath': out, 'defaultExportPreset': 'op56', 'exportPresets': [{'name': 'op56', 'maps': maps}], 'exportList': [{'rootPath': s} for s in sets], 'exportParameters': [{'parameters': P(bits, size)}]})
    assert 'Success' in str(r.status), r.message
    return sum(len(v) for v in r.textures.values())
'''
def project(mesh, size, n): run("sp.project.create(MESH, settings=sp.project.Settings(normal_map_format=sp.project.NormalMapFormat.OpenGL, tangent_space_mode=sp.project.TangentSpace.PerFragment, default_texture_resolution=SIZE))", MESH=mesh, SIZE=size); settle(n, mesh)
def close(path): run("sp.project.save_as(PATH); sp.project.close()", PATH=path); print('saved', path, flush=True)

TILES = '''
idx = index('grunge noise fibers scratches marble creases'); lost = []
for g, names in zip(SETS, GRUNGE):
    st = ts.Stack.from_name(g)
    for q in list(ls.get_root_layer_nodes(st)): ls.delete_node(q)
    for i, n in enumerate(names.split()):
        ch = getattr(ts.ChannelType, 'User%d' % i)
        if not st.has_channel(ch): st.add_channel(ch, ts.ChannelFormat.L16, n)
        if n not in idx: lost.append(n); continue
        lay = ls.insert_fill(ls.InsertPosition.from_textureset_stack(st)); lay.set_name(n); lay.active_channels = {ch}; lay.set_source(ch, res.ResourceID.from_url(idx[n]))
assert not lost, lost
result = export(OUT, [('U%d' % i, grey('user%d' % i)) for i in range(8)], SETS, 11)
'''
MATS = '''
idx = index('fabric leather metal wood marble paint concrete stone plastic cork clay organic terrazzo paper'); lost = [n for n in NAMES if n not in idx]; assert not lost, lost
for g, n in zip(SETS, NAMES):
    st = ts.Stack.from_name(g)
    for q in list(ls.get_root_layer_nodes(st)): ls.delete_node(q)
    lay = ls.insert_fill(ls.InsertPosition.from_textureset_stack(st)); lay.set_name(n); lay.set_material_source(res.ResourceID.from_url(idx[n]))
result = export(OUT, [('color', rgb('basecolor')), ('rough', grey('roughness')), ('metal', grey('metallic')), ('height', grey('height')), ('normal', rgb('Normal_OpenGL', 'virtualMap'))], SETS, 11)
'''
# distances are in centimetres: occlusion reaches 3 cm, an edge is what turns within 1.6 mm
BAKE = '''
t = ts.all_texture_sets()[0]; bp = BakingParameters.from_texture_set(t); c = bp.common(); A = bp.baker(ts.MeshMapUsage.AO); C = bp.baker(ts.MeshMapUsage.Curvature); bp.set_textureset_enabled(True)
BakingParameters.set({c['LowAsHigh']: True, c['OutputSize']: (12, 12), c['DilationWidth']: 8, A['MaxDistanceRelativeScale']: False, A['MaxDistance']: 3.0, A['MinDistance']: .03, A['NbSecondary']: 128,
    C['MaxDistanceRelativeScale']: False, C['SamplingRadius']: .16, C['NbSecondary']: 64, C['AutoMinMax']: False, C['TonemappingBounds']: (-6.0, 6.0)})
sp.baking.bake_selected_textures_async()
'''
if __name__ == '__main__':
    if run("result = sp.project.is_open()", 10): sys.exit('A project is open in Painter. Save and close it first.')
    for d in ('g2k', 'm2k', 'm2kb', 'atlas'): os.makedirs(f'{K}/{d}', exist_ok=True)
    library()
    if 'tiles' in WANT or 'matter' in WANT:
        project(f'{K}/tiles.fbx', 2048, 8)
        if 'tiles' in WANT: print('tiles', run(TILES, 900, SETS=ALL, GRUNGE=GRUNGE, OUT=f'{K}/g2k'), 'maps', flush=True)
        if 'matter' in WANT:
            for d, names in MATTER.items(): print(d, run(MATS, 900, SETS=ALL, NAMES=names.split(), OUT=f'{K}/{d}'), 'maps', flush=True)
        close(f'{K}/tiles.spp')
    if 'atlas' in WANT:
        project(f'{K}/atlas.fbx', 4096, 1); run(BAKE); settle(1, 'bake')
        print('atlas', run("result = export(OUT, [('ao', grey('ambient_occlusion', 'meshMap')), ('curv', grey('curvature', 'meshMap'))], ['atlas'], 12, '16')", OUT=f'{K}/atlas'), 'maps', flush=True); close(f'{K}/atlas.spp')
