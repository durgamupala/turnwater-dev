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
# climate of each planet from the SAME model (climate.py on its own heights): patches are matched on aridity and
# winter cold too, so Veyra's rain-shadow deserts get desert patches and its wet coasts forest (not just by latitude)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import climate as CL, biome_gates as BG
def mclim(hm, w=1024):
  h = np.asarray(Image.fromarray(hm.astype(np.float32)).resize((w, w // 2), Image.BILINEAR), np.float32); C = CL.climate(h)
  up = lambda a_: np.asarray(Image.fromarray(a_.astype(np.float32)).resize((W, H), Image.BILINEAR), np.float32)
  return up(np.log(np.clip(C['aridity'], 0.05, 8.0))), up(C['T_cold']), C
ear, etc, eC = mclim(np.where(eland, e_m, -100.0)); var_, vtc, vC = mclim(vm)
print('model climates done', flush=True)
T = max(16, 64 * W // 8192); O = T // 2; S = T + 2 * O   # tiles ~310 km at any width (8192: 64 px)
def tilefeat(m, land, cd, ar, tc):
  ny, nx = H // T, W // T
  f = []; pos = []
  for j in range(ny):
    for i in range(nx):
      sl = (slice(j * T, (j + 1) * T), slice(i * T, (i + 1) * T))
      lf = land[sl].mean()
      f.append([LAT[j * T, 0], m[sl].mean(), m[sl].std(), cd[sl].mean(), ar[sl].mean(), tc[sl].mean(), lf]); pos.append((j, i))
  return np.array(f, np.float32), pos
ef, ep = tilefeat(e_m, eland, ecd, ear, etc)
NF = 6; keep = (ef[:, NF] > 0.985) & (np.array([p[0] for p in ep]) * T >= O) & (np.array([p[0] for p in ep]) * T + T + O <= H)
ef, ep = ef[keep], [p for p, k in zip(ep, keep) if k]
wts = np.array([1 / 10.0, 1 / 450.0, 1 / 220.0, 1 / 260.0, 1 / 0.15, 1 / 5.0], np.float32)   # lat, height, rugged, coast km, log aridity, cold month (aridity weighs most: smoke test on a synthetic Earth, tropics luma gap 0.60 -> 0.36)
tree = cKDTree(ef[:, :NF] * wts)
win1 = np.sin(np.linspace(0, np.pi, S)) ** 2 + 1e-3; win = np.outer(win1, win1).astype(np.float32)
nx_t = W // T; ep_idx = {p: n for n, p in enumerate(ep)}
def synth(shift, seed):
  # one coherent synthesis on a tile grid offset by `shift` px; returns mosaic + a confidence map that is 1 at
  # tile centres and ~0 on this grid's seams
  sv = lambda a_: np.roll(a_, (-shift, -shift), (0, 1))
  vf, vp = tilefeat(sv(vm), sv(vland), sv(vcd), sv(var_), sv(vtc))
  rng = np.random.default_rng(seed); acc = np.zeros((H, W, 3), np.float32); wsum = np.zeros((H, W), np.float32); src_of = {}; used = 0
  # v6: each patch also gives its OWN detail (patch minus its own blur), summed with weights w / sqrt(sum w^2):
  # overlaps keep full texture contrast (plain averaging halved it at seams -> texture-poor diamonds), and no
  # tile-mean difference can leak into the detail (it did: a T-period checker of bright crosses on every continent)
  accd = np.zeros((H, W, 3), np.float32); wsum2 = np.zeros((H, W), np.float32)
  # coherent synthesis: a tile prefers to continue the Earth region its left / upper neighbour was copied from
  for (j, i), f in zip(vp, vf):
    if f[NF] <= 0.001: continue
    q = f[:NF].copy(); q[3] = max(q[3], 20); qw = q * wts
    d, k = tree.query(qw, k=min(10, len(ep))); d, k = np.atleast_1d(d), np.atleast_1d(k)
    best = k[0]; bestd = d[0]
    cands = [ep[k[rng.integers(0, min(4, len(k)))]]]
    for nb, (dj_, di_) in (((j, (i - 1) % nx_t), (0, 1)), ((j - 1, i), (1, 0))):
      if nb in src_of:
        sj_, si_ = src_of[nb]; c = (sj_ + dj_, (si_ + di_) % nx_t)
        if c in ep_idx:
          cd_ = np.linalg.norm(ef[ep_idx[c], :NF] * wts - qw)
          if cd_ < bestd * 2.6 + 0.6: cands.insert(0, c)
    pick = cands[0]; src_of[(j, i)] = pick
    sj, si = pick[0] * T - O, pick[1] * T - O
    cols = np.arange(si, si + S) % W
    patch = bm[sj:sj + S][:, cols]
    dj = j * T - O; rows = np.arange(dj, dj + S); okr = (rows >= 0) & (rows < H); dcols = np.arange(i * T - O, i * T - O + S) % W
    pdet = patch - ndimage.gaussian_filter(patch, (DSIG, DSIG, 0), mode='reflect')
    acc[np.ix_(rows[okr], dcols)] += patch[okr] * win[okr][..., None]; wsum[np.ix_(rows[okr], dcols)] += win[okr]
    accd[np.ix_(rows[okr], dcols)] += pdet[okr] * win[okr][..., None]; wsum2[np.ix_(rows[okr], dcols)] += win[okr] ** 2
    used += 1
  mos = acc / np.maximum(wsum, 1e-6)[..., None]; dmos = accd / np.sqrt(np.maximum(wsum2, 1e-6))[..., None]
  tri = 1 - np.abs(((np.arange(W) % T) + 0.5) / T * 2 - 1); trj = 1 - np.abs(((np.arange(H) % T) + 0.5) / T * 2 - 1)
  conf = np.minimum(trj[:, None], tri[None, :]) + 0.02
  back = lambda a_: np.roll(a_, (shift, shift), (0, 1))
  return back(mos), back(conf), used, back(dmos)
DSIG = T / 4.0
mA, cA, used, dA = synth(0, 7); mB, cB, _, dB = synth(T // 2, 8)
# v5c: two syntheses whose seams fall on each other's tile centres, blended by confidence
mosaic = (mA * cA[..., None] + mB * cB[..., None]) / (cA + cB)[..., None]
# v6: details combine variance-preserving too (weights / sqrt(sum of squares)), so the A/B mix keeps full contrast
pdet = (dA * cA[..., None] + dB * cB[..., None]) / np.sqrt(cA ** 2 + cB ** 2)[..., None]
del dA, dB
print('land tiles', used, flush=True)
# harmonise: large-scale colour from a heavy masked blur of the mosaic (smooth biome gradients, no tile edges),
# fine detail from the patches' own high frequencies, mid band damped
lmf = vland.astype(np.float32)
def mblur(img, s):
  num = ndimage.gaussian_filter(img * lmf[..., None], (s, s, 0), mode=('reflect', 'wrap', 'reflect'))
  den = ndimage.gaussian_filter(lmf, s, mode=('reflect', 'wrap'))[..., None]
  return num / np.maximum(den, 1e-4)
lo = mblur(mosaic, T * 2.2)   # v6: no mid band from the mosaic at all (it carried tile means)
DGAIN = float(os.environ.get("SURF_DGAIN", 1.0))  # p99: 1.4 gave fine contrast +39% vs Earth; x0.72 -> +14%
# v5b: the band between the patch scale and the biome scale is where tile means differ -> block checker.
# Drop the mosaic's own mid band and replace it with variation that follows Veyra's OWN relief (valleys and
# lowlands darker/greener, ridges and high ground paler/drier), which no tile grid can imprint.
det = pdet
E = np.sqrt(ndimage.gaussian_filter((det ** 2).mean(-1), T / 4, mode=('reflect', 'wrap')) + 1e-6)
Et = np.sqrt(mblur(((det ** 2).mean(-1))[..., None], T * 1.5)[..., 0] + 1e-6)
det = det * np.clip(Et / E, 0.8, 1.25)[..., None]   # v6: detail is already level; only even out what's left
relief = vm - ndimage.gaussian_filter(vm, T / 2, mode=('reflect', 'wrap')); relief = relief / (np.std(relief[vland]) + 1e-6)
wet = ndimage.gaussian_filter(np.clip(-relief, -2, 2), 2, mode=('reflect', 'wrap'))[..., None]
hilo = np.clip((vm - ndimage.gaussian_filter(vm, T * 3, mode=('reflect', 'wrap'))) / 1500, -1, 1)[..., None]
green = np.array([-0.025, 0.005, -0.02], np.float32); pale = np.array([0.012, 0.01, 0.004], np.float32)
landcol = lo + wet * green - np.clip(hilo, 0, 1) * green + np.clip(hilo, 0, 1) * pale * 0.8 + det * DGAIN
# saturation lift measured against Earth by the gate (v5b was -16%)
lg = landcol.mean(-1, keepdims=True); landcol = lg + (landcol - lg) * 1.15
# snow where it belongs: high ground and polar land, textured by the patch detail
# v5 polar ice: its own field (latitude + height + broad noise), never Earth tiles, so no stair-stepped caps
icen = ndimage.gaussian_filter(np.random.default_rng(11).random((H // 8, W // 8)).astype(np.float32), (3, 3), mode=('reflect', 'wrap'))
icen = (icen - icen.mean()) / icen.std(); icen = np.asarray(Image.fromarray(icen).resize((W, H), Image.BICUBIC), np.float32)
snow = np.clip((LAT + icen * 3.5 + vm / 900 - 66) / 5, 0, 1) + np.clip((vm - (5600 - 55 * LAT)) / 1500, 0, 0.8) * np.clip(ndimage.gaussian_filter(np.random.default_rng(9).random((H, W)).astype(np.float32), 3) * 6 - 2.4, 0, 1)
snow = np.clip(snow, 0, 1)[..., None] * vland[..., None]
icecol = np.array([0.86, 0.88, 0.9], np.float32) * (0.93 + 0.07 * np.clip(icen, -2, 2)[..., None] / 2) + det * 0.35
landcol = landcol * (1 - snow) + icecol * snow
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
# v5: shelf colour only where water is really shallow near a coast (Earth shelves fade within tens of km), so no
# wide grey-green halo; open ocean gets slow turbidity/plankton variation instead of one flat navy
deep = tab[np.clip((LAT / 7.5 - 0.5).astype(int), 0, 11), int(NB * 0.85)] if sign > 0 else tab[np.clip((LAT / 7.5 - 0.5).astype(int), 0, 11), int(NB * 0.15)]
pad = W // 8; Lc = np.concatenate([vland[:, -pad:], vland, vland[:, :pad]], 1)
sd_ = ndimage.distance_transform_edt(~Lc)[:, pad:-pad] * km_px * np.maximum(np.cos(np.radians(LAT)), 0.15)
shelf = np.exp(-sd_ / 35.0)[..., None]
sea = deep * (1 - shelf) + sea * shelf
tur = ndimage.gaussian_filter(np.random.default_rng(21).random((H // 4, W // 4)).astype(np.float32), (6, 6), mode=('reflect', 'wrap'))
tur = (tur - tur.mean()) / tur.std(); tur = np.asarray(Image.fromarray(tur).resize((W, H), Image.BICUBIC), np.float32)
sea = sea * (1 + 0.06 * tur[..., None]) + np.array([0.0, 0.006, 0.004], np.float32) * np.clip(tur, 0, 3)[..., None] * (LAT < 60)[..., None]
sea = sea * (~vland)[..., None]
# compose: soft one-pixel coast
lm = ndimage.gaussian_filter(vland.astype(np.float32), 0.7)[..., None]
alb = landcol * lm + sea * (1 - lm)
# v6: +-1 level triangular dither: the dark seas use only ~10 grey levels, so plain rounding drew contour rings
dz = np.random.default_rng(31); dz = (dz.random((H, W, 1), np.float32) + dz.random((H, W, 1), np.float32) - 1)
alb8 = (np.clip(alb * 255 + 0.5 + dz, 0, 255)).astype(np.uint8); del dz
Image.fromarray(alb8).save(os.path.join(OUT, 'veyra_albedo_%d.jpg' % W), quality=92)
for w in (4096, 2048): Image.fromarray(alb8).resize((w, w // 2), Image.LANCZOS).save(os.path.join(OUT, 'veyra_albedo_%d.webp' % w), quality=95, method=6)   # q86 drew 16 px blocks on the dark seas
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
# clouds: NASA mosaic flipped north-south and turned 137 deg (cloudsrc.py: keeps every storm turning the right way;
# the old east-west mirror spun them backwards), plus fine detail noise
cl = np.asarray(Image.open(os.path.join(ED, 'clouds.jpg')).convert('L').resize((4096, 2048), Image.BICUBIC), np.float32) / 255
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from cloudsrc import cloud_xform; cl = cloud_xform(cl)
det = ndimage.gaussian_filter(np.random.default_rng(3).random((2048, 4096)).astype(np.float32), 1.0)
cl = np.clip(cl * (0.85 + 0.3 * (det - det.mean()) / det.std() * 0.2), 0, 1)
Image.fromarray((cl * 255).astype(np.uint8)).save(os.path.join(OUT, 'veyra_clouds_4096.webp'), quality=88)
json.dump({'land_fraction': float(vland.mean()), 'tiles': used, 'radius_km': 6371, 'relief_exaggeration_normal': 6,
           'sources': 'NASA Blue Marble Next Generation (July 2004), GEBCO_08 via NASA, NASA cloud mosaic: public domain'},
          open(os.path.join(OUT, 'veyra_planet.json'), 'w'), indent=1)
# ---- gates (v5): seams and Earth-likeness, measured on the albedo itself ----
lum = alb.mean(-1); gx_ = np.abs(np.diff(lum, axis=1)); gy_ = np.abs(np.diff(lum, axis=0))
# blockiness: step in local mean brightness across tile boundaries vs across tile middles (box means T/2 wide)
k = T // 2; cs = np.cumsum(np.pad(lum, ((0, 0), (1, 0))), 1)
def step(at):
  a_ = (cs[:, at] - cs[:, at - k]) / k; b_ = (cs[:, at + k] - cs[:, at]) / k
  ok = vland[:, at - k:at + k].all(1); return np.abs(a_ - b_)[ok].mean() if ok.any() else 0.0
xs_b = range(T, W - T, T); xs_m = range(T + k, W - T, T)
seam = float(np.mean([step(x) for x in xs_b]) / max(1e-6, np.mean([step(x) for x in xs_m])))
# v6 tile-grid lock (the seam ratio above missed a plain checker on the p75 maps): land detail measured per phase
# (y mod T, x mod T); its mean and energy must not vary more than they do at unrelated periods (worst of T-3, T+3, T+5)
def phase_lock(per):
  okp = ndimage.binary_erosion(vland, iterations=max(2, T // 4)) & (lum < 0.6)
  d_ = (lum - ndimage.gaussian_filter(lum, T * 1.5, mode=('reflect', 'wrap')))[okp]
  ph_ = ((np.arange(H) % per)[:, None] * per + (np.arange(W) % per)[None, :])[okp]
  n_ = np.maximum(np.bincount(ph_, minlength=per * per), 1)
  m_ = ndimage.gaussian_filter((np.bincount(ph_, d_, minlength=per * per) / n_).reshape(per, per), 1, mode='wrap')
  e_ = ndimage.gaussian_filter((np.bincount(ph_, d_ ** 2, minlength=per * per) / n_).reshape(per, per), 1, mode='wrap')
  return np.ptp(m_) / np.sqrt(e_.mean()), e_.max() / e_.min()
pl_t = phase_lock(T); pl_c = np.max([phase_lock(T + dp) for dp in (-3, 3, 5)], 0)
grid = {'mean_rel': round(float(pl_t[0] / pl_c[0]), 2), 'energy_rel': round(float(pl_t[1] / pl_c[1]), 2)}
def landstats(img, land):
  l = img.mean(-1); mx, mn = img.max(-1), img.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-4)
  hp = l - ndimage.gaussian_filter(l, 3); return np.array([l[land].mean(), sat[land].mean(), hp[land].std()])
es, vs_ = landstats(bm, eland & (LAT < 60)), landstats(np.clip(alb, 0, 1), vland & (LAT < 60))
rel = (vs_ - es) / es
issues = []
if seam > 1.12: issues.append('tile seams visible (edge/interior gradient %.2f > 1.12)' % seam)
if grid['energy_rel'] > 1.25 or grid['mean_rel'] > 1.6: issues.append('tile grid visible (phase energy x%.2f, mean x%.2f vs an unrelated period)' % (grid['energy_rel'], grid['mean_rel']))
for k, nm in enumerate(['brightness', 'saturation', 'fine contrast']):
  if abs(rel[k]) > 0.15: issues.append('land %s %+.0f%% vs Earth' % (nm, rel[k] * 100))
# biomes: each climate zone's colour vs the same zone on Earth (biome_gates.py), at the model climate's resolution
dn = lambda img: np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((eC['koppen'].shape[1], eC['koppen'].shape[0]), Image.BOX), np.float32) / 255
bio = BG.judge(BG.zone_stats(dn(bm), eC['koppen'], CL.lat_of(eC['koppen'].shape[0])), BG.zone_stats(dn(alb), vC['koppen'], CL.lat_of(vC['koppen'].shape[0])))
issues += bio['issues']
gate = {'seam_ratio': round(seam, 3), 'tile_grid': grid, 'biomes': bio['zones'], 'land_vs_earth': {nm: round(float(rel[k]), 3) for k, nm in enumerate(['brightness', 'saturation', 'fine_contrast'])},
        'issues': issues, 'verdict': 'PASS' if not issues else 'FIX'}
json.dump(gate, open(os.path.join(OUT, 'surface_gate.json'), 'w'), indent=1); print('SURFACE_GATE', json.dumps(gate))
print('SURFACE_OK')
