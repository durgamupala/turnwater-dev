# Real eyes for a scanned face (face/skin thread, 20 Dec). Photogrammetry bakes the studio's reflections into the
# irises: Ama's dark brown eyes (scan metadata: "Dark Brown") came out grey-blue glass, the first thing that reads
# fake in a close-up. With MediaPipe iris + eyelid landmarks on a front render (face_lm.py) and the texel map of that
# view (face_texels.py), each iris is repainted as a dark brown iris (pupil, lighter collarette, radial fibres, dark
# limbal ring, scan's own fine detail kept as a little high-pass), and the sclera keeps its shading but loses the
# blue-grey cast (warm off-white, never brighter than SCLERA_MAX). The wet shine comes from the roughness map
# (face_maps.py), not from paint.
#   python face_eyes.py TEXELS.npz TEX.png LM.json OUT_TEX.png [--iris R,G,B] [--seed N]
import sys, json
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
a = sys.argv[1:]; opt = {}
for k in ('--iris', '--seed', '--sclera-max'):
  if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
TX, TEX, LMJ, OUT = a[:4]
IRIS = np.array([float(x) for x in opt.get('--iris', '44,27,17').split(',')]) / 255
SMAX = float(opt.get('--sclera-max', '0.64')); rng = np.random.default_rng(int(opt.get('--seed', '7')))
d = np.load(TX); tex = np.array(Image.open(TEX).convert('RGB')).astype(np.float32) / 255
L = np.array(list(json.load(open(LMJ)).values())[0])[:, :2]
px, py, tu, tv = d['px'], d['py'], d['tu'], d['tv']
EYES = [(468, [469, 470, 471, 472], [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]),
        (473, [474, 475, 476, 477], [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466])]
s2l = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
l2s = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 0), 1 / 2.4) - 0.055)
rep = {}
for ci, edge, ring in EYES:
  c = L[ci]; r = np.mean(np.linalg.norm(L[edge] - c, axis=1)) * 0.98
  poly = L[ring].astype(np.float32)
  bb = (px > poly[:, 0].min() - 4) & (px < poly[:, 0].max() + 4) & (py > poly[:, 1].min() - 4) & (py < poly[:, 1].max() + 4)
  idx = np.where(bb)[0]
  sd = np.array([cv2.pointPolygonTest(poly, (float(px[i]), float(py[i])), True) for i in idx])   # + inside, px
  ins = sd > -1.0; idx = idx[ins]; sd = sd[ins]
  edgew = np.clip((sd + 1.0) / 3.0, 0, 1)                  # feather the lid margin over ~3 px
  dx, dy = px[idx] - c[0], py[idx] - c[1]; rr = np.hypot(dx, dy) / r; th = np.arctan2(dy, dx)
  orig = tex[tv[idx], tu[idx]]; lum = orig @ np.array([0.2126, 0.7152, 0.0722])
  # ---- iris
  fib = np.zeros_like(th)
  for k in rng.integers(18, 90, 9): fib += np.sin(k * th + rng.uniform(0, 6.3)) * rng.uniform(0.3, 1.0)
  fib = fib / 9 * (0.6 + 0.4 * np.sin(rr * 23 + 2 * th))
  base = s2l(IRIS)
  prof = np.interp(rr, [0, 0.36, 0.42, 0.55, 0.75, 0.88, 1.0], [0.05, 0.05, 0.85, 0.8, 0.68, 0.48, 0.28])
  hp = (lum - np.median(lum)) * 0.25                         # the scan's own fine detail, a little
  iris = base * prof[:, None] * (1 + 0.28 * fib[:, None]) + hp[:, None] * 0.2
  iris[rr < 0.36] = s2l(np.array([0.045, 0.035, 0.03]))
  iris = l2s(np.clip(iris, 0, 1))
  # ---- sclera: keep the shading, warm off-white
  warm = np.array([0.97, 0.9, 0.82]); sl = np.clip(lum / max(np.percentile(lum[rr > 1.25], 90), 1e-3), 0, 1.1) if (rr > 1.25).sum() > 20 else lum
  scl = np.clip(sl[:, None] * warm * SMAX, 0, 1)
  t_iris = np.clip((1.05 - rr) / 0.12, 0, 1)                # soft iris edge
  new = iris * t_iris[:, None] + scl * (1 - t_iris[:, None])
  # the upper lid shades the top of the eye (a flat-lit eyeball reads as a sticker)
  lid = np.clip((c[1] - py[idx]) / r, 0, 1.2); new = new * (1 - 0.38 * np.clip(lid - 0.15, 0, 1))[:, None]
  new = new * (0.8 + 0.2 * np.clip(sd / 6, 0, 1))[:, None]   # darker toward the lid margins
  w = edgew[:, None]; out = orig * (1 - w) + new * w
  tex[tv[idx], tu[idx]] = out
  rep[ci] = {'texels': int(len(idx)), 'iris_texels': int((rr < 1).sum()), 'r_px': round(float(r), 1), 'orig_iris_rgb': [round(float(x), 3) for x in orig[rr < 0.9].mean(0)]}
Image.fromarray(np.clip(tex * 255 + 0.5, 0, 255).astype(np.uint8)).save(OUT)
print('FACE_EYES', OUT, json.dumps(rep))
