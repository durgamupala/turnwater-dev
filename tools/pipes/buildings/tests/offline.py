# Build one era I building with no network: Poly Haven lookups are answered locally with flat 8x8 stand-in textures,
# so CI tests the GEOMETRY (walls, door, floor) exactly as the pipeline builds it, without downloads.
#   python offline.py -- KIND OUT.glb SEED [SIZE ...]      KIND = hut | long | tent | rock  (same args as run.sh)
# Runs with Blender's Python module (pip bpy) or `blender -b -P offline.py -- ...`.
import sys, os, io, json, runpy, urllib.request
A = sys.argv[sys.argv.index('--') + 1:]; KIND, OUT, REST = A[0], os.path.abspath(A[1]), A[2:]
HERE = os.path.dirname(os.path.abspath(__file__)); BLD = os.path.dirname(HERE)
SCRIPT = {'hut': 'hut.py', 'long': 'longhouse.py', 'tent': 'tent.py', 'rock': 'rock_shelter.py'}[KIND]
TEX = os.path.join(os.path.dirname(OUT), 'tex_scan' if os.environ.get('OFFLINE_SCANS') == '1' else 'tex_stub'); os.makedirs(TEX, exist_ok=True)
_real = urllib.request.urlopen
def _jpg(path):
  if os.path.exists(path): return
  import bpy
  im = bpy.data.images.new('stub', 8, 8); im.pixels = [0.5, 0.45, 0.4, 1.0] * 64
  im.filepath_raw = path; im.file_format = 'JPEG'; im.save(); bpy.data.images.remove(im)
SCANS = os.path.join(BLD, '..', '..', '..', 'public', 'tex', 'pbr')
def _scan(asset, k_, path):
  # OFFLINE_SCANS=1: use the real Poly Haven scans the game already ships (public/tex/pbr) for a look preview, no network
  if os.environ.get('OFFLINE_SCANS') != '1' or os.path.exists(path): return os.path.exists(path)
  src = os.path.join(SCANS, '%s_%s.webp' % (asset, {'d': 'd', 'n': 'n', 'r': 'arm'}[k_]))
  if not os.path.exists(src): return False
  from PIL import Image
  im = Image.open(src).convert('RGB')
  if k_ == 'r': im = im.split()[1].convert('RGB')                          # ARM: roughness is the green channel
  im.save(path, quality=92); return True
def _fake(req, *a, **k):
  url = req.full_url if hasattr(req, 'full_url') else str(req)
  if 'api.polyhaven.com/files/' in url:
    asset = url.rsplit('/', 1)[1]; files = {}
    for k_, key in (('d', 'Diffuse'), ('n', 'nor_gl'), ('r', 'Rough')):
      _scan(asset, k_, os.path.join(TEX, '%s_%s.jpg' % (asset, k_))) or _jpg(os.path.join(TEX, '%s_%s.jpg' % (asset, k_)))
      files[key] = {'1k': {'jpg': {'url': 'stub://%s_%s.jpg' % (asset, k_)}}, '2k': {'jpg': {'url': 'stub://%s_%s.jpg' % (asset, k_)}}}
    return io.BytesIO(json.dumps(files).encode())
  if url.startswith('stub://'): return io.BytesIO(open(os.path.join(TEX, url[7:]), 'rb').read())
  raise RuntimeError('offline build: no network in tests (%s)' % url[:80])
urllib.request.urlopen = _fake
sys.argv = [SCRIPT, '--', OUT, TEX] + REST
runpy.run_path(os.path.join(BLD, SCRIPT), run_name='__main__')
print('BUILT', KIND, OUT)
