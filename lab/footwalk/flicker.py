"""Flicker in stretches filmed by clips_film.cjs: a point that changes and changes straight back between three pictures.
Walking moves everything along; flicker comes back. usage: flicker.py DIR  -> table, and DIR/flick_NAME.jpg = where"""
import sys, glob, re, collections, numpy as np
from PIL import Image
D = sys.argv[1]; G = collections.defaultdict(list)
for f in sorted(glob.glob(D + '/*_[0-9][0-9].jpg')): G[re.sub(r'_\d\d\.jpg$', '', f.split('/')[-1])].append(f)
for n, fs in G.items():
    P = [np.asarray(Image.open(f).convert('L').resize((195, 422), Image.BOX)).astype(np.int16) for f in fs]
    back = [np.clip(np.minimum(abs(P[i] - P[i - 1]), abs(P[i] - P[i + 1])) - abs(P[i + 1] - P[i - 1]), 0, 255) for i in range(1, len(P) - 1)]
    s = np.array([(b > 12).mean() * 100 for b in back]); m = np.max(back, 0); w = int(s.argmax()) + 1
    print(f"{n:20s} points that flicker: mean {s.mean():5.2f}%  worst {s.max():5.2f}% at {w:2d}   strongest {m.max()}")
    Image.fromarray(np.hstack([P[w].astype(np.uint8), np.clip(m * 4, 0, 255).astype(np.uint8)])).save(f'{D}/flick_{n}.jpg')
