# class map raster: N from env, kept classes (skin, hair) drawn LAST so tiny face triangles win over neighbouring cloth islands
import numpy as np, sys, os
from PIL import Image, ImageDraw
d = np.load(sys.argv[1]); N = int(os.environ.get('RAST_N', '4096')); im = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(im)
order = np.argsort(np.isin(d['cls'], [1, 2]), kind='stable')
for i in order:
  dr.polygon([(u * N, (1 - v) * N) for u, v in d['uv'][i]], fill=int(d['cls'][i]) + 1)
im.save(sys.argv[2]); print('RAST2', sys.argv[2], N)
