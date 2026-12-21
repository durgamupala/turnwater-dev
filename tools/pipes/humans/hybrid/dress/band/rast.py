import numpy as np, sys
from PIL import Image, ImageDraw
d = np.load(sys.argv[1]); N = 2048; im = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(im)
for t, c in zip(d['uv'], d['cls']):
  dr.polygon([(u * N, (1 - v) * N) for u, v in t], fill=int(c) + 1)
im.save(sys.argv[2]); print('RAST', sys.argv[2])
