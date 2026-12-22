# Build one plan-built building (house.py, every era: era II farmhouse, granary, workshops ...) with no network: Poly Haven
# lookups are answered with flat 8x8 stand-in textures (as offline_build.py does), so tests judge the GEOMETRY exactly as
# run_houses.sh builds it.
#   python offline_house.py -- OUT.glb ID [SEED] [SPEC.json]      (pip bpy)  or  blender -b -P offline_house.py -- ...
import sys, os, io, json, runpy, urllib.request
A = sys.argv[sys.argv.index('--') + 1:]; OUT, BID = os.path.abspath(A[0]), A[1]; SEED = A[2] if len(A) > 2 else '1'
HERE = os.path.dirname(os.path.abspath(__file__)); BLD = os.path.dirname(HERE)
SPEC = os.path.abspath(A[3]) if len(A) > 3 else os.path.join(BLD, 'buildings.json')
TEX = os.path.join(os.path.dirname(OUT), 'tex_scan' if os.environ.get('OFFLINE_SCANS') == '1' else 'tex_stub2'); os.makedirs(TEX, exist_ok=True)   # tex_stub2: flat normals (15 Dec)
SCANS = os.path.join(BLD, '..', '..', '..', 'public', 'tex', 'pbr')
def _scan(asset, k_, path):
  # OFFLINE_SCANS=1 (as offline.py): the Poly Haven scans the game already ships (public/tex/pbr) for a look preview, no network
  if os.environ.get('OFFLINE_SCANS') != '1' or os.path.exists(path): return os.path.exists(path)
  src = os.path.join(SCANS, '%s_%s.webp' % (asset, {'d': 'd', 'n': 'n', 'r': 'arm'}[k_]))
  if not os.path.exists(src): return False
  from PIL import Image
  im = Image.open(src).convert('RGB')
  if k_ == 'r': im = im.split()[1].convert('RGB')                          # ARM: roughness is the green channel
  im.save(path + '.part.jpg', quality=92); os.replace(path + '.part.jpg', path); return True
# 15 Dec (b3 room shell): the old stand-in was one grey-brown (0.5, 0.45, 0.4) for EVERY map, the normal map too. Read as a
# tangent normal that is (0, -0.1, -0.2): pointing into the surface, so every scanned wall, floor and ceiling rendered
# black in offline interior renders (CPU prechecks judged rooms with black walls). Normal stand-ins are now flat
# (0.5, 0.5, 1), roughness 0.8, and the colour is a plain guess by the asset's name, so offline renders read as a room.
STUB_RGB = (('plaster', (0.8, 0.77, 0.7)), ('stucco', (0.82, 0.8, 0.74)), ('whitewash', (0.84, 0.82, 0.77)), ('clay_plaster', (0.6, 0.48, 0.36)),
            ('plank', (0.42, 0.3, 0.2)), ('wood', (0.36, 0.25, 0.16)), ('pine', (0.55, 0.42, 0.28)), ('slate', (0.3, 0.31, 0.32)), ('tile', (0.62, 0.6, 0.56)),
            ('brick', (0.5, 0.3, 0.22)), ('mud', (0.42, 0.33, 0.24)), ('thatch', (0.52, 0.42, 0.26)), ('stone', (0.55, 0.53, 0.48)), ('sandstone', (0.7, 0.64, 0.52)),
            ('cobble', (0.45, 0.44, 0.42)), ('path', (0.45, 0.4, 0.33)), ('bark', (0.3, 0.24, 0.18)), ('laminate', (0.6, 0.48, 0.34)), ('concrete', (0.6, 0.6, 0.58)))
def _jpg(path):
  if os.path.exists(path): return
  import bpy
  base = os.path.basename(path); k_ = base.rsplit('_', 1)[1].split('.')[0]
  if k_ == 'n': px = (0.5, 0.5, 1.0)
  elif k_ == 'r': px = (0.8, 0.8, 0.8)
  else: px = next((c for key, c in sorted(STUB_RGB, key=lambda kc: -len(kc[0])) if key in base), (0.5, 0.45, 0.4))
  im = bpy.data.images.new('stub', 8, 8); im.pixels = [px[0], px[1], px[2], 1.0] * 64
  im.filepath_raw = path + '.part.jpg'; im.file_format = 'JPEG'; im.save(); bpy.data.images.remove(im)
  os.replace(path + '.part.jpg', path)   # parallel builds share tex_stub: never read a half-written stand-in
def _fake(req, *a, **k):
  url = req.full_url if hasattr(req, 'full_url') else str(req)
  if 'api.polyhaven.com/files/' in url:
    asset = url.rsplit('/', 1)[1]; files = {}
    for k_, key in (('d', 'Diffuse'), ('n', 'nor_gl'), ('r', 'Rough')):
      _scan(asset, k_, os.path.join(TEX, '%s_%s.jpg' % (asset, k_))) or _jpg(os.path.join(TEX, '%s_%s.jpg' % (asset, k_)))
      files[key] = {r_: {'jpg': {'url': 'stub://%s_%s.jpg' % (asset, k_)}} for r_ in ('1k', '2k')}
    return io.BytesIO(json.dumps(files).encode())
  if 'api.polyhaven.com/info/' in url: return io.BytesIO(b'{}')
  if url.startswith('stub://'): return io.BytesIO(open(os.path.join(TEX, url[7:]), 'rb').read())
  raise RuntimeError('offline build: no network in tests (%s)' % url[:80])
urllib.request.urlopen = _fake
sys.argv = ['house.py', '--', SPEC, BID, OUT, TEX, str(SEED)]
runpy.run_path(os.path.join(BLD, 'house.py'), run_name='__main__')
print('BUILT', BID, SEED, OUT)
