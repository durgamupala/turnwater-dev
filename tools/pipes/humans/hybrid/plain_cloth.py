# Paint out prints/logos on scan clothes (Veyra has no English text or real brands): inside a cloth class of the class
# map, texels whose colour strays from the garment's own median colour (print) are refilled from the surrounding plain
# cloth (push-pull, so folds/shading carry on). Shoes: dark marks on light trainers likewise.
#   python3 plain_cloth.py TEX CLSMAP OUT   env CLASSES "4:28,6:40" (class:colour distance threshold in 0-255)
import sys, os
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
TI, CL, TO = sys.argv[1:4]
img = Image.open(TI).convert('RGB'); W, H = img.size
cls = np.asarray(Image.open(CL).resize((W, H), Image.NEAREST))
a = np.asarray(img).astype(np.float32)
def pushpull(a, m):
  lv = [(a * m[..., None], m)]
  while min(lv[-1][1].shape) > 4:
    c, w = lv[-1]; h2, w2 = c.shape[0] // 2 * 2, c.shape[1] // 2 * 2; c, w = c[:h2, :w2], w[:h2, :w2]
    lv.append((c.reshape(h2 // 2, 2, w2 // 2, 2, 3).sum((1, 3)), w.reshape(h2 // 2, 2, w2 // 2, 2).sum((1, 3))))
  fill = lv[-1][0] / np.maximum(lv[-1][1], 1e-6)[..., None]
  for c, w in reversed(lv[:-1]):
    up = np.repeat(np.repeat(fill, 2, 0), 2, 1); up = np.pad(up, ((0, c.shape[0] - up.shape[0]), (0, c.shape[1] - up.shape[1]), (0, 0)), mode='edge')
    k = np.clip(w, 0, 1)[..., None]; fill = c / np.maximum(w, 1e-6)[..., None] * k + up * (1 - k)
  return fill
out = a.copy()
for spec in os.environ.get('CLASSES', '4:28,6:40').split(','):
  k, thr = int(spec.split(':')[0]), float(spec.split(':')[1])
  inc = cls == k
  if not inc.any(): continue
  med = np.median(a[inc], 0)
  # chroma distance (luminance-normalised) catches coloured prints; for light shoes also flag dark marks
  L = a.mean(2, keepdims=True) + 1; ch = a / L * med.mean()
  d = np.linalg.norm(ch - med, axis=2)
  bad = inc & (d > thr)
  # luminance print (white/dark letters on the same hue): far from the cloth's own smoothed luminance
  Lm = a.mean(2); Lc = np.where(inc, Lm, med.mean()).astype(np.float32)
  Lb = np.asarray(Image.fromarray(np.clip(Lc, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(float(os.environ.get('PLAIN_BLUR', '30'))))).astype(np.float32)
  bad |= inc & (np.abs(Lm - Lb) > Lb * float(os.environ.get('PLAIN_LREL', '0.22')))
  if k == 6: bad |= inc & (Lm < med.mean() * 0.8)
  bm = np.asarray(Image.fromarray((bad * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))) > 0
  bad = bm & inc; good = inc & ~bad
  f = pushpull(a, good.astype(np.float32))
  # keep the cloth's shading: scale the fill by the local luminance of plain neighbours only (already in f)
  # the fill alone shows blocky island-shaped patches: use the cloth's median colour with only a gentle share of the
  # filled shading, feathered into the plain cloth
  Lf = f.mean(2); sh = np.clip(1 + float(os.environ.get('PLAIN_SHADE', '0.35')) * (Lf / max(med.mean(), 1) - 1), 0.8, 1.15)[..., None]
  rep = med[None, None] * sh
  w = np.asarray(Image.fromarray((bad * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)[..., None] / 255
  w = w * inc[..., None]
  out = out * (1 - w) + rep * w
  print('PLAIN', k, 'med', med.round(), 'painted %.1f%% of class' % (100 * bad.sum() / inc.sum()))
Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(TO, quality=95)
