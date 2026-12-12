# Veyra's shape: an original planet heightmap (equirectangular, metres) - continents from domain-warped noise on the
# sphere (no seams, no pole pinch), mountain belts along hidden plate edges, shelves, ridged ranges, coastal fractal.
#   python3 veyra_height.py OUT.npy [W] [SEED]
import sys, os, numpy as np
OUT = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 4096; SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 1209
H = W // 2
rng = np.random.default_rng(SEED); perm = rng.permutation(256); P = np.concatenate([perm, perm]).astype(np.int32)
G = rng.normal(size=(256, 3)); G /= np.linalg.norm(G, axis=1, keepdims=True); G = G.astype(np.float32)
def perlin(x, y, z):
  xi, yi, zi = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32), np.floor(z).astype(np.int32)
  xf, yf, zf = (x - xi).astype(np.float32), (y - yi).astype(np.float32), (z - zi).astype(np.float32)
  xi &= 255; yi &= 255; zi &= 255
  f = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
  u, v, w = f(xf), f(yf), f(zf); out = 0
  res = {}
  for dx in (0, 1):
    for dy in (0, 1):
      for dz in (0, 1):
        h = P[P[P[xi + dx] + yi + dy] + zi + dz]; g = G[h]
        res[(dx, dy, dz)] = g[..., 0] * (xf - dx) + g[..., 1] * (yf - dy) + g[..., 2] * (zf - dz)
  l = lambda a, b, t: a + t * (b - a)
  x00 = l(res[0, 0, 0], res[1, 0, 0], u); x10 = l(res[0, 1, 0], res[1, 1, 0], u)
  x01 = l(res[0, 0, 1], res[1, 0, 1], u); x11 = l(res[0, 1, 1], res[1, 1, 1], u)
  return l(l(x00, x10, v), l(x01, x11, v), w)
def fbm(x, y, z, octs, f0=1.0, lac=2.03, gain=0.5, ridged=False):
  s = 0; a = 1; f = f0; norm = 0
  for o in range(octs):
    n = perlin(x * f + 17.3 * o, y * f + 5.1 * o, z * f + 9.7 * o)
    if ridged: n = (1 - np.abs(n * 1.6)) ** 2
    s = s + a * n; norm += a; a *= gain; f *= lac
  return s / norm
lat = (0.5 - (np.arange(H) + 0.5) / H) * np.pi; lon = ((np.arange(W) + 0.5) / W - 0.5) * 2 * np.pi
LON, LAT = np.meshgrid(lon, lat)
X, Y, Z = (np.cos(LAT) * np.cos(LON)).astype(np.float32), np.sin(LAT).astype(np.float32), (np.cos(LAT) * np.sin(LON)).astype(np.float32)
del LON
# domain warp
wx = fbm(X + 3.1, Y, Z, 5, 1.3); wy = fbm(X, Y + 7.7, Z, 5, 1.3); wz = fbm(X, Y, Z + 1.9, 5, 1.3)
Xw, Yw, Zw = X + 0.55 * wx, Y + 0.55 * wy, Z + 0.55 * wz
cont = fbm(Xw, Yw, Zw, 9, 1.15, gain=0.63)                         # continents + coast detail: gain 2^-0.67 = Hurst ~0.67, Earth-rough coasts (D ~1.24, planet_gates coast) and relief spectrum (beta ~2.1); 0.5 gave D 1.06
plate = fbm(Xw * 0.9 + 4, Yw * 0.9, Zw * 0.9, 4, 1.0)              # hidden plate field: its zero line = collision belts
belt = np.exp(-(plate / 0.05) ** 2) + 0.35 * np.exp(-((plate - 0.22) / 0.03) ** 2)
ridge = fbm(Xw, Yw, Zw, 7, 4.0, ridged=True)
hills = fbm(Xw, Yw, Zw, 8, 9.0)
# land share by AREA (cos lat), not by pixel (pixels crowd the poles: the old 0.66 pixel quantile gave 38 % land by
# area). Land = the engines' continental crust share (earth.json veyra.continental_share 0.36) less the crust drowned
# as shelves (Earth: shelves 7.6 % of the ocean ~ 5 % of the surface) -> 0.31 (Earth 0.29).
AW = np.cos(lat)[:, None] * np.ones((1, W), np.float32)
LAND_SHARE = 0.36 - 0.05
def wquant(v, w, q):
  o = np.argsort(v, axis=None); c = np.cumsum(w.ravel()[o]); return v.ravel()[o][np.searchsorted(c, q * c[-1])]
