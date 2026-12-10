# Veyra's surface, made photographic: Veyra's own (original) heightmap decides WHERE land, mountains, shelves and
# coasts are; real satellite imagery decides what each place LOOKS like. The planet is cut into tiles; every land
# tile is filled with a patch of NASA Blue Marble Next Generation (public domain) taken from an Earth place with the
# same climate signature (latitude, height, ruggedness, distance from the sea), blended with soft overlaps. Seas are
# coloured from Earth's own depth/latitude -> colour statistics; clouds from NASA's global cloud mosaic (shifted so
# they don't trace Earth); night lights from a settlement model (coasts, rivers, temperate lowlands).
#   python3 surface.py VEYRA_HEIGHT.npy EARTH_DIR OUT_DIR [W]      (EARTH_DIR gets the NASA downloads)
import sys, os, json, urllib.request, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
Image.MAX_IMAGE_PIXELS = None
HV, ED, OUT = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 8192; H = W // 2
os.makedirs(ED, exist_ok=True); os.makedirs(OUT, exist_ok=True)
A = 'https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/'
SRC = {'bm.jpg': A + 'bmng-base/july/world.200407.3x21600x10800.jpg',
       'elev.jpg': A + 'topography/gebco_08_rev_elev_21600x10800.jpg',
       'bath.jpg': A + 'bathymetry/gebco_08_rev_bath_21600x10800.jpg',
       'clouds.jpg': 'https://assets.science.nasa.gov/content/dam/science/esd/eo/content-feature/bluemarble/images/cloud_combined_2048.jpg'}
for f, u in SRC.items():
  p = os.path.join(ED, f)
  if not os.path.exists(p):
    print('download', u, flush=True)
    open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tidewright-pipeline'}), timeout=900).read())
def load(f, mode):
  return np.asarray(Image.open(os.path.join(ED, f)).convert(mode).resize((W, H), Image.LANCZOS), np.float32)
bm = load('bm.jpg', 'RGB') / 255; el = load('elev.jpg', 'L'); ba = load('bath.jpg', 'L')
print('earth loaded; elev grey range', el.min(), el.max(), 'bath grey range', ba.min(), ba.max(), flush=True)
# Earth land: elevation map is black at sea. Earth depth proxy: the bathymetry grey (rank-matched later)
eland = el > 0.5
e_m = el / 255 * 6400
lat_px = (0.5 - (np.arange(H) + 0.5) / H) * 180
LAT = np.repeat(np.abs(lat_px)[:, None], W, 1)
km_px = 40075 / W
def coastdist(land):  # km to the nearest sea, wrapping east-west
  pad = W // 8; L = np.concatenate([land[:, -pad:], land, land[:, :pad]], 1)
  d = ndimage.distance_transform_edt(L)[:, pad:-pad]
  return d * km_px * np.maximum(np.cos(np.radians(LAT)), 0.15)
ecd = coastdist(eland)
vm = np.load(HV).astype(np.float32)
if vm.shape != (H, W): vm = np.asarray(Image.fromarray(vm).resize((W, H), Image.BILINEAR), np.float32)
vland = vm > 0; vcd = coastdist(vland)
T = 64; O = 32; S = T + 2 * O
def tilefeat(m, land, cd):
  ny, nx = H // T, W // T
  f = []; pos = []
  for j in range(ny):
    for i in range(nx):
      sl = (slice(j * T, (j + 1) * T), slice(i * T, (i + 1) * T))
      lf = land[sl].mean()
      f.append([LAT[j * T, 0], m[sl].mean(), m[sl].std(), cd[sl].mean(), lf]); pos.append((j, i))
  return np.array(f, np.float32), pos
