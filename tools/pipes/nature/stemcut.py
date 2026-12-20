# RGBA 2x2 atlas of whole stems (reeds, meadow grass heads) from posed flat-lay photos (leafgen cands on white paper),
# for the game's procedural reeds / meadow grass. Like leafcut.py, but: the photos are posed stem-down, so no
# stem_down guess (it hung 3 of 8 upside down), and only the plant is kept: connected pieces touching the frame
# (paper edges, the table round the sheet) and specks under 0.5% of the plant are dropped.
#   python3 stemcut.py SPEC.json ID CANDS_DIR k1,k2,k3,k4 OUT_DIR
import json, os, sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leafcut
SPEC, ID, CD, KS, OUT = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
def clean(al):
  lab, n = ndimage.label(al > 0.35); keep = np.zeros(n + 1, bool)
  if n == 0: return al
  area = ndimage.sum(np.ones_like(al), lab, range(1, n + 1)); big = area.max()
  b = 3; border = set(np.unique(np.concatenate([lab[:b].ravel(), lab[-b:].ravel(), lab[:, :b].ravel(), lab[:, -b:].ravel()]))) - {0}
  for i in range(1, n + 1):
    keep[i] = area[i - 1] >= 0.005 * big and i not in border
  ib = int(np.argmax(area)) + 1
  if not keep[ib]:   # the plant itself may reach the frame (a stem cut at the bottom): keep it unless it is the whole sheet
    ys, xs = np.where(lab == ib); keep[ib] = (np.ptp(ys) < 0.97 * al.shape[0] or np.ptp(xs) < 0.97 * al.shape[1]) and area[ib - 1] < 0.6 * al.size
  m = ndimage.binary_dilation(keep[lab], iterations=3)
  return al * m
best = []
for k in KS.split(','):
  rgb, al = leafcut.cutout(os.path.join(CD, k + '.png')); al2 = clean(al)
  print('STEMCUT', k, 'kept', round(float((al2 > 0.5).sum() / max(1, (al > 0.5).sum())), 3)); best.append({'k': int(k), 'rgb': rgb, 'al': al2})
leafcut.stem_down = lambda im: im
leafcut.build_atlas(best, OUT, ID, None)
print('STEMCUT_DONE', ID, KS, '->', OUT)
