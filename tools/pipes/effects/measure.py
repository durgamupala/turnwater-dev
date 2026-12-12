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
          'area_series': [round(float(a), 5) for a in area]}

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

JUDGED = {'fire': ['flicker_centroid_hz', 'area_cv', 'change', 'rg', 'gb', 'mask_sat', 'rough'],
          'torch': ['flicker_centroid_hz', 'area_cv', 'change', 'rg', 'gb', 'mask_sat'],
          'embers': ['change', 'rg', 'gb'], 'sparks': ['change', 'rg', 'gb', 'rough'],
          'smoke': ['area_cv', 'change', 'flicker_centroid_hz'], 'dust': ['area_cv', 'change'], 'steam': ['area_cv', 'change'],
          'lightning': ['rough', 'mask_sat', 'gb'], 'explosion': ['change', 'rg', 'gb', 'area_cv'],
          'splash': ['change', 'area_cv'], 'rain': ['change', 'area_cv']}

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
