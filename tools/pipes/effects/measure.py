# Temporal + colour measurements of an effect in a frame sequence. Runs the SAME code on real footage frames
# (ref_footage.py) and on our shots (run.sh), so the bar is "inside the spread of real clips", not a number we chose.
#   measure(frames, fps, kind) -> dict
# Masks: emissive kinds (fire, embers, sparks, lightning, explosion) = bright pixels; others (smoke, dust, steam, splash,
# rain) = pixels that change between frames (the moving medium), since their colour is the scene's.
import numpy as np
from PIL import Image
EMISSIVE = {'fire', 'embers', 'sparks', 'lightning', 'explosion', 'torch'}

def load(fr, w=320):
  ims = []
  for f in fr:
    im = Image.open(f).convert('RGB'); h = int(im.height * w / im.width); ims.append(np.asarray(im.resize((w, h), Image.BILINEAR), np.float32) / 255)
  return np.stack(ims)

def luma(a): return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722

def dominant_hz(x, fps, lo=0.4, hi=None):
  x = np.asarray(x, float); x = x - np.polyval(np.polyfit(np.arange(len(x)), x, 1), np.arange(len(x)))
  if len(x) < 8 or x.std() < 1e-6: return 0.0, 0.0
  hi = hi or fps / 2 * 0.9
  F = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2; f = np.fft.rfftfreq(len(x), 1 / fps); k = (f >= lo) & (f <= hi)
  if not k.any(): return 0.0, 0.0
  P = F[k]; fk = f[k]; return float(fk[P.argmax()]), float((fk * P).sum() / P.sum())   # peak, spectral centroid

# ---- noise-robust flicker (flicker_robust_hz). Why flicker_centroid_hz cannot be trusted for smoke (README, "Smoke
# flicker"): its signal is the area of a thresholded frame-DIFFERENCE mask, so (1) |difference| peaks twice per puff and
# reads ~2x the rate, (2) differencing whitens slow drift towards the middle of the band, (3) camera noise crossing the
# threshold adds white flicker, and (4) a clip converted from 30 or 60 fps to 25 drops a frame on a 5 Hz beat.
# This one never differences frames. It follows the LEVEL of light in 8 px tiles (pooling cuts noise ~8x) and splits each
# tile into two interleaved halves (2 x 2 checkerboard of 4 px blocks). Only the halves' cross-spectrum Re(Xa Xb*) is
# kept: camera noise is independent between them and averages out, the medium's own motion is common to both and stays.
#   lamp: the scene's light is first divided by the median relative level over all tiles (a mains lamp seen at 25 fps
#         flickers the whole frame; the plume is a minority of tiles, so the median is the lamp, not the smoke)
#   medium tiles: the halves agree (coherent >= coh_min of their power) and the light moves > rms_min (0.75 level)
#   a flicker is a LINE: (a) standing >= prom x above a power-law fit of the medium's coherent spectrum (turbulence is a
#   smooth slope, a puff is a spike), and (b) in phase across each row of the plume, spatial coherence >= hcoh_min (a puff
#   leaves the whole cross-section at once; eddies at the same frequency have random phases side by side).
# No such line -> flicker_robust_hz 0.0: steady smoke has turbulence, not a flicker.
def _tiles(L, tile):
  T, H, W = L.shape; ny, nx = H // tile, W // tile; h = tile // 2
  B = L[:, :ny * tile, :nx * tile].reshape(T, ny, 2, h, nx, 2, h).mean((3, 6))         # (T, ny, 2, nx, 2) half-tile blocks
  a = (B[:, :, 0, :, 0] + B[:, :, 1, :, 1]) / 2; b = (B[:, :, 0, :, 1] + B[:, :, 1, :, 0]) / 2
  return a.reshape(T, -1), b.reshape(T, -1), ny, nx

