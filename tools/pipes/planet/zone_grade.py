# Per-climate-zone land colour grade (20 Dec): moves each Koppen zone's mean luma/green excess onto the Earth zone values
# that surface.py's gate measured (backs them out of RESULTS/maps/surface_gate.json), smooth zone weights, seas untouched.
# Use when surface_gate biomes FIX on colour only: python3 zone_grade.py RESULTS OUTMAPS [strength 1.0]; then export.py.
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); import climate as CL, biome_gates as BG
R = sys.argv[1]; OUT = sys.argv[2]; STRENGTH = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
gate = json.load(open(R + '/maps/surface_gate.json'))
alb = np.asarray(Image.open(R + '/maps/veyra_albedo_8192.jpg').convert('RGB'), np.float32) / 255; H, W = alb.shape[:2]
h2 = np.load(R + '/maps/climate_2048.npz')['height']
h1 = np.asarray(Image.fromarray(h2).resize((1024, 512), Image.BILINEAR), np.float32); C = CL.climate(h1); K = C['koppen']
lat = CL.lat_of(K.shape[0])
dn = lambda img: np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((K.shape[1], K.shape[0]), Image.BOX), np.float32) / 255
vs = BG.zone_stats(dn(alb), K, lat)
print('mine shares', {k: round(v[0], 3) for k, v in vs.items()}, 'pod', {k: v['share'] for k, v in gate['biomes'].items()})
es = {k: (v[0], vs[k][1] / (1 + gate['biomes'][k]['luma_rel']), vs[k][2] - gate['biomes'][k]['green_diff']) for k, v in vs.items() if k in gate['biomes']}
print('earth', {k: (round(v[1], 3), round(v[2], 4)) for k, v in es.items()})
# smooth per-zone weights at 1024, then a scale/green field, upsampled
sc = np.zeros(K.shape, np.float32); gs = np.zeros(K.shape, np.float32); wsum = np.zeros(K.shape, np.float32)
for kk, nm in BG.NAMES.items():
  if nm not in es: continue
  w = ndimage.gaussian_filter((K == kk).astype(np.float32), 2.0, mode=('nearest', 'wrap'))
  s = 1 + STRENGTH * (es[nm][1] / vs[nm][1] - 1); g = STRENGTH * (es[nm][2] - vs[nm][2])
  sc += w * s; gs += w * g; wsum += w
other = np.clip(1 - wsum, 0, 1); tot = wsum + other
sc = (sc + other) / tot; gs = gs / tot
up = lambda a: np.asarray(Image.fromarray(a).resize((W, H), Image.BICUBIC), np.float32)
SC, GS = up(sc), up(gs)
# solve exactly: iterate the zone means at gate resolution (dn of graded image) a couple of times
out = alb * SC[..., None]
out[..., 1] += 2 / 3 * GS; out[..., 0] -= GS / 3; out[..., 2] -= GS / 3
# keep seas untouched: land = 1 - sea (R of the export mask)
land = 1 - np.asarray(Image.open(R + '/maps/veyra_mask_4096.webp').convert('RGB').getchannel(0).resize((W, H), Image.BILINEAR), np.float32) / 255
out = np.clip(alb + (out - alb) * land[..., None], 0, 1)
v2 = BG.zone_stats(dn(out), K, lat); res = BG.judge(es, v2); print('after', json.dumps(res))
# whole-land brightness (gate: land below 60 deg, vs Earth)
lat_px = (0.5 - (np.arange(H) + 0.5) / H) * 180; lm = (land > 0.5) & (np.abs(lat_px)[:, None] < 60)
b0 = alb.mean(-1)[lm].mean(); b1 = out.mean(-1)[lm].mean(); e = b0 / (1 + gate['land_vs_earth']['brightness'])
mx, mn = out.max(-1), out.min(-1); sat1 = ((mx - mn) / np.maximum(mx, 1e-4))[lm].mean(); mx, mn = alb.max(-1), alb.min(-1); sat0 = ((mx - mn) / np.maximum(mx, 1e-4))[lm].mean()
es_sat = sat0 / (1 + gate['land_vs_earth']['saturation'])
print('land brightness rel before %+.3f after %+.3f; sat rel before %+.3f after %+.3f' % (b0 / e - 1, b1 / e - 1, sat0 / es_sat - 1, sat1 / es_sat - 1))
import os; os.makedirs(OUT, exist_ok=True)
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(OUT + '/veyra_albedo_8192.jpg', quality=95)
json.dump({'strength': STRENGTH, 'after': res}, open(OUT + '/grade.json', 'w'), indent=1)
