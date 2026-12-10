# Repetition detector for ground/materials: a visible tile period shows up as a strong off-centre peak in the
# autocorrelation of the (high-passed, normalised) luminance. Score = highest peak outside the centre lobe (0..1).
#   python tiling.py IMAGE  -> prints score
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
if __name__ == '__main__':
  from PIL import Image
  a = np.asarray(Image.open(sys.argv[1]).convert('L'), np.float64) / 255; s, lag = score(a); print('TILING %.3f lag %.0f px' % (s, lag))
