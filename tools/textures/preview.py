"""Contact sheet of ambientCG 1K colour maps so a human (or I) can pick materials by eye."""
import sys, io, zipfile, urllib.request, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
out, ids = sys.argv[1], sys.argv[2:]
cache = '.cache/tex/preview'; os.makedirs(cache, exist_ok=True)
def get(i):
    p = f'{cache}/{i}.jpg'
    if os.path.exists(p): return p
    try:
        r = urllib.request.Request(f'https://ambientcg.com/get?file={i}_1K-JPG.zip', headers={'User-Agent': 'asset-fetch/1.0'})
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(r, timeout=60).read()))
        n = [n for n in z.namelist() if n.endswith('_Color.jpg') or n.endswith('_Color.png')] or [n for n in z.namelist() if 'Roughness' in n or 'NormalGL' in n]
        Image.open(io.BytesIO(z.read(n[0]))).convert('RGB').resize((320, 320), Image.LANCZOS).save(p, quality=92); return p
    except Exception as e: print(i, e); return None
with ThreadPoolExecutor(8) as ex: ps = list(ex.map(get, ids))
cols = 8; rows = (len(ids) + cols - 1) // cols
S = Image.new('RGB', (cols * 200, rows * 214)); d = ImageDraw.Draw(S)
for k, (i, p) in enumerate(zip(ids, ps)):
    if not p: continue
    x, y = (k % cols) * 200, (k // cols) * 214
    S.paste(Image.open(p).resize((198, 198)), (x, y)); d.text((x + 4, y + 200), i, fill='white')
S.save(out, quality=88)
