# Green-black storm sky made from a REAL captured cumulus sky (Poly Haven, CC0): the capture keeps real cloud shapes and
# light; the grade does what a hail-bearing storm does to it: thick cloud goes near-black and green-teal (deep cloud
# scatters out red and blue), clear patches close to grey, a brighter band of light stays under the shelf at the
# horizon, and rain shafts hang from the cloud base to the ground as streaked, veiled curtains.
#   grade(im_linear_rgb_equirect, seed) -> graded image (same shape, linear)
import numpy as np, cv2

def blur(a, sy, sx):   # gaussian blur, wrapping east-west (equirect), reflecting at the poles
  a = a.astype(np.float32); p = int(min(a.shape[1] - 1, max(1, 4 * sx)))
  b = np.concatenate([a[:, -p:], a, a[:, :p]], 1)
  b = cv2.GaussianBlur(b, (0, 0), sigmaX=max(sx, 1e-3), sigmaY=max(sy, 1e-3), borderType=cv2.BORDER_REFLECT)
  return b[:, p:-p]

def _smooth_noise(shape, sig, rng):
  n = blur(rng.random(shape).astype(np.float32), sig[0], sig[1])
  return (n - n.mean()) / (n.std() + 1e-8)

def grade(im, seed=7, dark=0.16, green=(0.62, 1.0, 0.74), shafts=4, rain_alpha=0.5, gaps=0.0, paint=(), veil_deg=0.0):
  H, W = im.shape[:2]; rng = np.random.default_rng(seed)
  el = 90 - (np.arange(H) + 0.5) / H * 180; EL = el[:, None]
  # paint out man-made things that rise above the horizon in the capture (az0, az1 as 0..1 of width; el0, el1 deg)
  if paint:   # clone the same elevations from just beside it (feathered): inpainting HDR cloud left zigzag streaks
    for a0, a1, e0, e1 in paint:
      m = np.zeros((H, W), np.float32)
      m[int((90 - e1) / 180 * H):int((90 - e0) / 180 * H) + 1, int(a0 * W):int(a1 * W) + 1] = 1
      m = np.clip(blur(m, W / 400, W / 400) * 2, 0, 1)
      src = np.roll(im, -int((a1 - a0 + 0.02) * W), 1)   # columns just east of the box
      im = im * (1 - m[..., None]) + src * m[..., None]
  lum = im @ np.array([0.2126, 0.7152, 0.0722], np.float32)
  sky = el > 0
  med = float(np.median(lum[sky])); x = lum / med
  # clear blue gaps: a storm deck has none, so fill them with the surrounding cloud's brightness (normalized blur)
  chroma = (im[..., 2] - im[..., 0]) / (lum + 1e-6)
  gap = np.clip((chroma - 0.18) / 0.15, 0, 1) * sky[:, None] * gaps   # 0 for a full deck capture (the fill smears)
  ok = 1 - gap; r_ = W / 96
  fill = blur(lum * ok, r_, r_) / np.maximum(blur(ok, r_, r_), 1e-3)
  lum2 = lum * (1 - gap) + fill * 0.85 * gap
  x = lum2 / med
  # cloud thickness: darker than the sky median = thicker (0 thin/bright .. 1 thick/dark)
  thick = blur(np.clip(1.25 - x, 0, 1), W / 1024, W / 1024)
  # tone: compress the bright tops, push bases to near black; keep a lit band 0-6 deg above the horizon
  band = np.clip(1 - EL / 7.0, 0, 1) * (EL > -1)
  xr = x / (1 + 0.5 * x)   # roll off the sunlit tops (a storm deck has no white towers overhead)
  g = np.power(np.clip(xr, 1e-4, None), 1.5) * (1 - 0.6 * thick) * (1 + 1.6 * band)
  g = g * dark * med * (1 - 0.55 * np.clip((EL - 12) / 45, 0, 1))   # overhead is the darkest part of a storm deck
  # colour: grey base, green-teal weighted by thickness, the horizon band a little warm-yellow (light under the shelf)
  grey = np.ones(3, np.float32)
  gt = np.clip(thick * 1.4, 0, 1)[..., None]
  tint = grey[None, None] * (1 - gt) + np.array(green, np.float32)[None, None] * gt
  tint = tint * (1 - band[..., None] * 0.6) + np.array([1.0, 0.96, 0.78], np.float32)[None, None] * band[..., None] * 0.6
  keep = 0.25   # a little of the capture's own colour variation
  own = im / (lum[..., None] + 1e-6); own = own * (1 - gap[..., None]) + gap[..., None]; own = own / own.reshape(-1, 3).mean(0)
  out = g[..., None] * tint * (own * keep + (1 - keep))
  # rain shafts: curtains between the cloud base (~18 deg) and the ground, a few wide azimuth ranges, vertical streaks
  az = np.arange(W) / W
  cur = np.zeros(W, np.float32)
  for _ in range(shafts):
    c = rng.random(); w = 0.05 + 0.08 * rng.random()
    d = np.abs(((az - c + 0.5) % 1) - 0.5) / w
    t_ = np.clip(1.0 - d, 0, 1); cur = np.maximum(cur, t_ * t_ * (3 - 2 * t_) * (0.6 + 0.4 * rng.random()))   # smoothstep: no hard curtain edge
  edge = _smooth_noise((1, W), (0, W / 60), rng)[0] * 0.2   # broad: narrow azimuth noise drew vertical poles
  cur = np.clip(cur + edge * (cur > 0.05), 0, 1)
  top = 24 + 5 * _smooth_noise((1, W), (0, W / 50), rng)[0]
  vfade = np.clip((top[None, :] - EL) / 14.0, 0, 1) * (EL > -2)
  # fibrous veil: fine streaks (a few px) at low contrast over broad density swells; coarse streaks read as poles
  fine = blur(rng.random((H, W)).astype(np.float32), H / 60, max(0.7, W / 2400)); fine = (fine - fine.mean()) / (fine.std() + 1e-8)
  swell = blur(rng.random((H, W)).astype(np.float32), H / 40, W / 90); swell = (swell - swell.mean()) / (swell.std() + 1e-8)
  streak = 0.15 * fine + 0.7 * swell
  # slant ~6 deg: shear the streak field
  sh = (np.arange(H) * np.tan(np.radians(6))).astype(int)
  streak = np.stack([np.roll(streak[i], sh[i]) for i in range(H)])
  a = cur[None, :] * vfade * rain_alpha * np.clip(1 + 0.22 * streak, 0, 2)
  rain_col = np.array([0.55, 0.62, 0.58], np.float32) * float(np.median(out[(el > 2) & (el < 12)].mean(-1))) * 1.1 / 0.58
  if veil_deg > 0:   # heavy rain hides the far horizon all round (and the capture's distant town with it)
    a = np.maximum(a, np.clip((veil_deg + 2 - EL) / 4.0, 0, 1) * (EL > -2) * np.clip(0.97 + 0.03 * streak, 0, 1) * np.ones((1, W)))
  out = out * (1 - a[..., None]) + rain_col[None, None] * a[..., None]
  # ground half: leave the capture's ground but darken it to the storm's light level
  out[~sky] = im[~sky] * dark * 0.8
  return out.astype(np.float32)