def flicker_robust(L, fps, lo=0.4, hi=None, tile=8, prom=4.0, hcoh_min=0.6, coh_min=0.5, rms_min=0.75 / 255):
  L = np.asarray(L, np.float64); T = len(L); hi = hi or fps / 2 * 0.9
  out = {'flicker_robust_hz': 0.0, 'flicker_prominence': 0.0, 'flicker_hcoh': 0.0, 'flicker_depth': 0.0,
         'coherent_centroid_hz': 0.0, 'medium_tiles': 0, 'noise_levels': 0.0,
         'repeat_frames': int((np.abs(np.diff(L, axis=0)).reshape(max(T - 1, 0), -1).max(1) == 0).sum()) if T > 1 else 0}
  if T >= 3:   # camera noise in 8-bit levels: temporal second difference over the stillest half of the pixels
    d2 = np.abs(L[2:] - 2 * L[1:-1] + L[:-2]); keep = d2.max(0) > 0
    if keep.any():
      v = np.median(d2[:, keep], 0); out['noise_levels'] = float(255 * 1.4826 * np.median(v[v <= np.median(v)]) / np.sqrt(6))
  if T < 16 or min(L.shape[1:]) < 2 * tile: return out
  a, b, ny, nx = _tiles(L, tile)
  lv = (a + b) / 2; e = np.median(lv / np.maximum(lv.mean(0), 1e-3), 1)[:, None]; a = a / e; b = b / e   # lamp out
  base = ((a + b) / 2).mean(0)
  D = np.stack([np.arange(T, dtype=float), np.ones(T)], 1)                                  # each tile's linear trend out
  a = a - D @ np.linalg.lstsq(D, a, rcond=None)[0]; b = b - D @ np.linalg.lstsq(D, b, rcond=None)[0]
  w = np.hanning(T)[:, None]; norm = float((w ** 2).sum()); f = np.fft.rfftfreq(T, 1 / fps); k = (f >= lo) & (f <= hi)
  if k.sum() < 6: return out
  Xa = np.fft.rfft(a * w, axis=0)[k]; Xb = np.fft.rfft(b * w, axis=0)[k]; fk = f[k]
  C = (Xa * Xb.conj()).real; P = (np.abs(Xa) ** 2 + np.abs(Xb) ** 2) / 2
  rms = lambda pw: np.sqrt(np.maximum(pw, 0) * 2 / (T * norm))                              # Hann-window Parseval
  med = (C.sum(0) > coh_min * P.sum(0)) & (rms(C.sum(0)) > rms_min)
  out['medium_tiles'] = int(med.sum())
  if med.sum() < 2: return out
  m3 = med.reshape(ny, nx)
  S = np.maximum(C[:, med].sum(1), 0)                        # the medium's coherent spectrum
  if (S > 0).sum() < 4: return out
  out['coherent_centroid_hz'] = float((fk * S).sum() / S.sum())
  g = S > 0; x, y = np.log(fk[g]), np.log(S[g])
  for _ in range(3):                                         # power-law fit of the turbulence, refit without the top bins
    c = np.polyfit(x, y, 1); r = y - np.polyval(c, x); m = r <= np.percentile(r, 80)
    if m.sum() < 4: break
    x, y = x[m], y[m]
  ratio = S / np.exp(np.polyval(c, np.log(fk)))
  Ar = (Xa.reshape(-1, ny, nx) * m3).sum(2); Br = (Xb.reshape(-1, ny, nx) * m3).sum(2)      # each row's tiles summed
  amp = ((np.sqrt(np.maximum(C, 0)).reshape(-1, ny, nx) * m3).sum(2) ** 2).sum(1)          # all in phase would give this
  line = lambda v: np.convolve(v, [1, 1, 1], 'same')                                        # Hann main lobe
  H = line((Ar * Br.conj()).real.sum(1)) / np.maximum(line(amp), 1e-30)
  i = int((ratio * np.clip(H, 0, 1)).argmax())
  out['flicker_prominence'] = float(ratio[i]); out['flicker_hcoh'] = float(H[i])
  if ratio[i] >= prom and H[i] >= hcoh_min:
    j = slice(max(i - 1, 0), i + 2)
    out['flicker_robust_hz'] = float((fk[j] * S[j]).sum() / S[j].sum())                     # sub-bin peak
    out['flicker_depth'] = float(rms(S[j].sum() / med.sum()) / max(float(base[med].mean()), 1e-3))   # line rms / tile light
  return out

