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
import os
MASK = opt('--mask', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gnm_face_uvmask.png'))
CROSS = opt('--cross', '')   # comma list of cross-sex donors: upper face only
SIG = float(opt('--sigma', '40')); SELF = float(opt('--self', '0.0'))
PERSON, OUT, DON = A[0], A[1], A[2:]
XD = [x for x in CROSS.split(',') if x]; DON = DON + XD
def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(np.float64) / 255.0 + 1e-3
P = load(PERSON); H, W = P.shape[:2]; s = SIG * W / 2048.0
def low(x, keep=None):   # normalised blur over baked texels only: unbaked black around the tile darkened the neck rim (13 Dec)
  m = (x.max(-1) > 0.012).astype(np.float64) * (1.0 if keep is None else keep); den = np.maximum(gaussian_filter(m, s), 1e-6)
  o = np.stack([gaussian_filter(x[..., c] * m, s) for c in range(3)], -1) / den[..., None]
  return np.where(m[..., None] > 0, o, x)
def lum(x): return x @ np.array([0.2126, 0.7152, 0.0722])
FM = np.ones((H, W))
if MASK != 'none' and os.path.exists(MASK):   # donors vote only on the face + ears (gnm_face_uvmask.py): never their scalps
  FM = np.asarray(Image.open(MASK).convert('L').resize((W, H), Image.BILINEAR)).astype(np.float64) / 255
BM = np.zeros((H, W))
_bp = MASK.replace('face_uvmask', 'brow_uvmask') if MASK != 'none' else ''
if _bp and os.path.exists(_bp): BM = np.asarray(Image.open(_bp).convert('L').resize((W, H), Image.BILINEAR)).astype(np.float64) / 255
LO = np.zeros((H, W))
_lp = MASK.replace('face_uvmask', 'lower_uvmask') if MASK != 'none' else ''
if _lp and os.path.exists(_lp): LO = np.asarray(Image.open(_lp).convert('L').resize((W, H), Image.BILINEAR)).astype(np.float64) / 255
logd = []; wts = []; tones = []; votes = []
for i, p in enumerate(DON):
  D = load(p)
  if D.shape != P.shape: D = np.asarray(Image.fromarray((np.clip(D, 0, 1) * 255).astype(np.uint8)).resize((W, H))).astype(np.float64) / 255 + 1e-3
  # detail in luminance and a little chroma: ratio to the donor's own low-pass, so the donor's skin tone never travels
  same = np.abs(D - P).mean() < 1e-4   # the person itself among the donors
  # the donor's hair/scalp (texels far darker than that donor's own skin level) must not travel: a dark hairline
  # patch landed on a bald B scalp (13 Dec). Those texels get no vote; where no donor votes, only the tone remains.
  lD = lum(np.stack([gaussian_filter(D[..., c], max(1.0, s / 8)) for c in range(3)], -1)); lit = lD > 0.03
  ch = np.abs(D - lum(D)[..., None]).sum(-1); fm = lit & (FM > 0.5)
  ok = lit & (lD > 0.72 * np.median(lD[fm])) & (ch > 0.35 * np.median(ch[fm]))   # dark hair; grey hair / grey fill (0.72: strand edges over cheeks, 14 Dec)
  ok = gaussian_filter(ok.astype(np.float64), max(1.0, s / 3)) > 0.98   # grow the hair mask: low-pass bleeds, strands have soft edges
  ok = ok | (lit & (BM > 0.5))   # brows are dark on purpose: they vote (hair rule would leave women browless, 14 Dec)
  # ratio to the donor's own skin low-pass with its hair left out (hair darkened it -> light arc on the forehead, 13 Dec)
  r = np.log(D) - np.log(low(D, ok.astype(np.float64))); r_l = lum(r)[..., None]
  # tone match (14 Dec): fair donors on deep skin made Ama's face ashy - their feature colour (pink lips, red cheeks)
  # does not exist on deep skin. Chroma detail fades out and luminance detail is damped as the tones part.
  fmk = (FM > 0.5) & ok; tp = float(np.median(lum(P)[fmk])); td = float(np.median(lum(D)[fmk])); gap = abs(np.log(tp / td))
  CW0 = float(os.environ.get("MIX_CHROMA", "0.35")); AWK = float(os.environ.get("MIX_DAMP", "0.8"))
  cw = CW0 * max(0.0, 1 - gap / 0.45); aw = 1.0 / (1 + AWK * gap)
  r = aw * r_l + cw * (r - r_l); tones.append(round(gap, 2))
  tw = float(np.exp(-(gap / 0.35) ** 2))   # donors near the person's tone count most (fair donors on deep skin: flat face)
  vote = (SELF if same else 1.0) * ok * FM * ((1 - 0.6 * LO) if p in XD else 1.0); votes.append(vote)
  logd.append(r); wts.append(tw * vote + 1e-6 * vote)   # lips are lips; only stubble differs: cross donors keep 40% on the lower face
WS = sum(wts); R = sum(w[..., None] * r for w, r in zip(wts, logd)) / np.maximum(WS, 1e-9)[..., None]   # (median dropped 14 Dec: the cheek line was a bake gutter, fixed at the source; tone weights need a weighted mean)
# averaging N donors shrinks their uncorrelated fine detail (pores, stubble, marks) by ~1/sqrt(N): 4 male donors gave a
# smoother, airbrushed face than 2 (heavy45m, 14 Dec). Restore the donors' own detail level (luminance, face mask),
# gain capped at DETAIL_GAIN_MAX
fmk_ = (FM > 0.5) & (WS > 0); GMAX = float(os.environ.get('DETAIL_GAIN_MAX', '1.8')); gain = 1.0
if fmk_.sum() > 1000:
  sd_d = sum(float(np.mean(w[fmk_])) * float(lum(r)[fmk_].std()) for w, r in zip(wts, logd)) / max(1e-9, sum(float(np.mean(w[fmk_])) for w in wts))
  gain = float(np.clip(sd_d / max(1e-9, float(lum(R)[fmk_].std())), 1.0, GMAX)); R *= gain
R *= np.clip(sum(votes) / (0.3 * np.maximum(FM, 1e-3)), 0, 1)[..., None]   # fade by raw votes, not tone weights   # fade out where too few donors vote
out = np.clip(low(P) * np.exp(R) - 1e-3, 0, 1)
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(OUT)
# how much of the person's own fine detail survives (correlation of high-pass luminance): the originality number
hp = lambda x: lum(np.log(x) - np.log(low(x)))
a, b = hp(P).ravel(), hp(out + 1e-3).ravel(); corr = float(np.corrcoef(a, b)[0, 1])
rep = {'tone_gaps': tones, 'cross': XD, 'voted_share': round(float((WS > 0).mean()), 3), 'person': PERSON, 'donors': DON, 'sigma': SIG, 'self_weight': SELF, 'own_detail_corr': round(corr, 3), 'detail_gain': round(gain, 2)}
json.dump(rep, open(OUT.rsplit('.', 1)[0] + '.json', 'w'), indent=1); print('SKIN_MIX', json.dumps(rep))
