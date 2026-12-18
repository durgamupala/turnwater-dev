# typ.py SUBJ.json img1 img2 ... : CLIP typicality (sim to ref centroid) + rank, using photo_ref.gather (same refs)
import sys, json, os
sys.argv_ = sys.argv[:]; sys.path.insert(0, '/tmp/twc/tools/pipes/qa')
import numpy as np
from PIL import Image
import photo_ref as pr
s = json.load(open(sys.argv_[1]))[0]
pr._deadline[0] = __import__('time').time() + 60
g = pr.gather(s); P = g['P']; c = P.mean(0); cn = c / np.linalg.norm(c)
loo = np.array([P[i] @ ((c * len(P) - P[i]) / (len(P) - 1)) for i in range(len(P))]) / np.linalg.norm(c)
print('refs', len(P), 'loo sims', np.round(np.sort(loo), 3))
for f in sys.argv_[2:]:
  e = pr.emb([Image.open(f).convert('RGB')])[0]; sim = float(e @ cn)
  print('%.3f rank %.2f  %s' % (sim, (loo < sim).mean(), f))