def measure(fr, fps, kind):
  A = load(fr) if isinstance(fr, (list, tuple)) else fr
  L = luma(A); T = len(A)
  if kind in EMISSIVE:
    thr = max(0.55, float(np.percentile(L, 99.0)) * 0.7) if kind != 'lightning' else max(0.5, float(np.percentile(L, 99.5)) * 0.6)
    M = L > thr
  else:
    D = np.abs(np.diff(L, axis=0)); D = np.concatenate([D[:1], D]); thr = max(0.02, float(np.percentile(D, 97)) * 0.5); M = D > thr
  area = M.reshape(T, -1).mean(1)
  mx = A.max(-1); mn = A.min(-1); sat = np.where(mx > 1e-3, (mx - mn) / np.maximum(mx, 1e-3), 0)
  def mstat(v):
    s = v[M]; return float(s.mean()) if s.size else 0.0
  peak, cen = dominant_hz(area, fps)
  inten = np.array([L[t][M[t]].mean() if M[t].any() else 0 for t in range(T)])
  pk2, cen2 = dominant_hz(inten, fps)
  fr = flicker_robust(L, fps)
  r, g, b = (mstat(A[..., i]) for i in range(3))
  chg = np.abs(np.diff(L, axis=0)); chg_m = float(np.mean([chg[t][M[t + 1]].mean() if M[t + 1].any() else 0 for t in range(T - 1)]))
  # shape: perimeter^2/area of the mask (ragged flames / branching bolts score high), mean over frames
  rough = []
  for t in range(T):
    m = M[t]
    if m.sum() < 20: continue
    per = (m[1:] != m[:-1]).sum() + (m[:, 1:] != m[:, :-1]).sum(); rough.append(per ** 2 / m.sum())
  return {'kind': kind, 'fps': fps, 'n': T, 'area_mean': float(area.mean()), 'area_cv': float(area.std() / max(area.mean(), 1e-6)),
          'flicker_hz': peak, 'flicker_centroid_hz': cen, 'bright_hz': pk2, 'bright_centroid_hz': cen2,
          'change': chg_m, 'rg': r / max(g, 1e-3), 'gb': g / max(b, 1e-3), 'mask_sat': mstat(sat), 'mask_luma': mstat(L),
          'frame_luma': float(L.mean()), 'frame_contrast': float(L.std()), 'rough': float(np.median(rough)) if rough else 0.0,
          **fr, 'area_series': [round(float(a), 5) for a in area]}

