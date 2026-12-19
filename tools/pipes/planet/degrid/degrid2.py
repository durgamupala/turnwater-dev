# local phase de-grid: per band, per block (stride R, bilinear between blocks), per (y%T, x%T) phase:
# subtract the phase mean and rescale to the block's median phase rms. Phase tables smoothed circularly.
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
src, hsrc, out, T = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
R = int(os.environ.get('DG_R', 256)); PS = float(os.environ.get('DG_PS', 1.5)); GMAX = float(os.environ.get('DG_GMAX', 2.5))
a = np.asarray(Image.open(src)).astype(np.float32) / 255
H, W = a.shape[:2]
hm = np.asarray(Image.open(hsrc).resize((W, H), Image.NEAREST))
land = hm > 0
lmf = ndimage.binary_erosion(land, iterations=3).astype(np.float32)
def mblur(img, s):
  num = ndimage.gaussian_filter(img * lmf[..., None], (s, s, 0), mode=('reflect', 'wrap', 'reflect'))
  den = ndimage.gaussian_filter(lmf, s, mode=('reflect', 'wrap'))[..., None]
  return num / np.maximum(den, 1e-4)
sig = [float(x) for x in os.environ.get('DG_SIG', '2,5,12,28,64').split(',')]
Gs = [a] + [mblur(a, s) for s in sig]
ok = (lmf > 0.5) & (a.mean(-1) < 0.6)
nby, nbx = H // R, W // R
py = (np.arange(H) % T); px = (np.arange(W) % T)
# bilinear block coords (block centres at (k+0.5)R)
fy = np.clip((np.arange(H) + 0.5) / R - 0.5, 0, nby - 1); y0 = np.floor(fy).astype(int); y1 = np.minimum(y0 + 1, nby - 1); ty = (fy - y0).astype(np.float32)
fx = (np.arange(W) + 0.5) / R - 0.5; x0 = np.floor(fx).astype(int) % nbx; x1 = (x0 + 1) % nbx; tx = (fx - np.floor(fx)).astype(np.float32)
def smooth_tab(t):  # t (..., T, T) circular gaussian over phase
  return ndimage.gaussian_filter(t, [0] * (t.ndim - 2) + [PS, PS], mode='wrap')
res = Gs[-1].copy()
wl = ndimage.gaussian_filter(land.astype(np.float32), 2)[..., None]
for b in range(len(sig)):
  band = Gs[b] - Gs[b + 1]
  # block x phase sums
  S1 = np.zeros((nby, nbx, 3, T, T), np.float32); S2 = np.zeros((nby, nbx, T, T), np.float32); N = np.zeros((nby, nbx, T, T), np.float32)
  for j in range(nby):
    for i in range(nbx):
      # take a 2R window centred on the block centre for stability
      ys = np.arange(j * R - R // 2, j * R + R + R // 2); ys = ys[(ys >= 0) & (ys < H)]
      xs = np.arange(i * R - R // 2, i * R + R + R // 2) % W
      m = ok[np.ix_(ys, xs)]
      if m.sum() < 200: continue
      bb = band[np.ix_(ys, xs)]
      ph = (py[ys][:, None] * T + px[xs][None, :])[m]
      N[j, i] = np.bincount(ph, minlength=T * T).reshape(T, T)
      for c in range(3): S1[j, i, c] = np.bincount(ph, bb[..., c][m], minlength=T * T).reshape(T, T)
      S2[j, i] = np.bincount(ph, (bb[m] ** 2).mean(-1), minlength=T * T).reshape(T, T)
  N = smooth_tab(N); S1 = smooth_tab(S1); S2 = smooth_tab(S2)
  Nn = np.maximum(N, 1e-3)
  M = S1 / Nn[:, :, None]; E = S2 / Nn - (M ** 2).mean(2)
  r = np.sqrt(np.maximum(E, 1e-10))
  ref = np.sqrt(np.median(E.reshape(nby, nbx, -1), -1))[..., None, None]
  G = np.clip(ref / r, 1 / GMAX, GMAX)
  valid = (N.reshape(nby, nbx, -1).min(-1) > 2)[..., None, None]
  G = np.where(valid, G, 1.0); M = np.where(valid[:, :, None], M, 0.0)
  print('band', sig[b], 'gain p5/p95 %.2f/%.2f  |mean| p95 %.4f' % (np.percentile(G[valid[..., 0, 0]], 5), np.percentile(G[valid[..., 0, 0]], 95), np.percentile(np.abs(M), 95)), flush=True)
  out_b = np.empty_like(band)
  for yy in range(0, H, 512):
    sl = slice(yy, min(H, yy + 512)); Y0, Y1, TY = y0[sl], y1[sl], ty[sl][:, None]
    P1 = py[sl][:, None]; P2 = px[None, :]
    def g(tab, Y, X):
      return tab[Y[:, None], X[None, :], P1, P2]
    gg = (g(G, Y0, x0) * (1 - tx) + g(G, Y0, x1) * tx) * (1 - TY) + (g(G, Y1, x0) * (1 - tx) + g(G, Y1, x1) * tx) * TY
    mm = []
    for c in range(3):
      Mc = M[:, :, c]
      mm.append((g(Mc, Y0, x0) * (1 - tx) + g(Mc, Y0, x1) * tx) * (1 - TY) + (g(Mc, Y1, x0) * (1 - tx) + g(Mc, Y1, x1) * tx) * TY)
    mm = np.stack(mm, -1)
    corr = (band[sl] - mm) * gg[..., None]
    out_b[sl] = band[sl] * (1 - wl[sl]) + corr * wl[sl]
  res += out_b
res = a * (1 - wl) + res * wl
Image.fromarray((np.clip(res, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out, quality=92)
