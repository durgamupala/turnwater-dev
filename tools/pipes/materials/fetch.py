# Materials pipeline: real photo-scanned PBR sets (Poly Haven CC0; ambientCG CC0 from the pod) -> game web textures.
# For each set: albedo (sRGB) _d, OpenGL normal _n, packed AO/roughness/metal _arm, all webp at SIZE (default 1024),
# plus the source's own preview photo as the quality-check reference.
#   python3 fetch.py LIST.json OUT_DIR [SIZE]
import json, os, sys, io, urllib.request
from PIL import Image
L = json.load(open(sys.argv[1])); OUT = sys.argv[2]; S = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
os.makedirs(OUT, exist_ok=True); os.makedirs(OUT + '/ref', exist_ok=True)
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tidewright-pipeline'}), timeout=120).read()
done = []
for m in L['materials']:
  i = m['id']; size = m.get('size', S)
  if all(os.path.exists('%s/%s_%s.webp' % (OUT, i, k)) for k in ('d', 'n', 'arm')): done.append(i); continue
  f = json.loads(get('https://api.polyhaven.com/files/' + i)); res = '2k' if size <= 2048 else '4k'
  maps = {'d': f['Diffuse'][res]['jpg']['url'], 'n': f['nor_gl'][res]['jpg']['url'], 'arm': f['arm'][res]['jpg']['url']}
  for k, u in maps.items():
    sz = size // 2 if k == 'arm' else size
    im = Image.open(io.BytesIO(get(u))).convert('RGB').resize((sz, sz), Image.LANCZOS)
    im.save('%s/%s_%s.webp' % (OUT, i, k), quality=84 if k == 'd' else 90, method=6)
  try: open('%s/ref/%s.png' % (OUT, i), 'wb').write(get('https://cdn.polyhaven.com/asset_img/thumbs/%s.png?width=512&height=512' % i))
  except Exception as e: print('no ref', i, e)
  done.append(i); print('OK', i, flush=True)
json.dump({'size': S, 'materials': done, 'source': 'Poly Haven (CC0 1.0)'}, open(OUT + '/materials.json', 'w'), indent=1)
