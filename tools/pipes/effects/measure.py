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
