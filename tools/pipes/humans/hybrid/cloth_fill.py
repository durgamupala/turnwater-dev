# Track C+ (scan worn as-is, for crowds/mid distance): the D bake of a scan leaves pure-black texels wherever the
# scan never saw the body (armpits, crotch, inner legs). skin_fill paints skin there, which is right for the bare base
# layer but wrong when the scan's own clothes are kept. This fills those holes from the same UV island's own colours
# (push-pull, island by island so nothing bleeds across seams) plus a little of the island's own grain.
#   python3 cloth_fill.py ALBEDO.png UVPARTS.npz OUT.png [--keep-head]   -> also OUT.json (hole share before/after)
import sys, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
A = sys.argv[1:]; ALB, UVP, OUT = A[:3]
im = np.asarray(Image.open(ALB).convert('RGB')).astype(np.float32) / 255.0; H, W = im.shape[:2]
z = np.load(UVP, allow_pickle=True); tri = z['tri']
cov = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(cov)
for t in tri: dr.polygon([(u * W, (1 - v) * H) for u, v in t], fill=255)
cov = np.asarray(cov) > 0
hole = cov & (im.max(-1) < 0.012)
rep = {'hole_share_before': round(float(hole.sum() / max(cov.sum(), 1)), 4)}
lab, n = ndimage.label(cov)

def pushpull(c, w):   # c (h,w,3) premultiplied by w (h,w): fill zero-weight texels from coarser levels
  if min(w.shape) <= 2 or w.min() > 0: return c / np.maximum(w, 1e-6)[..., None]
  h2, w2 = (w.shape[0] + 1) // 2, (w.shape[1] + 1) // 2
  pc = np.zeros((h2 * 2, w2 * 2, 3), np.float32); pw = np.zeros((h2 * 2, w2 * 2), np.float32)
  pc[:c.shape[0], :c.shape[1]] = c; pw[:w.shape[0], :w.shape[1]] = w
  cc = pc.reshape(h2, 2, w2, 2, 3).sum((1, 3)); ww = pw.reshape(h2, 2, w2, 2).sum((1, 3))
  low = pushpull(cc, ww); up = np.repeat(np.repeat(low, 2, 0), 2, 1)[:w.shape[0], :w.shape[1]]
  col = c / np.maximum(w, 1e-6)[..., None]; k = (w > 0)[..., None]
  return np.where(k, col, up)

out = im.copy(); rng = np.random.default_rng(5)
for i, sl in enumerate(ndimage.find_objects(lab)):
  if sl is None: continue
  m = lab[sl] == i + 1; hm = hole[sl] & m
  if not hm.any(): continue
  ok = m & ~hm
  if ok.sum() < 30: continue
  c = im[sl] * ok[..., None]; f = pushpull(c, ok.astype(np.float32))
  f = ndimage.uniform_filter(f, size=(9, 9, 1))   # the coarse levels are blocky: soften
  # grain: high-pass of the island's own texels, copied with a random shift from seen places
  hp = im[sl] - ndimage.uniform_filter(im[sl], size=(7, 7, 1)); ys, xs = np.nonzero(hm); oy, ox = np.nonzero(ok)
  pick = rng.integers(0, len(oy), len(ys)); g = hp[oy[pick], ox[pick]]
  sub = out[sl]; sub[ys, xs] = np.clip(f[ys, xs] + 0.8 * g, 0, 1); out[sl] = sub
# blend the edge of each filled patch over 3 px so no hard rim shows
edge = ndimage.binary_dilation(hole, iterations=3) & ~hole & cov
soft = ndimage.uniform_filter(out, size=(5, 5, 1)); out[edge] = 0.5 * out[edge] + 0.5 * soft[edge]
rep['hole_share_after'] = round(float((cov & (out.max(-1) < 0.012)).sum() / max(cov.sum(), 1)), 4)
rep['islands'] = int(n)
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(OUT)
json.dump(rep, open(OUT.rsplit('.', 1)[0] + '.json', 'w'), indent=1); print('CLOTH_FILL', json.dumps(rep))
