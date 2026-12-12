# What a real camera adds to every photo (numpy only, so it runs inside Blender): lens vignetting, lateral chromatic
# aberration, luminance-dependent sensor noise, slight lens softness. Shared by the photo-bar shots and (later) the
# game's post pass, so in-game frames get the same treatment. Strength 1.0 = a good phone/compact camera.
import numpy as np
def awb(rgb, strength=0.6):
  """Camera auto white balance. Every phone/compact photo is white-balanced; our renders are not, so skylight through a
  window turned interior walls cold blue-grey (household hh3-hh8: real scanned furniture in the same room read
  render-like) and forest skylight blued every top. Gains come from near-neutral pixels (saturation < 0.18, luma
  0.12-0.92: walls, ceilings, grey stone, overcast sky), the way camera AWB does, so a green forest frame is not pushed
  magenta as plain grey-world would; fewer than 3% neutral pixels -> grey-world. strength 0..1 = share of the cast
  removed (cameras keep some warmth: 0.6). Mean luma is kept."""
  x = rgb[..., :3]; mx, mn = x.max(-1), x.min(-1); lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
  sat = (mx - mn) / np.maximum(mx, 1e-4); m = (sat < 0.18) & (lum > 0.12) & (lum < 0.92)
  ref = x[m].mean(0) if m.mean() > 0.03 else x.reshape(-1, 3).mean(0)
  g = (ref.mean() / np.maximum(ref, 1e-4)) ** strength; g = np.clip(g, 0.7, 1.4)
  out = x * g[None, None, :]; out *= lum.mean() / max(float((out @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean()), 1e-4)
  return np.clip(out, 0, 1), g
import os
def apply(rgb, strength=1.0, seed=0):
  """rgb: HxWx3 float 0..1 display-referred (top row first). Returns processed copy.
  env AWB=s (default 0 = off, so existing bars keep their calibration): camera auto white balance first (awb())."""
  import os as _os
  _a = float(_os.environ.get('AWB', '0'))
  if _a > 0: rgb = awb(rgb, _a)[0]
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
  soft_ = 0.35 * strength * float(_os.environ.get('CAM_SOFT', '1'))   # CAM_SOFT=0: no lens softening (household detail lab, 12 Dec)
  out = out * (1 - soft_) + bl * soft_
  # vignetting: cos^4-like falloff, ~25% at the corners
  out *= (1 - 0.25 * strength * r2)[..., None]
  # in-camera tone curve: phone/compact JPEG engines apply a strong S-curve. Every field shot (real scans included)
  # sat at luma std ~0.14 vs ~0.21 for real photos of the same subjects (contrast z -2..-3, woodlab1/2, props22); a
  # linear levels stretch could not help (shadows already near 0). Fixed soft S-curve about the frame mean (tanh,
  # shoulders at 0 and 1), gain TONE (1.7; 1 = off). Same curve for controls and items, so the gates stay fair.
  import os
  g_ = 1 + (float(os.environ.get('TONE', '1.7')) - 1) * strength
  if g_ > 1.0:
    m_ = float((out @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean()); A_ = np.where(out > m_, 1 - m_, m_)
    out = m_ + A_ * np.tanh((out - m_) / np.maximum(A_, 1e-3) * g_)
  # in-camera sharpening (opt-in, SHARPEN=amount; default 0 keeps every calibrated bar): phone/compact JPEG engines
  # unsharp-mask after demosaic. hh9b + hhlab3: real scans in the household room shot sat at detail z -0.6..-1.8 vs
  # real photos, so the shot (not the object) was too smooth.
  sh_ = float(_os.environ.get('SHARPEN', '0')) * strength
  if sh_ > 0:
    p2 = np.pad(out, ((1, 1), (1, 1), (0, 0)), mode='edge'); b2 = sum(p2[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3)) / 9
    out = out + sh_ * (out - b2)
  # sensor noise: shot noise ~ sqrt(signal) + read noise, partly chroma
  lum = out.mean(-1, keepdims=True); sig = (0.012 * np.sqrt(np.clip(lum, 0, 1)) + 0.004) * strength
  n = rng.standard_normal((h, w, 1)).astype(np.float32) * sig + rng.standard_normal((h, w, 3)).astype(np.float32) * sig * 0.35
  return np.clip(out + n, 0, 1)
