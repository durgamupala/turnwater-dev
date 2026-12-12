# Fetch one Poly Haven model (CC0) as glTF WITH its leaf/petal cut-outs.
#   python3 phfetch.py ID OUT_DIR [RES=1k]  -> OUT_DIR/ID.gltf
# Why (11 Dec): Poly Haven's glTF downloads point the base colour at the diffuse JPG; the cut-out lives in a separate
# alpha map (the image is named "<diff>-<alpha>", e.g. tree_small_02_leaves_diff-tree_small_02_leaves_alpha) that
# the glTF never references. Imported as-is, every leaf card, grass blade and petal renders as its full rectangle
# (black or green surround). Here the alpha map is fetched and merged into an RGBA PNG base colour.
import json, os, sys, io, urllib.request
from PIL import Image
I, O = sys.argv[1], sys.argv[2]; RES = sys.argv[3] if len(sys.argv) > 3 else '1k'; os.makedirs(O, exist_ok=True)
UA = {'User-Agent': 'TidewrightPipelines/1.0'}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read()
F = json.loads(get('https://api.polyhaven.com/files/' + I)); f = F['gltf'][RES]['gltf']
gp = os.path.join(O, I + '.gltf'); open(gp, 'wb').write(get(f['url']))
for rel, inc in f.get('include', {}).items():
  p = os.path.join(O, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
  if not os.path.exists(p): open(p, 'wb').write(get(inc['url']))
g = json.load(open(gp)); n = 0
# 12 Dec: newer scans name the map 'opacity' (periwinkle_plant_diff-periwinkle_plant_opacity), and some MASK materials
# point at a plain diffuse with no hint at all (shrub_02): use the asset's own alpha/opacity map for those
masked = {m['pbrMetallicRoughness']['baseColorTexture']['index'] for m in g.get('materials', [])
          if m.get('alphaMode') in ('MASK', 'BLEND') and m.get('pbrMetallicRoughness', {}).get('baseColorTexture')}
masked = {g['textures'][t]['source'] for t in masked}
for ii, im in enumerate(g.get('images', [])):
  nm = im.get('name', '')
  if '-' in nm and nm.endswith(('alpha', 'opacity')):
    a = nm.split('-', 1)[1]; key = a[len(I) + 1:] if a.startswith(I + '_') else a
    key = next((k for k in F if k.lower() == key.lower()), None)
  elif ii in masked and '-' not in nm:
    key = next((k for k in F if k.lower() in ('alpha', 'opacity')), None)
    if not key: continue
  else: continue
  if not key: print('PH_ALPHA_MISSING', I, nm); continue
  amap = Image.open(io.BytesIO(get(F[key][RES]['png']['url']))).convert('L')
  dp = os.path.join(O, im['uri']); d = Image.open(dp).convert('RGB')
  if amap.size != d.size: amap = amap.resize(d.size, Image.LANCZOS)
  d.putalpha(amap); new = im['uri'].rsplit('.', 1)[0] + '_rgba.png'; d.save(os.path.join(O, new))
  im['uri'] = new; im['mimeType'] = 'image/png'; n += 1
  import numpy as _n; cut = float((_n.asarray(amap) < 128).mean())
  print('PH_ALPHA', I, nm, 'cut share %.2f' % cut)
for m in g.get('materials', []):   # cut-out maps are masks: BLEND sorts badly in game and blurs edges
  if m.get('alphaMode') == 'BLEND': m['alphaMode'] = 'MASK'; m['alphaCutoff'] = 0.5
json.dump(g, open(gp, 'w'))
print('PH_DONE', I, 'alpha maps merged', n)
