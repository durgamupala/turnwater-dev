# Ground layers pipeline: biome rules -> splat map the game's terrain shader and the check render both use.
#   python splat.py BIOME PROPS.json OUT.png [size_m] [res]
# Channels: R meadow grass (leafy_grass), G dry grass (sparse_grass), B trampled mud (brown_mud_02), A hearth ash
# (burned_ground_01); the rest is the base soil (forest_ground_04). Pixel (i, j) covers Blender ground x = -h + (i+.5)*size/res,
# y = -h + (j+.5)*size/res with row 0 at the bottom (game: x, z = -y). Scatter uses the same map so grass meshes
# only stand where the ground is grassy.
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))

def fbm(seed, X, Y, freq, oct=5):
  rng = np.random.default_rng(seed); g = rng.random((256, 256)); v = np.zeros_like(X); amp = 0.5; tot = 0; fr = freq
  for o in range(oct):
    u = X * fr + 37.1 * o; w = Y * fr + 11.7 * o; i = np.floor(u).astype(int); k = np.floor(w).astype(int); a = u - i; c = w - k
    a = a * a * (3 - 2 * a); c = c * c * (3 - 2 * c); i %= 256; k %= 256; i1 = (i + 1) % 256; k1 = (k + 1) % 256
    v += amp * (g[i, k] * (1 - a) * (1 - c) + g[i1, k] * a * (1 - c) + g[i, k1] * (1 - a) * c + g[i1, k1] * a * c); tot += amp; amp *= 0.5; fr *= 2.07
  return v / tot

def ss(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def seg_dist(X, Y, a, b):
  ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; t = np.clip(((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
  return np.hypot(X - ax - t * dx, Y - ay - t * dy)

def splat(biome, props, size=60, res=512):
  S = biome.get('splat', {}); seed = biome['seed']; h = size / 2
  g = (np.arange(res) + 0.5) * size / res - h; X, Y = np.meshgrid(g, g, indexing='xy')   # [row=j(y), col=i(x)]
  R = np.hypot(X, Y); warp = (fbm(seed + 5, X, Y, 0.15) - 0.5) * 1.6
  meadow = ss(0.42, 0.62, fbm(seed + 1, X, Y, S.get('meadow_freq', 0.045)))
  dry = ss(0.45, 0.7, fbm(seed + 2, X, Y, 0.07)) * (1 - meadow)
  tr = biome.get('trample', {'r': 0, 'edge': 1}); mud = 1 - ss(tr['r'] * 0.7, tr['r'] + tr['edge'], R + warp)
  for p in props:   # foot traffic: paths from the hearth to every big prop, worn rings round their bases
    d = math.hypot(p['x'], p['y'])
    if p['r'] >= 0.9 and d > 1.5:
      mud = np.maximum(mud, 1 - ss(0.35, 0.9 + 0.15 * p['r'], seg_dist(X, Y, (0, 0), (p['x'], p['y'])) + warp * 0.5))
    mud = np.maximum(mud, 0.8 * (1 - ss(p['r'], p['r'] + 0.9, np.hypot(X - p['x'], Y - p['y']) + warp * 0.4)))
  mud *= ss(0.25, 0.55, fbm(seed + 3, X, Y, 0.6)) * 0.35 + 0.65                      # patchy, never a clean disc
  ash = 1 - ss(1.0, 2.0, R + warp * 0.6)
  meadow *= 1 - mud; dry *= 1 - mud; mud *= 1 - ash
  out = np.stack([meadow, dry, mud, ash], -1)
  return np.clip(out, 0, 1).astype(np.float32)

def sample(sp, size, x, y):
  res = sp.shape[0]; i = np.clip(((np.asarray(x) + size / 2) / size * res).astype(int), 0, res - 1); j = np.clip(((np.asarray(y) + size / 2) / size * res).astype(int), 0, res - 1)
  return sp[j, i]

if __name__ == '__main__':
  from PIL import Image
  BN, PJ, OUT = sys.argv[1:4]; size = float(sys.argv[4]) if len(sys.argv) > 4 else 60; res = int(sys.argv[5]) if len(sys.argv) > 5 else 512
  B = json.load(open(os.path.join(HERE, 'biomes.json')))[BN]; P = json.load(open(PJ))
  sp = splat(B, P, size, res); Image.fromarray((sp[::-1] * 255 + 0.5).astype(np.uint8), 'RGBA').save(OUT)   # png rows top-down
  print('SPLAT', OUT, 'meadow %.2f dry %.2f mud %.2f ash %.3f' % tuple(sp.reshape(-1, 4).mean(0)))
