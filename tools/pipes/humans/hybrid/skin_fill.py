# Base-layer skin from a scan bake (approach D): keep the person's real skin, face and hair; replace their modern
# clothes with their OWN skin (patches cut from their bare skin, tone matched per body part), then fitted plain
# underclothes over the hips. The clothing pipeline dresses the body on top.
#   python3 skin_fill.py ALBEDO.png UVPARTS.npz OUT.png [--under-rgb 74,58,44] [--json OUT.json]
import sys, json, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ap = argparse.ArgumentParser(); ap.add_argument('albedo'); ap.add_argument('parts'); ap.add_argument('out')
ap.add_argument('--under-rgb', default='74,58,44'); ap.add_argument('--json'); ap.add_argument('--seed', type=int, default=7)
a = ap.parse_args(); rng = np.random.default_rng(a.seed)
im = np.asarray(Image.open(a.albedo).convert('RGB')).astype(np.float32) / 255; S = im.shape[0]
z = np.load(a.parts, allow_pickle=True); tri, lab = z['tri'], z['lab']
GROUP = {'head': ['Head', 'neck_01'], 'torso': ['spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r'],
         'hips': ['pelvis', 'root'], 'upperarm': ['upperarm_l', 'upperarm_r'], 'forearm': ['lowerarm_l', 'lowerarm_r'],
         'hand': ['hand_'], 'thigh': ['thigh_l', 'thigh_r'], 'calf': ['calf_l', 'calf_r'], 'foot': ['foot_', 'ball_']}
FINGER = ('index', 'middle', 'ring', 'pinky', 'thumb')
def group(b):
  if any(f in b for f in FINGER): return 'hand'
  for g, bs in GROUP.items():
    if any(b == x or (x.endswith('_') and b.startswith(x)) for x in bs): return g
  return 'torso'
GN = list(GROUP); part = Image.new('L', (S, S), 255); dr = ImageDraw.Draw(part)
for t, l in zip(tri, lab):
  g = GN.index(group(max(set(l), key=list(l).count)))
  dr.polygon([(u * S, (1 - v) * S) for u, v in t], fill=g)
P = np.asarray(part)
def lab_(x):   # luma + chromaticity (illumination-free): enough to separate skin from cloth and hair
  L = 0.3 * x[..., 0] + 0.59 * x[..., 1] + 0.11 * x[..., 2]; s = x.sum(-1, keepdims=True) + 1e-4
  return np.concatenate([L[..., None], x[..., :2] / s], -1)
X = lab_(im); covered = im.sum(-1) > 0.03
ref_px = X[covered & np.isin(P, [GN.index('forearm'), GN.index('head')])]
# skin = the dominant chromaticity cluster of the head + forearms (hair is darker, eyes small)
c = np.median(ref_px[:, 1:], 0)
for _ in range(5):
  d = np.linalg.norm(ref_px[:, 1:] - c, axis=1); sel = ref_px[d < np.percentile(d, 60)]; c = np.median(sel[:, 1:], 0)
Lm = np.median(sel[:, 0]); d = np.linalg.norm(sel[:, 1:] - c, axis=1); cs = 1.4826 * np.median(d) + 0.004
dist = np.linalg.norm(X[..., 1:] - c, axis=-1) / cs
skin = covered & (dist < 4.0) & (X[..., 0] > 0.35 * Lm) & (X[..., 0] < 2.2 * Lm)
rep = {'skin_chroma': c.tolist(), 'skin_L': float(Lm)}
out = im.copy()
# patches of real skin from where this person's skin shows most (forearms, calves, neck)
donor = skin & np.isin(P, [GN.index(g) for g in ('forearm', 'calf', 'thigh', 'upperarm', 'head')])
k = 24; ys, xs = np.nonzero(donor[k:-k, k:-k]); ys += k; xs += k
good = [(y, x) for y, x in zip(ys[::97], xs[::97]) if donor[y - k // 2:y + k // 2, x - k // 2:x + k // 2].mean() > 0.97]
rep['donor_patches'] = len(good)
fillp = covered & ~skin & ~np.isin(P, [GN.index('head'), GN.index('hand')])   # head keeps hair/brows/eyes as scanned
rep['filled_share'] = float(fillp.sum() / max(1, covered.sum()))
if good and fillp.any():
  acc = np.zeros_like(im); wsum = np.zeros(im.shape[:2]); win = np.outer(np.hanning(k), np.hanning(k)) + 1e-3
  st = k // 3; gy, gx = np.mgrid[k:S - k:st, k:S - k:st]; gy, gx = gy.ravel(), gx.ravel()
  near = np.asarray(Image.fromarray((fillp * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k // 2 * 2 + 1))) > 0
  for y, x in zip(gy[near[gy, gx]], gx[near[gy, gx]]):   # a patch on a k/3 grid over every pixel to fill
    sy, sx = good[rng.integers(len(good))]
    acc[y - k // 2:y + k // 2, x - k // 2:x + k // 2] += im[sy - k // 2:sy + k // 2, sx - k // 2:sx + k // 2] * win[..., None]
    wsum[y - k // 2:y + k // 2, x - k // 2:x + k // 2] += win
  syn = acc / np.maximum(wsum, 1e-6)[..., None]
  # per body part tone: the synthetic skin takes the low-frequency colour of that part's real skin (or the global one)
  for gi, g in enumerate(GN):
    m = fillp & (P == gi)
    if not m.any(): continue
    real = skin & (P == gi); tgt = im[real].mean(0) if real.sum() > 500 else im[donor].mean(0)
    syn[m] = syn[m] * (tgt / np.maximum(syn[m].mean(0), 1e-3))
  have = wsum > 0.05
  out[fillp & have] = syn[fillp & have]
  # soften the seam between real and synthetic skin
  blur = np.asarray(Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32) / 255
  edge = np.asarray(Image.fromarray((fillp * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))) > 0
  out[edge & covered] = blur[edge & covered]
# fitted underclothes over the hips (plain woven fibre, darker than skin, with weave noise)
ur = np.array([int(x) for x in a.under_rgb.split(',')]) / 255.0
hips = covered & (P == GN.index('hips'))
n = rng.normal(0, 0.035, im.shape[:2]); n = np.asarray(Image.fromarray(((n + 0.5) * 255).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32) / 255 - 0.5
out[hips] = (ur[None] * (1 + 1.6 * n[hips][:, None])).clip(0, 1)
rep['hips_share'] = float(hips.sum() / max(1, covered.sum()))
Image.fromarray((out.clip(0, 1) * 255).astype(np.uint8)).save(a.out)
Image.fromarray(np.where(P == 255, 255, P * 20).astype(np.uint8)).save(a.out.replace('.png', '_parts.png'))   # 20 per part, 255 = not on the body
if a.json: json.dump(rep, open(a.json, 'w'), indent=1)
print('SKIN_FILL', a.out, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in rep.items() if k != 'skin_chroma'}))
