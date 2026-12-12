# Synthetic smoke clips with a known truth, for testing measure.py's flicker stats on CPU (no footage, no torch).
#   smoke_frames(n, fps, flicker_hz=0, depth=0, noise=0, src_fps=None, seed=0) -> (n, H, W, 3) float32 in [0, 1]
# A grey plume rises over a still, textured backdrop. Its density is turbulence that scrolls upward and evolves, so a
# steady plume still moves everywhere (like real smoke) but its total amount does not oscillate. With flicker_hz > 0 the
# source puffs: density is scaled by 1 + depth * sin(2 pi f (t - rise time)), so puffs travel up the column.
# noise is the camera's noise in 8-bit levels at mid grey (shot noise scales with sqrt(luma)), blurred like a demosaic,
# then each frame is quantised to 8 bits. src_fps resamples a clip shot at another rate to fps the way
# ffmpeg's fps filter does (nearest earlier source frame), which drops or repeats frames on a fixed beat. light_hz
# flickers the light on the whole scene (a mains lamp at 100/120 Hz seen at 25 fps aliases to 0/5 Hz).
import numpy as np

def _smooth(rng, shape, sigma):
  from scipy.ndimage import gaussian_filter
  n = gaussian_filter(rng.standard_normal(shape), sigma, mode='wrap'); return n / n.std()

def _scroll(F, off, H):
  # exact sub-pixel scroll of a periodic texture (Fourier shift): linear interpolation would blur it more at half-pixel
  # offsets than whole ones, a contrast beat that reads as a flicker
  k = np.fft.fftfreq(F.shape[0])[:, None]; return np.fft.ifft(F * np.exp(-2j * np.pi * k * off), axis=0).real[:H]

def smoke_frames(n=100, fps=25, flicker_hz=0.0, depth=0.0, noise=0.0, src_fps=None, H=180, W=320, seed=0, rise=0.6, thick=1.6,
                 light_hz=0.0, light_depth=0.0):
  from scipy.ndimage import gaussian_filter
  rng = np.random.default_rng(seed); sf = src_fps or fps
  m = int(np.ceil(n * sf / fps)) + 2                      # source frames needed
  yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
  bg = (0.38 + 0.12 * _smooth(rng, (H, W), 9) + 0.05 * _smooth(rng, (H, W), 2)).astype(np.float32)
  bg = np.clip(bg, 0.05, 0.9)[..., None] * np.array([1.0, 0.97, 0.9], np.float32)          # warm dusk wall
  hgt = (H - yy) / H                                       # 0 at the source (bottom), 1 at the top
  half = 10 + 55 * hgt                                     # plume widens as it rises
  env = np.exp(-0.5 * ((xx - W / 2 - 18 * hgt ** 2) / half) ** 2) * np.clip(hgt * 6, 0, 1) * (1 - 0.45 * hgt)
  T1 = np.fft.fft(_smooth(rng, (4 * H, W), 6), axis=0); T2 = np.fft.fft(_smooth(rng, (4 * H, W), 3), axis=0)                         # two turbulence layers
  v = rise * H                                             # px per second the smoke rises
  out = []
  for j in range(m):
    t = j / sf
    turb = 0.75 * _scroll(T1, v * t, H) + 0.45 * _scroll(T2, 1.6 * v * t, H)     # sub-pixel, so no stepping beat
    dens = env * np.clip(1 + 0.55 * turb, 0, None)
    if flicker_hz: dens = dens * (1 + depth * np.sin(2 * np.pi * flicker_hz * (t - (H - yy) / v)))
    a = (1 - np.exp(-thick * dens))[..., None]
    fr = bg * (1 - a) + np.array([0.78, 0.78, 0.8], np.float32) * a
    if light_hz: fr = fr * (1 + light_depth * np.sin(2 * np.pi * light_hz * t))            # lamp flicker on the whole scene
    out.append(fr)
  A = np.stack(out).astype(np.float32)
  if noise:                                                # the camera's noise, on the frames it shot
    s = noise / 255 * np.sqrt(np.clip(A, 1e-3, 1) / 0.5)                                    # shot noise ~ sqrt(signal)
    z = gaussian_filter(rng.standard_normal(A.shape).astype(np.float32), (0, 0.7, 0.7, 0)) / 0.411   # demosaic blur, unit std
    A = A + s * z
  A = (np.round(np.clip(A, 0, 1) * 255) / 255).astype(np.float32)
  return A[np.floor(np.arange(n) * sf / fps + 1e-9).astype(int)]                            # ffmpeg fps=: nearest earlier
