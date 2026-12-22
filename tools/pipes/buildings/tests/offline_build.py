# Build any buildings/ builder with no network: Poly Haven lookups are answered with flat 8x8 stand-in textures, so
# tests judge the GEOMETRY exactly as the pipeline builds it. Same idea as offline.py, but takes the builder script by
# name, so a new builder needs no edit here (offline.py keeps its hut/long/tent kinds for the walk-through tests).
#   python offline_build.py -- SCRIPT.py OUT.glb [ARGS ...]      (ARGS after OUT and TEX, as run.sh passes them)
import sys, os, io, json, runpy, urllib.request
A = sys.argv[sys.argv.index('--') + 1:]; SCRIPT, OUT, REST = A[0], os.path.abspath(A[1]), A[2:]
HERE = os.path.dirname(os.path.abspath(__file__)); BLD = os.path.dirname(HERE)
TEX = os.path.join(os.path.dirname(OUT), 'tex_stub'); os.makedirs(TEX, exist_ok=True)
def _jpg(path):
  if os.path.exists(path): return
  import bpy
  im = bpy.data.images.new('stub', 8, 8); im.pixels = [0.5, 0.45, 0.4, 1.0] * 64
  im.filepath_raw = path; im.file_format = 'JPEG'; im.save(); bpy.data.images.remove(im)
def _fake(req, *a, **k):
  url = req.full_url if hasattr(req, 'full_url') else str(req)
  if 'api.polyhaven.com/files/' in url:
    asset = url.rsplit('/', 1)[1]; files = {}
    for k_, key in (('d', 'Diffuse'), ('n', 'nor_gl'), ('r', 'Rough')):
      _jpg(os.path.join(TEX, '%s_%s.jpg' % (asset, k_)))
      files[key] = {r_: {'jpg': {'url': 'stub://%s_%s.jpg' % (asset, k_)}} for r_ in ('1k', '2k')}
    return io.BytesIO(json.dumps(files).encode())
  if url.startswith('stub://'): return io.BytesIO(open(os.path.join(TEX, url[7:]), 'rb').read())
  raise RuntimeError('offline build: no network in tests (%s)' % url[:80])
urllib.request.urlopen = _fake
sys.argv = [SCRIPT, '--', OUT, TEX] + REST
runpy.run_path(os.path.join(BLD, SCRIPT), run_name='__main__')
print('BUILT', SCRIPT, OUT)
