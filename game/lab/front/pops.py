"""Does anything jump into the picture inside a shot? python3 lab/front/pops.py EDIT.json SHOTS_DIR : for each clip as it is cut, the picture pairs where one tile changes far more than it does before and after."""
import sys, json, glob, numpy as np
from PIL import Image
E = json.load(open(sys.argv[1]))
for c in E['clips']:
    fs = sorted(glob.glob(f"{sys.argv[2]}/{c['shot']}/*.jpg")); a = round(c['from'] * 30); b = min(len(fs), a + round(c['len'] * 30)); A = np.stack([np.asarray(Image.open(f).convert('L').resize((320, 180), Image.BOX), np.float32) for f in fs[a:b]])
    D = np.abs(np.diff(A, axis=0)).reshape(len(A) - 1, 18, 10, 32, 10).mean((2, 4)); M = np.stack([np.median(D[max(0, i - 4):i + 5], axis=0) for i in range(len(D))]); R = (D - M * 2.2 - 5).max((1, 2)); hit = [(i + a + 1, round(float(R[i]), 1), tuple(int(x) for x in np.unravel_index((D[i] - M[i] * 2.2).argmax(), D[i].shape))) for i in np.argsort(-R)[:4] if R[i] > 0]
    mean = A.mean((1, 2)); print(f"{c['shot']:10s} pictures {a}..{b - 1}", 'light %.0f..%.0f' % (mean.min(), mean.max()), 'jumps (picture, size, tile row/col):' if hit else 'even', hit or '')