ef, ep = tilefeat(e_m, eland, ecd)
keep = (ef[:, 4] > 0.985) & (np.array([p[0] for p in ep]) * T >= O) & (np.array([p[0] for p in ep]) * T + T + O <= H)
ef, ep = ef[keep], [p for p, k in zip(ep, keep) if k]
wts = np.array([1 / 5.0, 1 / 450.0, 1 / 220.0, 1 / 260.0], np.float32)
tree = cKDTree(ef[:, :4] * wts)
vf, vp = tilefeat(vm, vland, vcd)
rng = np.random.default_rng(7)
acc = np.zeros((H, W, 3), np.float32); wsum = np.zeros((H, W), np.float32)
win1 = np.sin(np.linspace(0, np.pi, S)) ** 2 + 1e-3; win = np.outer(win1, win1).astype(np.float32)
used = 0
# coherent synthesis: a tile prefers to continue the Earth region its left / upper neighbour was copied from,
# so whole stretches of real landscape carry over instead of a checkerboard of unrelated patches
nx_t = W // T; src_of = {}
ep_idx = {p: n for n, p in enumerate(ep)}
for (j, i), f in zip(vp, vf):
  if f[4] <= 0.001: continue
  q = f[:4].copy(); q[3] = max(q[3], 20); qw = q * wts
  d, k = tree.query(qw, k=10)
  best = k[0]; bestd = d[0]
  cands = [ep[k[rng.integers(0, 4)]]]
  for nb, (dj_, di_) in (((j, (i - 1) % nx_t), (0, 1)), ((j - 1, i), (1, 0))):
    if nb in src_of:
      sj_, si_ = src_of[nb]; c = (sj_ + dj_, (si_ + di_) % nx_t)
      if c in ep_idx:
        cd_ = np.linalg.norm(ef[ep_idx[c], :4] * wts - qw)
        if cd_ < bestd * 1.8 + 0.35: cands.insert(0, c)
  pick = cands[0]; src_of[(j, i)] = pick
  sj, si = pick[0] * T - O, pick[1] * T - O
  cols = np.arange(si, si + S) % W
  patch = bm[sj:sj + S][:, cols]
  dj = j * T - O; rows = np.arange(dj, dj + S); okr = (rows >= 0) & (rows < H); dcols = np.arange(i * T - O, i * T - O + S) % W
  acc[np.ix_(rows[okr], dcols)] += patch[okr] * win[okr][..., None]; wsum[np.ix_(rows[okr], dcols)] += win[okr]
  used += 1
mosaic = acc / np.maximum(wsum, 1e-6)[..., None]
print('land tiles', used, flush=True)
# harmonise: large-scale colour from a heavy masked blur of the mosaic (smooth biome gradients, no tile edges),
# fine detail from the patches' own high frequencies, mid band damped
lmf = vland.astype(np.float32)
def mblur(img, s):
  num = ndimage.gaussian_filter(img * lmf[..., None], (s, s, 0), mode=('reflect', 'wrap', 'reflect'))
  den = ndimage.gaussian_filter(lmf, s, mode=('reflect', 'wrap'))[..., None]
  return num / np.maximum(den, 1e-4)
lo = mblur(mosaic, T * 1.1); mid = mblur(mosaic, T / 3.0)
landcol = lo + (mid - lo) * 0.25 + (mosaic - mid) * 1.1
# snow where it belongs: high ground and polar land, textured by the patch detail
snow = np.clip((LAT - 70) / 6, 0, 1) + np.clip((vm - (5600 - 55 * LAT)) / 1500, 0, 0.8) * np.clip(ndimage.gaussian_filter(np.random.default_rng(9).random((H, W)).astype(np.float32), 3) * 6 - 2.4, 0, 1)
snow = np.clip(snow, 0, 1)[..., None] * vland[..., None]
landcol = landcol * (1 - snow) + (np.array([0.86, 0.88, 0.9], np.float32) + (mosaic - mid) * 0.6) * snow
# seas: Earth sea colour by (latitude band, depth rank)
eo = ~eland; vo = ~vland
eb = ba[eo]; erank = np.argsort(np.argsort(eb)).astype(np.float32) / max(1, eb.size - 1)
lat_bins = np.clip((LAT / 7.5).astype(int), 0, 11); NB = 24
tab = np.zeros((12, NB, 3), np.float32); cnt = np.zeros((12, NB))
eb_bin = np.clip((erank * NB).astype(int), 0, NB - 1); el_bin = lat_bins[eo]; ec = bm[eo]
np.add.at(tab, (el_bin, eb_bin), ec); np.add.at(cnt, (el_bin, eb_bin), 1)
for a in range(12):
  for b in range(NB):
    if cnt[a, b] == 0: tab[a, b] = tab[max(a - 1, 0), b] if a else np.array([0.02, 0.05, 0.12])
    else: tab[a, b] /= cnt[a, b]
