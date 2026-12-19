# phase-lock measure of a tile grid on land: luma detail band per (y%T, x%T); report mean-phase range / detail rms
# and energy max/min ratio (smoothed phase tables). A grid-free map: ~0.05 and ~1.1.
import sys, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
a = np.asarray(Image.open(sys.argv[1]).convert('L'), np.float32) / 255; T = int(sys.argv[3])
H, W = a.shape
hm = np.load(sys.argv[2]) if sys.argv[2].endswith('.npy') else np.asarray(Image.open(sys.argv[2]), np.float32)
hm = np.asarray(Image.fromarray(hm.astype(np.float32)).resize((W, H), Image.NEAREST))
ok = ndimage.binary_erosion(hm > 0, iterations=T // 4) & (a < 0.6)
lo = ndimage.gaussian_filter(a, T * 1.5); d = a - lo
ph = ((np.arange(H) % T)[:, None] * T + (np.arange(W) % T)[None, :])[ok]
n = np.bincount(ph, minlength=T * T); m = np.bincount(ph, d[ok], minlength=T * T) / np.maximum(n, 1)
e = np.bincount(ph, d[ok] ** 2, minlength=T * T) / np.maximum(n, 1)
m = ndimage.gaussian_filter(m.reshape(T, T), 1, mode='wrap'); e = ndimage.gaussian_filter(e.reshape(T, T), 1, mode='wrap')
print('PHASE mean_range/rms %.3f  energy_ratio %.2f  (rms %.4f)' % (np.ptp(m) / np.sqrt(e.mean()), e.max() / e.min(), np.sqrt(e.mean())))
