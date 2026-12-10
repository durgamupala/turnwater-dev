# Fetch one Poly Haven model (CC0) as glTF at 1k: python3 polyhaven.py ID OUT_DIR -> OUT_DIR/ID.gltf
import json, os, sys, urllib.request
I, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True); UA = {'User-Agent': 'TidewrightPipelines/1.0'}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
f = json.loads(get('https://api.polyhaven.com/files/' + I))['gltf']['1k']['gltf']
open(os.path.join(O, I + '.gltf'), 'wb').write(get(f['url']))
for rel, inc in f.get('include', {}).items():
  p = os.path.join(O, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(get(inc['url']))
print('PH_DONE', I)
