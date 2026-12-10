# Veyra's shape: an original planet heightmap (equirectangular, metres) - continents from domain-warped noise on the
# sphere (no seams, no pole pinch), mountain belts along hidden plate edges, shelves, ridged ranges, coastal fractal.
#   python3 veyra_height.py OUT.npy [W] [SEED]
import sys, numpy as np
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
cont = fbm(Xw, Yw, Zw, 9, 1.15)                                   # continents + coast detail
plate = fbm(Xw * 0.9 + 4, Yw * 0.9, Zw * 0.9, 4, 1.0)              # hidden plate field: its zero line = collision belts
belt = np.exp(-(plate / 0.05) ** 2) + 0.35 * np.exp(-((plate - 0.22) / 0.03) ** 2)
ridge = fbm(Xw, Yw, Zw, 7, 4.0, ridged=True)
hills = fbm(Xw, Yw, Zw, 8, 9.0)
sea = np.quantile(cont, 0.66)                                    # about a third land
h = (cont - sea)
land = h > 0
m = np.where(land, 60 + h * 2600 + np.maximum(h - 0.12, 0) * 5000, h * 16000)                    # base relief: lowlands / ocean depth
m = m + np.where(land, belt * (ridge * 5200 + 200) * np.clip(h * 12 + 0.6, 0, 1), belt * ridge * 1500)   # ranges (and island arcs at sea)
m = m + np.where(land, hills * 450 * np.clip(h * 6, 0, 1), 0)
shelf = (~land) & (h > -0.035); m = np.where(shelf, np.maximum(m, -180 + h * 2000), m)                  # continental shelves
m = np.where(land, np.maximum(m, 2.0), np.minimum(m, -2.0))
np.save(OUT, m.astype(np.float32))
print('HEIGHT_OK', W, H, 'land %.1f%%' % (land.mean() * 100), 'max %.0f min %.0f' % (m.max(), m.min()))
