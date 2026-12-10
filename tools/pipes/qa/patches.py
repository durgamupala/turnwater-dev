# White-patch measure shared by every pipeline (owner 10 Dec: white patches on wood, pots, many things).
# blotch  = texels much brighter (> 1.5 x median luminance) and much greyer (< 0.5 x median saturation) than the
#           surface: baked glare, lichen, sun-bleached streaks.
# patches = share of texels whose neighbourhood (box ~1/64 of the texture) is > 40% blotch: what the eye reads as a
#           white PATCH. Fine pale specks in natural texture (straw ends in thatch) are blotch but not patches.
# Gate: patches <= 0.5%.
import numpy as np
PATCH_MAX = 0.005
def box(a, r):
  # box blur (2r+1)^2 by summed-area table, edge-clamped; numpy only so it runs in Blender's own python
  p = np.pad(a.astype(np.float64), r + 1, mode='edge'); c = p.cumsum(0).cumsum(1); k = 2 * r + 1
  return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k])[:a.shape[0], :a.shape[1]] / (k * k)
def density(b):
  return box(b, max(2, b.shape[0] // 64))
def srgb2lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def measure(lin, used=None):
  """lin: HxWx3 linear albedo; used: HxW bool of texels the mesh uses. Returns (blotch, patches)."""
  l = lin @ np.array([0.2126, 0.7152, 0.0722]); mx, mn = lin.max(-1), lin.min(-1); s = (mx - mn) / np.maximum(mx, 1e-4)
  u = (l > 0.003) if used is None else (used & (l > 0.003))
  if not u.any(): return 0.0, 0.0
  b = (l > 1.5 * np.median(l[u])) & (s < 0.5 * np.median(s[u])) & u
  d = density(b)
  return float(b.sum() / u.sum()), float(((d > 0.4) & u).sum() / u.sum())
def measure_file(path, size=512):
  from PIL import Image
  a = np.asarray(Image.open(path).convert('RGB').resize((size, size)), np.float32) / 255.
  return measure(srgb2lin(a))
if __name__ == '__main__':
  import sys
  for f in sys.argv[1:]:
    b, p = measure_file(f); print('PATCHES %s blotch %.4f patches %.4f %s' % (f, b, p, 'PASS' if p <= PATCH_MAX else 'FIX'))
