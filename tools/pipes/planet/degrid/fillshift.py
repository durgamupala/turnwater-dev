# add texture into the tile-mosaic's averaged (texture-poor) phase spots, taken from the same map shifted by T/2 in x
# (which carries texture-rich tile centres onto them). Amount per phase = missing variance from the global phase rms.
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
src, hsrc, out, T = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
a = np.asarray(Image.open(src)).astype(np.float32) / 255
H, W = a.shape[:2]
land = np.asarray(Image.open(hsrc).resize((W, H), Image.NEAREST)) > 0
lmf = ndimage.binary_erosion(land, iterations=3).astype(np.float32)
def mblur(img, s, m=lmf):
  num = ndimage.gaussian_filter(img * m[..., None], (s, s, 0), mode=('reflect', 'wrap', 'reflect'))
  den = ndimage.gaussian_filter(m, s, mode=('reflect', 'wrap'))[..., None]
  return num / np.maximum(den, 1e-4)
SIG = float(os.environ.get('FS_SIG', 14))
base = mblur(a, SIG); D = a - base
ok = (lmf > 0.5) & (a.mean(-1) < 0.6)
ph = ((np.arange(H) % T)[:, None] * T + (np.arange(W) % T)[None, :])
n = np.bincount(ph[ok], minlength=T * T); e = np.bincount(ph[ok], (D[ok] ** 2).mean(-1), minlength=T * T) / np.maximum(n, 1)
e = ndimage.gaussian_filter(e.reshape(T, T), 1.5, mode='wrap').ravel()
top = np.percentile(e, 90)
need = np.sqrt(np.clip(1 - e / top, 0, 1)).reshape(T, T)
print('phase energy min/med/top %.5f %.5f %.5f  need max %.2f mean %.2f' % (e.min(), np.median(e), top, need.max(), need.mean()))
sh = T // 2
Ds = np.roll(D, sh, 1); oks = np.roll(ok, sh, 1)
# also the y-shift copy, average the two for less duplication
Ds2 = np.roll(D, sh, 0); oks2 = np.roll(ok, sh, 0)
wgt = need[np.arange(H)[:, None] % T, np.arange(W)[None, :] % T]
fill = (Ds * oks[..., None] + Ds2 * oks2[..., None]) / np.maximum(oks.astype(np.float32) + oks2, 1)[..., None]
# the two copies average -> /sqrt(2) energy when both present: restore
both = (oks & oks2)[..., None]; fill = np.where(both, fill * np.sqrt(2), fill)
lw = ndimage.gaussian_filter(land.astype(np.float32), 2)[..., None] * (ok | oks | oks2)[..., None]
res = a + fill * wgt[..., None] * lw * (a.mean(-1, keepdims=True) < 0.6)
Image.fromarray((np.clip(res, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out, quality=92)
