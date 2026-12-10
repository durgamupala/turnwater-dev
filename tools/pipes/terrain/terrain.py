# Terrain pipeline: a playable region of Veyra with REAL landforms. Veyra's own planet heightmap says what kind of
# land is here (height, relief, latitude, coast); a real Earth elevation tile with the same signature supplies the
# detail that only real erosion makes (valleys, drainage, cliffs, terraces). Copernicus GLO-30 DEM (free, open,
# commercial use allowed with attribution "produced using Copernicus WorldDEM-30") from the AWS open-data bucket.
#   python3 terrain.py LAT LON SIZE_KM OUT_DIR [RES]      (run on a pod: the bucket is not reachable from the dev box)
# LAT/LON = a real place whose landform fits the Veyra region (chosen by match.py from the planet maps).
# Outputs: height.png (16-bit, metres = h/65535*range + min), terrain.json, layers.png (R meadow, G dry grass,
# B mud/riverbank, A rock) for the ground shader + scatter, rivers.png (flow), gate in terrain.json.
import sys, os, json, math, io, urllib.request
import numpy as np
from PIL import Image
from scipy import ndimage
LAT, LON, KM, OUT = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; RES = int(sys.argv[5]) if len(sys.argv) > 5 else 1025
os.makedirs(OUT, exist_ok=True); CACHE = '/workspace/dem' if os.path.isdir('/workspace') else '/tmp/dem'; os.makedirs(CACHE, exist_ok=True)
def tile(lat, lon):
  la, lo = math.floor(lat), math.floor(lon)
  n = 'Copernicus_DSM_COG_10_%s%02d_00_%s%03d_00_DEM' % ('N' if la >= 0 else 'S', abs(la), 'E' if lo >= 0 else 'W', abs(lo))
  p = os.path.join(CACHE, n + '.tif')
  if not os.path.exists(p):
    u = 'https://copernicus-dem-30m.s3.amazonaws.com/%s/%s.tif' % (n, n)
    open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tidewright-pipeline'}), timeout=300).read())
  import tifffile                                   # COG float32 with predictor: PIL cannot read it
  return np.asarray(tifffile.imread(p), np.float32), la, lo
def sample(lat0, lon0, km, res):
  # metres grid centred on (lat0, lon0); bilinear from the 1-arcsecond tiles (fetch as many as the box touches)
  half = km / 2; ys = np.linspace(half, -half, res); xs = np.linspace(-half, half, res); X, Y = np.meshgrid(xs, ys)
  lat = lat0 + Y / 111.32; lon = lon0 + X / (111.32 * math.cos(math.radians(lat0)))
  out = np.zeros_like(X); tiles = {}
  for la in range(math.floor(lat.min()), math.floor(lat.max()) + 1):
    for lo in range(math.floor(lon.min()), math.floor(lon.max()) + 1):
      try: tiles[(la, lo)] = tile(la + 0.5, lo + 0.5)[0]
      except Exception as e: print('no DEM tile', la, lo, e); tiles[(la, lo)] = None
  for (la, lo), a in tiles.items():
    m = (np.floor(lat) == la) & (np.floor(lon) == lo)
    if a is None or not m.any(): continue
    h, w = a.shape; fy = (la + 1 - lat[m]) * (h - 1); fx = (lon[m] - lo) * (w - 1)
    out[m] = ndimage.map_coordinates(a, [fy, fx], order=1, mode='nearest')
  return out
h = sample(LAT, LON, KM, RES); cell = KM * 1000 / (RES - 1)
# land cover from the surface model itself: DSM minus its own ground estimate = canopy height. Today's woods are
# where canopy stands 3+ m; era I is wilder (no fields): woods spread from those cores over wet, sheltered ground.
ground_est = ndimage.grey_opening(h, size=max(3, int(60 / cell)))
ground_est = ndimage.gaussian_filter(ground_est, max(1.0, 20 / cell))
canopy = np.clip(h - ground_est, 0, 40)
# GLO-30 is a surface model at 30 m: trees, hedges and roofs sit on it as steps, and upsampling makes stairs.
# Keep the landform (blur to ~30 m), then add natural sub-30 m relief (fbm, ~1 m) the DEM cannot resolve.
h = ndimage.gaussian_filter(h, max(1.0, 30.0 / cell * 0.9), mode='nearest')
rng_ = np.random.default_rng(1209); fb = np.zeros_like(h); amp = 1.0
for oc in range(5):
  nn = ndimage.zoom(rng_.standard_normal((8 * 2 ** oc, 8 * 2 ** oc)), RES / (8 * 2 ** oc), order=3)[:RES, :RES]; fb += nn * amp; amp *= 0.55
h = h + fb / np.abs(fb).max() * 1.2
# hydrology: fill pits a little, D8-ish flow accumulation via steepest descent on a smoothed copy
# priority-flood pit filling (Barnes 2014): a DSM has trees and noise that trap water in tiny pits, so without it
# no river ever forms. Fill each pit to its spill height plus a tiny gradient so flow keeps moving.
import heapq
def fill(z):
  Hh, Ww = z.shape; out = z.copy(); seen = np.zeros(z.shape, bool); pq = []
  for y in range(Hh):
    for x in (0, Ww - 1): heapq.heappush(pq, (out[y, x], y, x)); seen[y, x] = True
  for x in range(Ww):
    for y in (0, Hh - 1):
      if not seen[y, x]: heapq.heappush(pq, (out[y, x], y, x)); seen[y, x] = True
  eps = 1e-3
  while pq:
    v, y, x = heapq.heappop(pq)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
      yy, xx = y + dy, x + dx
      if 0 <= yy < Hh and 0 <= xx < Ww and not seen[yy, xx]:
        seen[yy, xx] = True
        if out[yy, xx] <= v: out[yy, xx] = v + eps
        heapq.heappush(pq, (out[yy, xx], yy, xx))
  return out
