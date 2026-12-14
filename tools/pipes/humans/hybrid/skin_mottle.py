# Natural skin tone variation on a body albedo (13 Dec CPU photo pre-check, ama D field shot vs the real-scan control:
# realness z -5.71 flat -> -5.01 at 0.07 -> -4.86 at 0.12 -> -4.88 at 0.18). Filled/baked body skin read as one even
# tone; real skin is blotchy at 1-10 cm (vessels, sun, pressure) with a slightly yellower dark side. Multiscale noise
# in UV space (low amplitude, so UV seams do not show), skin texels only (warm, not under the underclothes mask).
#   python3 skin_mottle.py ALBEDO.png OUT.png [--under UNDER.png] [--parts PARTS.png] [--amp 0.06] [--seed 3]
# 14 Dec close-ups: amp 0.12 with a strong 3-texel octave read as leopard/blotch noise on fair skin and went over the
# real scanned face too -> amp 0.06, fine octave down, head part (skin_fill/b_parts value 0) left alone (--parts)
import sys, json, numpy as np
from PIL import Image
try:
  from scipy.ndimage import gaussian_filter
except ImportError:
  def gaussian_filter(x, s):
    r = max(1, int(round(s * 0.9)))
    for _ in range(3):
      for ax in (0, 1):
        c = np.cumsum(np.pad(x, [(r + 1, r) if a == ax else (0, 0) for a in range(2)], mode='edge'), axis=ax)
        x = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return x
A = sys.argv[1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
UND = opt('--under', ''); PARTS = opt('--parts', ''); AMP = opt('--amp', ''); SEED = int(opt('--seed', '3'))
a = np.asarray(Image.open(A[0]).convert('RGB')).astype(np.float64) / 255; H, W = a.shape[:2]; k = W / 2048.0
rng = np.random.default_rng(SEED)
n = sum(w * gaussian_filter(rng.standard_normal((H, W)), s * k) for s, w in ((3, 0.15), (12, 1.0), (40, 1.4))); n /= n.std()
skin = (a[..., 0] > a[..., 2] * 1.05) & (a.max(-1) > 0.03)
if UND:
  u = np.asarray(Image.open(UND).convert('L').resize((W, H), Image.NEAREST)) > 127; skin &= ~u
wgt = np.ones((H, W))
if PARTS:
  pa = np.asarray(Image.open(PARTS).convert('L').resize((W, H), Image.NEAREST)); wgt = gaussian_filter((pa != 0).astype(np.float64), 4 * k)
L_ = float(np.median((a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11)[skin])) if skin.any() else 0.5
# amp by tone (14 Dec, 3-view field pre-check on ama: 0.12 -8.78 vs 0.06 -9.30; close-up on fair elder 0.12 = leopard):
# (0.12 on walker close up read as smoky patches) deep skin 0.09 (sRGB luma <= 0.30) -> fair skin 0.06 (>= 0.55)
AMP = float(AMP) if AMP else float(np.interp(L_, [0.30, 0.55], [0.09, 0.06]))
tint = np.where(n[..., None] > 0, 1.0, np.array([1.0, 0.985, 0.97]))
out = np.where(skin[..., None], a * np.exp(AMP * wgt[..., None] * n[..., None]) * np.where(wgt[..., None] > 0.5, tint, 1.0), a)
Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(A[1])
print('SKIN_MOTTLE', json.dumps({'amp': round(AMP, 3), 'skin_luma': round(L_, 3), 'skin_share': round(float(skin.mean()), 3), 'parts': bool(PARTS)}))
