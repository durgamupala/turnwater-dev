# What a real camera adds to every photo (numpy only, so it runs inside Blender): lens vignetting, lateral chromatic
# aberration, luminance-dependent sensor noise, slight lens softness. Shared by the photo-bar shots and (later) the
# game's post pass, so in-game frames get the same treatment. Strength 1.0 = a good phone/compact camera.
import numpy as np
def apply(rgb, strength=1.0, seed=0):
  """rgb: HxWx3 float 0..1 display-referred (top row first). Returns processed copy."""
  h, w, _ = rgb.shape; rng = np.random.default_rng(seed)
  yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); cx, cy = (w - 1) / 2, (h - 1) / 2
  rx, ry = (xx - cx) / (0.5 * np.hypot(w, h)), (yy - cy) / (0.5 * np.hypot(w, h)); r2 = rx * rx + ry * ry
  out = rgb.copy()
  # lateral CA: red slightly magnified, blue slightly shrunk about the centre (~0.8 px at the corner on 640 px)
  for ch, k in ((0, 1 + 0.0012 * strength), (2, 1 - 0.0012 * strength)):
    sx = np.clip(np.round(cx + (xx - cx) / k), 0, w - 1).astype(int); sy = np.clip(np.round(cy + (yy - cy) / k), 0, h - 1).astype(int)
    out[..., ch] = rgb[sy, sx, ch]
  # softness: 3x3 blur mixed in (real lenses + demosaic are never pixel-sharp)
  p = np.pad(out, ((1, 1), (1, 1), (0, 0)), mode='edge'); bl = sum(p[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3)) / 9
  out = out * (1 - 0.35 * strength) + bl * 0.35 * strength
  # vignetting: cos^4-like falloff, ~25% at the corners
  out *= (1 - 0.25 * strength * r2)[..., None]
  # in-camera tone: phone/compact JPEG engines stretch each frame's levels (auto contrast). Our renders sat at luma-std
  # z -2..-3 against real photos in every field variant (woodlab1/2), real scans included. Black/white points from the
  # 0.5/99.5 luma percentiles, gain capped so a genuinely flat scene stays flat. LEVELS=0 turns it off.
  import os
  lv = float(os.environ.get('LEVELS', '1.0')) * strength
  if lv > 0:
    l_ = out @ np.array([0.2126, 0.7152, 0.0722], np.float32); lo_, hi_, m_ = np.percentile(l_, 0.5), np.percentile(l_, 99.5), float(l_.mean())
    # stretch about the frame mean (metering already set the mean): gain until the 0.5/99.5 points reach 0.02/0.98
    g_ = min(float(os.environ.get('LEVELS_GAIN', 1.5)), (m_ - 0.02) / max(m_ - lo_, 1e-3), (0.98 - m_) / max(hi_ - m_, 1e-3)); g_ = max(g_, 1.0)
    st_ = np.clip(m_ + (out - m_) * g_, 0, 1)
    out = out * (1 - lv) + st_ * lv
  # sensor noise: shot noise ~ sqrt(signal) + read noise, partly chroma
  lum = out.mean(-1, keepdims=True); sig = (0.012 * np.sqrt(np.clip(lum, 0, 1)) + 0.004) * strength
  n = rng.standard_normal((h, w, 1)).astype(np.float32) * sig + rng.standard_normal((h, w, 3)).astype(np.float32) * sig * 0.35
  return np.clip(out + n, 0, 1)