# does the bathymetry grey get brighter with depth or shallower? check against distance from coast
sign = 1 if np.corrcoef(eb[::97], ecd[eo][::97])[0, 1] > 0 else -1
vdepth = -vm[vo]; vr = np.argsort(np.argsort(vdepth * sign)).astype(np.float32) / max(1, vdepth.size - 1)
sea = np.zeros((H, W, 3), np.float32)
latf = np.clip(LAT[vo] / 7.5 - 0.5, 0, 10.999); l0 = latf.astype(int); lt = (latf - l0)[:, None]
db = np.clip((vr * NB).astype(int), 0, NB - 1)
sea[vo] = tab[l0, db] * (1 - lt) + tab[l0 + 1, db] * lt
sea = ndimage.gaussian_filter(sea, (4, 4, 0), mode=('reflect', 'wrap', 'reflect'))
# compose: soft one-pixel coast
lm = ndimage.gaussian_filter(vland.astype(np.float32), 0.7)[..., None]
alb = landcol * lm + sea * (1 - lm)
alb8 = (np.clip(alb, 0, 1) * 255 + 0.5).astype(np.uint8)
Image.fromarray(alb8).save(os.path.join(OUT, 'veyra_albedo_%d.jpg' % W), quality=92)
for w in (4096, 2048): Image.fromarray(alb8).resize((w, w // 2), Image.LANCZOS).save(os.path.join(OUT, 'veyra_albedo_%d.webp' % w), quality=86)
# height + normal (tangent space for an equirect sphere: x east, y north)
hm = np.where(vland, vm, 0)
hs = (np.clip(hm / 7000, 0, 1) * 65535).astype(np.uint16)
Image.fromarray(hs).resize((4096, 2048)).save(os.path.join(OUT, 'veyra_height_4096.png'))
R = 6371000.0; dy = np.pi * R / H; dx = 2 * np.pi * R / W * np.maximum(np.cos(np.radians(LAT)), 0.05)
gy, gx = np.gradient(hm * 6.0)                          # 6x relief exaggeration so ranges read from orbit
nx, ny = -gx / dx, gy / dy; nz = np.ones_like(nx); n = np.sqrt(nx * nx + ny * ny + 1)
nrm = np.stack([nx / n, ny / n, nz / n], -1) * 0.5 + 0.5
Image.fromarray((nrm * 255).astype(np.uint8)).resize((4096, 2048), Image.LANCZOS).save(os.path.join(OUT, 'veyra_normal_4096.webp'), quality=90)
# mask: R = sea (gloss), G = snow/ice (from brightness of land), B = night lights
bright = alb.mean(-1); ice = np.clip((bright - 0.55) / 0.2, 0, 1) * (vland | (LAT > 60))
# settlements: lowland, temperate, near water, clustered
rng2 = np.random.default_rng(1209)
score = vland * np.exp(-vcd / 180) * np.clip(1 - np.abs(LAT - 32) / 34, 0, 1) * np.clip(1 - hm / 1800, 0, 1) * (1 - ice)
score = score * (ndimage.gaussian_filter(rng2.random((H // 16, W // 16)), 1.5).repeat(16, 0).repeat(16, 1)[:H, :W] > 0.5)
flat = score.ravel() / score.sum(); idx = rng2.choice(flat.size, size=9000, p=flat)
lights = np.zeros(H * W, np.float32); np.add.at(lights, idx, rng2.lognormal(0, 0.9, idx.size)); lights = lights.reshape(H, W)
lights = ndimage.gaussian_filter(lights, 1.2) * 3 + ndimage.gaussian_filter(lights, 6) * 25
lights = np.clip(lights / np.quantile(lights[lights > 0], 0.995), 0, 1)
mask = np.stack([vo.astype(np.float32), ice, lights], -1)
Image.fromarray((mask * 255).astype(np.uint8)).resize((4096, 2048), Image.LANCZOS).save(os.path.join(OUT, 'veyra_mask_4096.webp'), quality=92)
# clouds: NASA mosaic, shifted 137 degrees and mirrored east-west, plus fine detail noise
cl = np.asarray(Image.open(os.path.join(ED, 'clouds.jpg')).convert('L').resize((4096, 2048), Image.BICUBIC), np.float32) / 255
cl = np.roll(cl[:, ::-1], int(4096 * 137 / 360), 1)
det = ndimage.gaussian_filter(np.random.default_rng(3).random((2048, 4096)).astype(np.float32), 1.0)
cl = np.clip(cl * (0.85 + 0.3 * (det - det.mean()) / det.std() * 0.2), 0, 1)
Image.fromarray((cl * 255).astype(np.uint8)).save(os.path.join(OUT, 'veyra_clouds_4096.webp'), quality=88)
json.dump({'land_fraction': float(vland.mean()), 'tiles': used, 'radius_km': 6371, 'relief_exaggeration_normal': 6,
           'sources': 'NASA Blue Marble Next Generation (July 2004), GEBCO_08 via NASA, NASA cloud mosaic: public domain'},
          open(os.path.join(OUT, 'veyra_planet.json'), 'w'), indent=1)
print('SURFACE_OK')
