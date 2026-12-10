# People pipeline, clothing step: give stylised outfit textures real material detail from photo scans.
# The outfit atlas is split by look (metal from ORM.blue, leather = warm low-saturation browns, cloth = the rest);
# each gets the matching Poly Haven scan (CC0) tiled at true weave/grain size: albedo picks up the scan's
# high-frequency light/dark, the normal map gets the scan's normal blended in (reoriented normal mapping).
#   python3 detail.py BASECOLOR NORMAL ORM OUT_PREFIX [TILES] [ERA_TINT hex] [OUT_SIZE]
# Writes OUT_PREFIX_d.png / _n.png at OUT_SIZE (default 2048). Scan sets come from the materials pipeline folder.
import sys, os, io, json, urllib.request
import numpy as np
from PIL import Image
BC, NM, ORM, OUT = sys.argv[1:5]; TILES = float(sys.argv[5]) if len(sys.argv) > 5 else 22
TINT = sys.argv[6] if len(sys.argv) > 6 and sys.argv[6] != '-' else None; OS = int(sys.argv[7]) if len(sys.argv) > 7 else 2048
CACHE = '/tmp/scan_cache'; os.makedirs(CACHE, exist_ok=True)
def scan(i, k):
  p = '%s/%s_%s.png' % (CACHE, i, k)
  if not os.path.exists(p):
    f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + i, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
    u = f['Diffuse' if k == 'd' else 'nor_gl']['1k']['jpg']['url']
    Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tidewright-pipeline'}), timeout=120).read())).convert('RGB').save(p)
  return np.asarray(Image.open(p), np.float32) / 255
def tile(a, size, reps):
  t = int(round(size / reps)); im = Image.fromarray((a * 255).astype(np.uint8)).resize((t, t), Image.LANCZOS)
  n = int(np.ceil(size / t)); big = np.tile(np.asarray(im, np.float32) / 255, (n, n, 1)); return big[:size, :size]
bc = np.asarray(Image.open(BC).convert('RGB'), np.float32) / 255; S = bc.shape[0]
nm = np.asarray(Image.open(NM).convert('RGB').resize((S, S)), np.float32) / 255
orm = np.asarray(Image.open(ORM).convert('RGB').resize((S, S)), np.float32) / 255
import colorsys
mx = bc.max(-1); mn = bc.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-4)
r, g, b = bc[..., 0], bc[..., 1], bc[..., 2]
metal = orm[..., 2] > 0.5
leather = (~metal) & (r > g) & (g >= b * 0.9) & (sat > 0.25) & (sat < 0.75) & (mx < 0.75)
cloth = (~metal) & (~leather)
out_d = bc.copy(); out_n = nm.copy()
from PIL import ImageFilter
def soft(m): return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(S / 400)), np.float32)[..., None] / 255
wc, wl = soft(cloth), soft(leather)
for mask, w, sid, reps, amt, nstr in ((cloth, wc, 'hessian_230', TILES * 0.6, 0.38, 1.6), (leather, wl, 'brown_leather', TILES * 0.4, 0.30, 1.4)):
  d = tile(scan(sid, 'd'), S, reps); l = d.mean(-1)
  blur = np.asarray(Image.fromarray((l * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(S / reps / 6)), np.float32) / 255
  hp = (l - blur); hp = hp / (np.abs(hp).mean() * 4 + 1e-4)          # normalised high-pass, about -1..1
  mul = 1 + amt * np.clip(hp, -1, 1)
  out_d = out_d * (1 - w) + np.clip(bc * mul[..., None], 0, 1) * w
  dn = tile(scan(sid, 'n'), S, reps) * 2 - 1; dn[..., :2] *= nstr
  t = nm * 2 - 1; t[..., 2] += 1; u = dn * np.array([-1, -1, 1], np.float32)
  rn = t * (t * u).sum(-1, keepdims=True) / t[..., 2:3] - u      # reoriented normal mapping
  rn /= np.linalg.norm(rn, axis=-1, keepdims=True) + 1e-6
  out_n = out_n * (1 - w) + (rn * 0.5 + 0.5) * w
if TINT:
  c = int(TINT, 16); tc = np.array([((c >> s) & 255) / 255 for s in (16, 8, 0)], np.float32)
  out_d[cloth] = np.clip(out_d[cloth] * tc * 1.6, 0, 1)
Image.fromarray((out_d * 255 + .5).astype(np.uint8)).resize((OS, OS), Image.LANCZOS).save(OUT + '_d.png')
Image.fromarray((out_n * 255 + .5).astype(np.uint8)).resize((OS, OS), Image.LANCZOS).save(OUT + '_n.png')
print('DETAIL_OK', OUT, 'cloth %.0f%% leather %.0f%% metal %.0f%%' % (cloth.mean() * 100, leather.mean() * 100, metal.mean() * 100))
