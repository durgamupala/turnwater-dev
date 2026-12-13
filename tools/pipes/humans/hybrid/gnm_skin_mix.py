# Original face skin for Track G (consent: HSRD covers data collection, so no scanned person's face may ship as is).
# GNM UVs are semantic (the brow, lip, eye corner sit at the same texels for every head), so the skin baked from
# several scanned people (gnm_head.py) lines up texel for texel. Keep only the person's broad tone (very low
# frequencies) and take every finer detail - brows, lip line, pores, marks - as the log-average of ALL donors'
# detail ratios: a face that is nobody's.
#   python3 gnm_skin_mix.py PERSON_skin.png OUT.png DONOR_skin.png [DONOR ...] [--sigma 40] [--self 0.0]
#   (--self = weight of the person's own detail among the donors; 0 = none of it)
import sys, json, numpy as np
from PIL import Image
try:
  from scipy.ndimage import gaussian_filter
except ImportError:   # pods' python may lack scipy: three box passes ~ a gaussian
  def gaussian_filter(x, s):
    r = max(1, int(round(s * 0.9)))
    for _ in range(3):
      for ax in (0, 1):
        c = np.cumsum(np.pad(x, [(r + 1, r) if a == ax else (0, 0) for a in range(2)], mode='edge'), axis=ax)
        x = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return x
A = [a for a in sys.argv[1:]]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
SIG = float(opt('--sigma', '40')); SELF = float(opt('--self', '0.0'))
PERSON, OUT, DON = A[0], A[1], A[2:]
def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(np.float64) / 255.0 + 1e-3
P = load(PERSON); H, W = P.shape[:2]; s = SIG * W / 2048.0
def low(x): return np.stack([gaussian_filter(x[..., c], s) for c in range(3)], -1)
def lum(x): return x @ np.array([0.2126, 0.7152, 0.0722])
logd = []; wts = []
for i, p in enumerate(DON):
  D = load(p)
  if D.shape != P.shape: D = np.asarray(Image.fromarray((np.clip(D, 0, 1) * 255).astype(np.uint8)).resize((W, H))).astype(np.float64) / 255 + 1e-3
  # detail in luminance and a little chroma: ratio to the donor's own low-pass, so the donor's skin tone never travels
  r = np.log(D) - np.log(low(D)); r_l = lum(r)[..., None]; r = r_l + 0.35 * (r - r_l)
  same = np.abs(D - P).mean() < 1e-4   # the person itself among the donors
  logd.append(r); wts.append(SELF if same else 1.0)
wts = np.array(wts); wts = wts / max(wts.sum(), 1e-9)
R = sum(w * r for w, r in zip(wts, logd))
out = np.clip(low(P) * np.exp(R) - 1e-3, 0, 1)
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(OUT)
# how much of the person's own fine detail survives (correlation of high-pass luminance): the originality number
hp = lambda x: lum(np.log(x) - np.log(low(x)))
a, b = hp(P).ravel(), hp(out + 1e-3).ravel(); corr = float(np.corrcoef(a, b)[0, 1])
rep = {'person': PERSON, 'donors': DON, 'sigma': SIG, 'self_weight': SELF, 'own_detail_corr': round(corr, 3)}
json.dump(rep, open(OUT.rsplit('.', 1)[0] + '.json', 'w'), indent=1); print('SKIN_MIX', json.dumps(rep))
