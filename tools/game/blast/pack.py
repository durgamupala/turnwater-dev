# the two finished tables to the two pictures the game loads: python3 pack.py one.npy two.npy OUTDIR  (one/two: 2048x2048x4 uint8, from shot.py ... atlas)
import sys, numpy as np
from PIL import Image
a, b = np.load(sys.argv[1]).astype(np.uint8), np.load(sys.argv[2]).astype(np.uint8).copy(); o = sys.argv[3]
Image.fromarray(a, 'RGBA').save(o + '/blast_1.webp', quality=84, alpha_quality=92, method=6, exact=True)
b[..., 3] = 128 + b[..., 3] // 2   # never see-through, or the browser throws the colours away
Image.fromarray(b, 'RGBA').resize((1024, 1024), Image.BOX).save(o + '/blast_2.webp', quality=86, alpha_quality=80, method=6, exact=True)