# Which stats are judged per kind (the others are reported only). Spread rule: our value must sit inside the real clips'
# [min, max] widened by WIDEN of their range, or within Z of their mean when there are >= 5 clips.
def transition(light, rg, temp, fps, max_drop=0.5, min_fade=3, max_rg_step=0.35, out_K=(700.0, 1100.0)):
  # fire -> smoke of a one-shot burst (explosion), from our own frames and sim, not footage. After the light peaks:
  #   drop      no single frame may lose more than max_drop of the peak light (a hard pop / switch-off)
  #   fade      the glow takes >= min_fade frames to fall under 10% of the peak (real fireballs burn out over several frames)
  #   colour    while the glow is >= 10% of the peak, its R/G may not move more than max_rg_step per frame (no colour jump)
  #   glow-out  the emission-weighted soot temperature in the last frame whose glow is >= 5% of the peak (before it
  #             falls under) is inside out_K: hot soot
  #             can't go dark (light cut while hot), and soot near the Draper point (798 K) is too faint to see beside a
  #             fireball (glow from cold soot would be wrong)
  # light: per-frame emitted display light (mean luminance of the premultiplied RGB); rg: per-frame glow R/G (nan
  # without glow); temp: per-frame emission-weighted soot temperature (K, nan without glow).
  L = np.asarray(light, float); rg = np.asarray(rg, float); T = np.asarray(temp, float); n = len(L)
  if n < 3 or L.max() <= 0: return {'pass': False, 'why': 'no glow', 'frames': n}
  pk = int(L.argmax()); Lp = float(L[pk]); after = L[pk:]
  drop = float(max(0.0, ((after[:-1] - after[1:]) / Lp).max())) if len(after) > 1 else 0.0
  below10 = [k for k in range(pk + 1, n) if L[k] < 0.1 * Lp]; below5 = [k for k in range(pk + 1, n) if L[k] < 0.05 * Lp]
  fade = (below10[0] - pk) if below10 else None
  bright = [k for k in range(pk, n) if L[k] >= 0.1 * Lp]
  steps = [abs(rg[k + 1] - rg[k]) for k in bright[:-1] if k + 1 in bright and np.isfinite(rg[k]) and np.isfinite(rg[k + 1])]
  rg_step = float(max(steps)) if steps else 0.0
  # the glow's temperature in the last frame that still shows it (>= 5% of the peak) before it goes under
  last = (below5[0] - 1) if below5 else None
  t_out = float(T[last]) if last is not None and np.isfinite(T[last]) else None
  checks = {'drop': drop <= max_drop, 'fade': fade is None or fade >= min_fade, 'colour': rg_step <= max_rg_step,
            'glow_out': t_out is None or out_K[0] <= t_out <= out_K[1]}
  return {'peak_frame': pk, 'peak_s': round(pk / fps, 3), 'max_drop': round(drop, 3), 'max_drop_max': max_drop,
          'fade_frames': fade, 'fade_s': None if fade is None else round(fade / fps, 3), 'fade_min': min_fade,
          'ends_glowing': not below10, 'rg_step': round(rg_step, 3), 'rg_step_max': max_rg_step,
          'glow_out_K': None if t_out is None else round(t_out), 'glow_out_range_K': list(out_K),
          'checks': checks, 'pass': bool(all(checks.values()))}

JUDGED = {'fire': ['flicker_robust_hz', 'area_cv', 'change', 'rg', 'gb', 'mask_sat', 'rough'],
          'torch': ['flicker_robust_hz', 'area_cv', 'change', 'rg', 'gb', 'mask_sat'],
          'embers': ['change', 'rg', 'gb'], 'sparks': ['change', 'rg', 'gb', 'rough'],
          'smoke': ['area_cv', 'change', 'flicker_robust_hz'], 'dust': ['area_cv', 'change'], 'steam': ['area_cv', 'change'],
          'lightning': ['rough', 'mask_sat', 'gb'], 'explosion': ['change', 'rg', 'gb', 'area_cv'],
          'splash': ['change', 'area_cv'], 'debris': ['change', 'area_cv'], 'rain': ['change', 'area_cv']}

def judge(ours, clips, kind, Z=2.0, WIDEN=0.25):
  out = {}; ok = True
  for k in JUDGED.get(kind, []):
    v = np.array([c[k] for c in clips if k in c], float)
    if len(v) < 2: out[k] = {'ours': ours.get(k), 'note': 'too few clips'}; continue
    lo, hi = v.min(), v.max(); w = (hi - lo) * WIDEN + 1e-6
    inside = lo - w <= ours[k] <= hi + w
    if len(v) >= 5:
      z = (ours[k] - v.mean()) / max(v.std(), 1e-6); inside = inside or abs(z) <= Z
    else: z = None
    out[k] = {'ours': round(float(ours[k]), 4), 'real_min': round(float(lo), 4), 'real_max': round(float(hi), 4),
              'real_mean': round(float(v.mean()), 4), 'z': None if z is None else round(float(z), 2), 'pass': bool(inside)}
    ok &= bool(inside)
  return ok, out
