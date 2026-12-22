"""Downloads every scan and photograph the textures, the sculpture and the lighting start from, each into a directory of its own under .cache/dl.
   python tools/fetch.py          (about 3 GB; what is already there is checked and kept)
     ambientCG    stone, wood, cloth, leaf and plaster scans          CC0
     Poly Haven   sky and studio HDRIs, chandelier, furniture         CC0
     SMK          Royal Cast Collection, laser-scanned plaster casts  public domain
   MIDI files from Mutopia are the one thing to fetch by hand (into .cache/midi)."""
import concurrent.futures as cf, hashlib, io, json, os, sys, urllib.request, zipfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.cache', 'dl')); UA = {'User-Agent': 'asset-fetch/1.0'}
ACG = 'Marble007 Marble009 Marble012 Marble014 Marble016 Marble022 Marble026 Travertine014 Carpet013 Foil002 Leather026 Metal048C Plaster006 Wood066 Wood094 Wood095'.split()
HDRI = dict(gothic_manor_01='8k', sunset_fairway='8k', studio_small_09='4k')
MODELS = 'Chandelier_03 brass_candleholders ClassicConsole_01 GreenChair_01 brass_vase_03'.split()
SMK = 'KAS726 KAS252 KAS35 KAS199 KAS255 KAS633 KAS629 KAS838 KAS210 KAS607 KAS2042'.split()

def req(u, t=60): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t)
def api(u): return json.loads(req(u).read())
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def get(url, path, want=None):
    """to a side file first, so that a broken download never passes for a finished one"""
    if os.path.exists(path) and os.path.getsize(path) and (not want or md5(path) == want): return path, 'have'
    os.makedirs(os.path.dirname(path), exist_ok=True); err = None
    for _ in range(4):
        try:
            with req(url, 120) as r, open(path + '.part', 'wb') as f:
                for b in iter(lambda: r.read(1 << 20), b''): f.write(b)
            if want and md5(path + '.part') != want: raise IOError('checksum differs')
            os.replace(path + '.part', path); return path, f'{os.path.getsize(path) / 1048576:.1f} MB'
        except Exception as e: err = e
    return path, f'FAILED {err}'
def scan(n):
    """an ambientCG set, 2K; only the pictures are unpacked, under their bare names"""
    d = f'{ROOT}/acg/{n}'
    if os.path.isdir(d) and sum(f.endswith('.jpg') for f in os.listdir(d)) > 2: return d, 'have'
    try:
        z = zipfile.ZipFile(io.BytesIO(req(f'https://ambientcg.com/get?file={n}_2K-JPG.zip', 180).read())); os.makedirs(d, exist_ok=True); k = 0
        for i in z.infolist():
            f = os.path.basename(i.filename)
            if f.lower().endswith(('.jpg', '.png')) and i.file_size < 8e7 and 'NormalDX' not in f: open(f'{d}/{f}', 'wb').write(z.read(i)); k += 1
        return d, f'{k} maps'
    except Exception as e: return d, f'FAILED {e}'

def jobs():
    for s, res in HDRI.items(): f = api('https://api.polyhaven.com/files/' + s)['hdri'][res]['hdr']; yield get, f['url'], f'{ROOT}/hdri/{s}/{s}_{res}.hdr', f.get('md5')
    for s in MODELS:
        f = api('https://api.polyhaven.com/files/' + s)['gltf']['2k']['gltf']; b = f'{ROOT}/models/{s}'; yield get, f['url'], f'{b}/{s}.gltf', f.get('md5')
        for rel, g in f['include'].items():
            rel = rel.replace('\\', '/'); assert '..' not in rel and not rel.startswith('/') and ':' not in rel, rel; yield get, g['url'], f'{b}/{rel}', g.get('md5')
    for k in SMK:
        o = next(x for x in api('https://api.smk.dk/api/v1/art?object_number=' + k)['items'] if x['object_number'] == k); assert o['public_domain'], k
        yield get, next(x['url'] for x in o['files_3D'] if x['url'].endswith('_small.stl')), f'{ROOT}/scan/{k}/{k}.stl'
    for n in ACG: yield scan, n

if __name__ == '__main__':
    bad = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for f in cf.as_completed([ex.submit(*j) for j in jobs()]): p, r = f.result(); bad += r.startswith('FAILED'); print(os.path.relpath(p, ROOT).replace('\\', '/'), r, flush=True)
    sys.exit(f'{bad} downloads failed' if bad else 0)
