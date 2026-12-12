# Repetition detector for ground/materials: a visible tile period shows up as a strong off-centre peak in the
# autocorrelation of the (high-passed, normalised) luminance. Score = highest peak outside the centre lobe (0..1).
#   python tiling.py IMAGE  -> prints score
#   python tiling.py --seam TEX [...]  -> SEAM PASS/FIX per tileable texture (see seam() below)
import sys, numpy as np
def score(lum, min_lag=12):
  x = np.asarray(lum, np.float64)
  k = 9; pad = np.pad(x, k, mode='reflect'); c = np.cumsum(np.cumsum(pad, 0), 1)       # box blur for the high-pass
  bl = (c[2 * k:, 2 * k:] - c[:-2 * k, 2 * k:] - c[2 * k:, :-2 * k] + c[:-2 * k, :-2 * k]) / (2 * k) ** 2
  x = x[: bl.shape[0], : bl.shape[1]] - bl; x = (x - x.mean()) / (x.std() + 1e-9)
  h, w = x.shape; win = np.outer(np.hanning(h), np.hanning(w)); f = np.fft.fft2(x * win, s=(2 * h, 2 * w))
  ac = np.fft.ifft2(np.abs(f) ** 2).real; ac = np.fft.fftshift(ac); ac /= ac.max()
  cy, cx = ac.shape[0] // 2, ac.shape[1] // 2; Y, X = np.ogrid[: ac.shape[0], : ac.shape[1]]
  r = np.hypot(Y - cy, X - cx); m = (r > min_lag) & (r < min(h, w) * 0.35)
  # normalise by overlap so long lags are not punished just for overlapping less
  ov = np.fft.fftshift(np.fft.ifft2(np.abs(np.fft.fft2(win, s=(2 * h, 2 * w))) ** 2).real); ov /= ov.max()
  acn = np.where(ov > 0.45, ac / np.maximum(ov, 1e-6), 0)
  i = np.argmax(np.where(m, acn, -1)); return float(acn.ravel()[i]), float(r.ravel()[i])
# Seam: a texture meant to tile must not show its own edge. Where the right edge meets the left (and bottom meets top)
# the step across must look like any other step inside it. seam() wraps the edge into the middle, smooths along it, and
# divides the mean step across the wrap by the median step between any two neighbouring columns (rows).
# Poly Haven tileable sets (public/tex/pbr, 25 diffuse maps): 0.87-1.50. A crop that was never made to tile: 1.6-7.5.
# Gate SEAM_MAX 1.8 per axis.
SEAM_MAX = 1.8
def seam(lum):
  out = []
  for x in (np.asarray(lum, np.float64), np.asarray(lum, np.float64).T):
    x = np.concatenate([x[:, -8:], x, x[:, :8]], 1); k = 5
    c = np.cumsum(np.pad(x, ((k, k), (0, 0)), mode='wrap'), 0); x = (c[2 * k:] - c[:-2 * k]) / (2 * k)
    d = np.abs(np.diff(x, axis=1)).mean(0); inner = np.r_[d[:5], d[10:]]
    out.append(float(d[7] / max(np.median(inner), 1e-6)))
  return tuple(out)   # (across the left/right edge, across the top/bottom edge)
if __name__ == '__main__':
  from PIL import Image
  if sys.argv[1] == '--seam':
    for f in sys.argv[2:]:
      a = np.asarray(Image.open(f).convert('L').resize((512, 512)), np.float64) / 255; v, h = seam(a)
      print('SEAM %s left-right %.2f top-bottom %.2f %s' % (f, v, h, 'PASS' if max(v, h) <= SEAM_MAX else 'FIX'))
    sys.exit(0)
  a = np.asarray(Image.open(sys.argv[1]).convert('L'), np.float64) / 255; s, lag = score(a); print('TILING %.3f lag %.0f px' % (s, lag))
