#!/usr/bin/env python3
"""Clipped-hedge foliage map from real leaf scans (Poly Haven shrub_04 / shrub_01 leaf atlases, CC0): the leaves are cut
out of the atlas by their alpha and scattered (texture bombing, wrapped so the tile repeats seamlessly) in four depth
layers over a deep-shadow green, darker the deeper the layer, the way a clipped privet/box hedge reads. Normal map from a
per-leaf dome height. python3 tex_hedge.py ATLAS_DIR OUT_DIR   (ATLAS_DIR holds *_shrub_04_diff_1k.webp etc.)"""
import sys, os, glob, math
import numpy as np
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(42)
def leaves(path, lo=250, hi=30000):
  im = Image.open(path).convert('RGBA').resize((512, 512), Image.LANCZOS); a = np.asarray(im).astype(np.float32) / 255
  m = a[..., 3] > 0.5; lab = np.zeros(m.shape, np.int32); out = []; n = 0
  H, W = m.shape
  for y0 in range(H):
    for x0 in range(W):
      if m[y0, x0] and not lab[y0, x0]:
        n += 1; st = [(y0, x0)]; lab[y0, x0] = n; px = []
        while st:
          y, x = st.pop(); px.append((y, x))
          for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not lab[yy, xx]: lab[yy, xx] = n; st.append((yy, xx))
        if lo < len(px) < hi:
          ys, xs = zip(*px); y1, y2, x1, x2 = min(ys), max(ys) + 1, min(xs), max(xs) + 1
          if x2 - x1 < 6 or y2 - y1 < 6 or x1 == 0 or y1 == 0 or x2 == W or y2 == H: continue
          crop = a[y1:y2, x1:x2].copy(); crop[..., 3] *= (lab[y1:y2, x1:x2] == n)
          fill = crop[..., 3].sum() / ((x2 - x1) * (y2 - y1)); wgt = crop[..., 3:4]
          rgb = (crop[..., :3] * wgt).sum((0, 1)) / max(wgt.sum(), 1e-6); gshare = rgb[1] / max(rgb.sum(), 1e-6)
          asp = max(x2 - x1, y2 - y1) / min(x2 - x1, y2 - y1)
          sd = float((crop[..., 1] * wgt[..., 0]).std())
          if fill > 0.3 and gshare > 0.35 and rgb[0] < rgb[1] * 1.0 and asp < 4.5: out.append(crop)
  return out
L = []
for k in ('shrub_04', 'shrub_02', 'shrub_03'):   # shrub_01's sprites are bark strips
  fs = glob.glob(os.path.join(SRC, '*%s_diff_1k.webp' % k))
  if fs: got = leaves(fs[0]); print('LEAVES', k, len(got)); L += got
assert len(L) >= 6, 'too few leaf sprites'
N = 1024; TILE_M = 0.5; leaf_m = (0.03, 0.055)   # privet-size leaves on a 0.5 m tile
col = np.zeros((N, N, 3)); col[:] = np.array([0.012, 0.022, 0.008]); hgt = np.zeros((N, N))
for layer, (count, shade) in enumerate(((900, 0.35), (900, 0.55), (800, 0.78), (600, 1.0))):
  for _ in range(count):
    sp = L[rng.integers(len(L))]; s_m = rng.uniform(*leaf_m); px = s_m / TILE_M * N
    h, w = sp.shape[:2]; k = px / max(h, w)
    img = Image.fromarray((sp * 255).astype(np.uint8), 'RGBA').resize((max(2, int(w * k)), max(2, int(h * k))), Image.LANCZOS).rotate(rng.uniform(0, 360), expand=True, resample=Image.BICUBIC)
    s = np.asarray(img).astype(np.float32) / 255; hh, ww = s.shape[:2]
    y0, x0 = rng.integers(N), rng.integers(N)
    ys = (np.arange(hh) + y0) % N; xs = (np.arange(ww) + x0) % N
    al = s[..., 3:4]; tint = np.array([rng.uniform(0.55, 0.72), rng.uniform(0.78, 0.9), rng.uniform(0.5, 0.68)]) * rng.uniform(0.75, 1.0)
    lin = np.power(np.clip(s[..., :3], 0, 1), 2.2) * tint * shade
    region = col[np.ix_(ys, xs)]; col[np.ix_(ys, xs)] = region * (1 - al) + lin * al
    yy, xx = np.mgrid[0:hh, 0:ww]; dome = np.clip(1 - ((yy - hh / 2) ** 2 + (xx - ww / 2) ** 2) / (0.25 * max(hh, ww) ** 2), 0, 1)
    hr = hgt[np.ix_(ys, xs)]; hgt[np.ix_(ys, xs)] = np.where(al[..., 0] > 0.5, layer + 0.6 * dome, hr)
srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(np.clip(col, 0, 1), 1 / 2.4) - 0.055)
Image.fromarray((np.clip(srgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'hedge_d.png'))
hb = np.asarray(Image.fromarray((hgt / hgt.max() * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32) / 255
gy = (np.roll(hb, -1, 0) - np.roll(hb, 1, 0)) * 4; gx = (np.roll(hb, -1, 1) - np.roll(hb, 1, 1)) * 4
n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, 'hedge_n.png'))
print('HEDGE', N, 'mean lin %.3f' % col.mean(), len(L), 'sprites')
