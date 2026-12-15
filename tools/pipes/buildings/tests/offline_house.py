# Build one plan-built building (house.py, every era: era II farmhouse, granary, workshops ...) with no network: Poly Haven
# lookups are answered with flat 8x8 stand-in textures (as offline_build.py does), so tests judge the GEOMETRY exactly as
# run_houses.sh builds it.
#   python offline_house.py -- OUT.glb ID [SEED] [SPEC.json]      (pip bpy)  or  blender -b -P offline_house.py -- ...
import sys, os, io, json, runpy, urllib.request
A = sys.argv[sys.argv.index('--') + 1:]; OUT, BID = os.path.abspath(A[0]), A[1]; SEED = A[2] if len(A) > 2 else '1'
HERE = os.path.dirname(os.path.abspath(__file__)); BLD = os.path.dirname(HERE)
SPEC = os.path.abspath(A[3]) if len(A) > 3 else os.path.join(BLD, 'buildings.json')
TEX = os.path.join(os.path.dirname(OUT), 'tex_scan' if os.environ.get('OFFLINE_SCANS') == '1' else 'tex_stub'); os.makedirs(TEX, exist_ok=True)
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
def _jpg(path):
  if os.path.exists(path): return
  import bpy
  im = bpy.data.images.new('stub', 8, 8); im.pixels = [0.5, 0.45, 0.4, 1.0] * 64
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
