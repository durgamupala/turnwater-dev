# Materials pipeline: real photo-scanned PBR sets (Poly Haven CC0; ambientCG CC0 from the pod) -> game web textures.
# For each set: albedo (sRGB) _d, OpenGL normal _n, packed AO/roughness/metal _arm, all webp at SIZE (default 1024),
# plus the source's own preview photo as the quality-check reference.
#   python3 fetch.py LIST.json OUT_DIR [SIZE]
import json, os, sys, io, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import patches
from PIL import Image
L = json.load(open(sys.argv[1])); OUT = sys.argv[2]; S = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
os.makedirs(OUT, exist_ok=True); os.makedirs(OUT + '/ref', exist_ok=True)
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tidewright-pipeline'}), timeout=120).read()
done = []
for m in L['materials']:
  i = m['id']; size = m.get('size', S)
  if all(os.path.exists('%s/%s_%s.webp' % (OUT, i, k)) for k in ('d', 'n', 'arm')):
    pa = patches.measure_file('%s/%s_d.webp' % (OUT, i))[1]
    if pa <= patches.PATCH_MAX or m.get('allow_patches'): done.append(i); continue
    print('PATCH FAIL %s patches %.3f (cached): dropped' % (i, pa), flush=True); continue
  f = json.loads(get('https://api.polyhaven.com/files/' + i)); res = '2k' if size <= 2048 else '4k'
  maps = {'d': f['Diffuse'][res]['jpg']['url'], 'n': f['nor_gl'][res]['jpg']['url'], 'arm': f['arm'][res]['jpg']['url']}
  ims = {k: Image.open(io.BytesIO(get(u))).convert('RGB') for k, u in maps.items()}
  # white-patch gate (qa/patches.py): a scan with pale blotches (lichen, bleached streaks) repeats them on every tile
  import numpy as np
  b, pa = patches.measure(patches.srgb2lin(np.asarray(ims['d'].resize((512, 512)), np.float32) / 255.))
  if pa > patches.PATCH_MAX and not m.get('allow_patches'):
    print('PATCH FAIL %s blotch %.3f patches %.3f: pick another scan' % (i, b, pa), flush=True); continue
  for k, im in ims.items():
    sz = size // 2 if k == 'arm' else size
    im = im.resize((sz, sz), Image.LANCZOS)
    im.save('%s/%s_%s.webp' % (OUT, i, k), quality=84 if k == 'd' else 90, method=6)
  try: open('%s/ref/%s.png' % (OUT, i), 'wb').write(get('https://cdn.polyhaven.com/asset_img/thumbs/%s.png?width=512&height=512' % i))
  except Exception as e: print('no ref', i, e)
  done.append(i); print('OK', i, flush=True)
json.dump({'size': S, 'materials': done, 'source': 'Poly Haven (CC0 1.0)'}, open(OUT + '/materials.json', 'w'), indent=1)