hs = fill(ndimage.gaussian_filter(h, 1.0)); order = np.argsort(-hs, axis=None); acc = np.ones(hs.size, np.float32)
H, W = hs.shape; flat = hs.ravel()
nbr = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
for idx in order:
  y, x = divmod(int(idx), W); best = None; bd = 0
  for dy, dx in nbr:
    yy, xx = y + dy, x + dx
    if 0 <= yy < H and 0 <= xx < W:
      d = (flat[idx] - flat[yy * W + xx]) / math.hypot(dy, dx)
      if d > bd: bd, best = d, yy * W + xx
  if best is not None: acc[best] += acc[idx]
acc = acc.reshape(H, W); cat = acc * cell * cell / 1e6                                         # upstream catchment, km2
river = np.clip(np.log10(np.maximum(cat, 1e-4) / 0.05) / 2.0, 0, 1)    # 0.05 km2 -> 0 (rill) ... 5 km2 -> 1 (stream)
gy, gx = np.gradient(h, cell); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
rel = h - ndimage.gaussian_filter(h, 6)
rock = np.clip((slope - 30) / 12, 0, 1)
mud = np.clip(river * 1.4 - 0.5, 0, 1) * (1 - rock)
dry = np.clip((rel + 4) / 10, 0, 1) * (1 - rock) * (1 - mud) * 0.6           # ridges and convex ground dry out
meadow = np.clip(1 - rock - mud - dry, 0, 1) * np.clip(1 - (slope - 18) / 15, 0, 1)
lay = np.stack([meadow, dry, mud, rock], -1)
ERA = os.environ.get('ERA', 'I')
woods_now = ndimage.gaussian_filter((canopy > 3).astype(np.float32), 1.5)
wild = ndimage.gaussian_filter(np.random.default_rng(7).random(h.shape).astype(np.float32), 18 / max(cell, 1) * 4)
wild = (wild - wild.mean()) / (wild.std() + 1e-6)
shelter = np.clip(-rel / 6, -1, 1)                                   # hollows and valley sides hold trees
woods = np.clip(woods_now * 1.5 + (0.35 * wild + 0.3 * shelter + 0.25 * river - 0.15) * (1.0 if ERA == 'I' else 0.0), 0, 1)
woods *= np.clip(1 - (slope - 35) / 10, 0, 1) * (1 - mud)
scrub = np.clip(ndimage.gaussian_filter(woods, 3) * 1.6 - woods, 0, 1)   # woodland edges: shrubs and saplings
cover = np.stack([woods, scrub, np.clip(canopy / 25, 0, 1)], -1)
Image.fromarray((cover * 255).astype(np.uint8), 'RGB').save(os.path.join(OUT, 'cover.png'))
lay[..., 0] *= 1 - woods * 0.7; lay[..., 1] *= 1 - woods * 0.7     # under trees: soil and litter, little grass
Image.fromarray((np.clip(lay, 0, 1) * 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'layers.png'))
Image.fromarray((river * 255).astype(np.uint8)).save(os.path.join(OUT, 'rivers.png'))
lo_, hi_ = float(h.min()), float(h.max()); Image.fromarray(((h - lo_) / max(1e-3, hi_ - lo_) * 65535).astype(np.uint16)).save(os.path.join(OUT, 'height.png'))
# gates: real landform statistics (not a noise blob): slope spread, drainage organised into channels, no DEM holes
holes = float((h < -100).mean() + (np.abs(np.diff(h, axis=1)) > 200).mean())
chan = float((river > 0.6).mean()); wood_share = float((woods > 0.5).mean()); sl = np.percentile(slope, [50, 90])
issues = []
if holes > 0.001: issues.append('DEM holes or spikes (%.3f)' % holes)
if not (0.002 <= chan <= 0.08): issues.append('drainage not channelised (channel share %.3f)' % chan)
if ERA == 'I' and not (0.15 <= wood_share <= 0.7): issues.append('era I woodland share %.2f outside 0.15-0.70' % wood_share)
if sl[1] < 3: issues.append('too flat to read as land (p90 slope %.1f deg)' % sl[1])
gate = {'slope_p50': round(float(sl[0]), 1), 'slope_p90': round(float(sl[1]), 1), 'channel_share': round(chan, 4), 'holes': round(holes, 5), 'wood_share': round(wood_share, 3), 'issues': issues, 'verdict': 'PASS' if not issues else 'FIX'}
json.dump({'lat': LAT, 'lon': LON, 'size_km': KM, 'res': RES, 'cell_m': cell, 'height_min_m': lo_, 'height_max_m': hi_,
           'layers': 'R meadow (leafy_grass) G dry (sparse_grass) B mud/riverbank (brown_mud_02) A rock (rocky_terrain_02)',
           'attribution': 'produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA',
           'gate': gate}, open(os.path.join(OUT, 'terrain.json'), 'w'), indent=1)
print('TERRAIN', json.dumps(gate))