sea = wquant(cont, AW, 1 - LAND_SHARE)
h = (cont - sea)
land = h > 0
m = np.where(land, 60 + h * 2600 + np.maximum(h - 0.12, 0) * 5000, h * 16000)                    # base relief: lowlands / ocean depth
m = m + np.where(land, belt * (ridge * 5200 + 200) * np.clip(h * 12 + 0.6, 0, 1), belt * ridge * 1500)   # ranges (and island arcs at sea)
m = m + np.where(land, hills * 450 * np.clip(h * 6, 0, 1), 0)
shelf = (~land) & (h > -0.035); m = np.where(shelf, np.maximum(m, -180 + h * 2000), m)                  # continental shelves
m = np.where(land, np.maximum(m, 2.0), np.minimum(m, -2.0))
# Earth's two-level surface (continental vs oceanic crust floating at different heights, isostasy): heights are
# remapped BY RANK onto Earth's hypsometric table, land and sea separately and area-weighted, so Veyra keeps its own
# coasts, ranges and trenches (their order) while the amount of lowland, highland, shelf and abyssal plain is Earth's.
# Table: share of Earth's whole surface per height band (Kossinna 1933 as tabulated in Sverdrup, Johnson & Fleming,
# The Oceans 1942, table 2; shelf split at 200 m from Menard & Smith 1966).
HYPSO_LAND = [(0, 1000, 20.8), (1000, 2000, 4.5), (2000, 3000, 2.2), (3000, 4000, 1.1), (4000, 5000, 0.4), (5000, 7000, 0.1)]
HYPSO_SEA = [(0, 200, 5.4), (200, 1000, 3.1), (1000, 2000, 3.0), (2000, 3000, 4.8), (3000, 4000, 13.8), (4000, 5000, 23.3), (5000, 6000, 16.4), (6000, 7000, 1.1), (7000, 10500, 0.1)]
def remap(v, w, table, sign):
  o = np.argsort(sign * v); c = np.cumsum(w[o]); c = (c - 0.5 * w[o]) / c[-1]   # area rank 0..1, low -> high magnitude
  sh = np.array([t[2] for t in table]); cs = np.concatenate([[0], np.cumsum(sh) / sh.sum()]); hs = np.array([table[0][0]] + [t[1] for t in table], np.float64)
  out = np.empty_like(v); out[o] = np.interp(c, cs, hs); return out
lm_ = m > 0
# river-cut valleys: noise relief has no drainage structure; erode.py swaps in a stream-power steady-state surface at
# ~40 km cells where rain reaches the sea (hydro_gates: Horton 5.5 -> 4.6, Hack 0.49 -> 0.52, inland basins kept)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import erode
m = erode.shape(m.astype(np.float64), lm_, work_w=min(1024, W), mix=0.55)
# wet hollows shallower than 150 m fill with sediment (alluvial plains); without it noise pits made 6 % of land lakes
m = erode.infill(m, lm_, keep_m=150.0).astype(np.float32)
m[lm_] = np.maximum(remap(m[lm_], AW[lm_], HYPSO_LAND, 1), 2.0)
m[~lm_] = -np.maximum(remap(m[~lm_], AW[~lm_], HYPSO_SEA, -1), 2.0)
np.save(OUT, m.astype(np.float32))
print('HEIGHT_OK', W, H, 'land %.1f%%' % (land.mean() * 100), 'max %.0f min %.0f' % (m.max(), m.min()))
